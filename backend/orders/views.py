
from decimal import Decimal

import razorpay

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from products.models import Product
from .models import Order, OrderItem, Coupon
from .serializers import OrderSerializer, CouponSerializer
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)

from io import BytesIO
from xml.sax.saxutils import escape

from django.http import HttpResponse
from django.utils.timezone import localtime

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

def get_razorpay_client():
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        raise ValueError("Razorpay API keys are not configured.")

    return razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET
        )
    )


def validate_cart(items):
    if not isinstance(items, list) or not items:
        raise ValueError("Your cart is empty.")

    product_ids = []
    validated_items = []

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid cart item.")

        try:
            product_id = int(item.get("product_id"))
            quantity = int(item.get("quantity"))
        except (TypeError, ValueError):
            raise ValueError("Invalid product ID or quantity.")

        if product_id <= 0 or quantity <= 0:
            raise ValueError("Product ID and quantity must be positive.")

        if product_id in product_ids:
            raise ValueError("Duplicate products are not allowed.")

        product_ids.append(product_id)
        validated_items.append({
            "product_id": product_id,
            "quantity": quantity
        })

    return validated_items


def get_shipping_fields(data):
    required_fields = [
        "full_name",
        "phone",
        "address",
        "city",
        "state",
        "pincode",
    ]

    for field in required_fields:
        if not data.get(field):
            raise ValueError(f"{field} is required.")

    return {
        field: data[field]
        for field in required_fields
    }

def calculate_coupon_discount(coupon, subtotal):
    now = timezone.now()

    if not coupon.is_active:
        raise ValueError("This coupon is inactive.")

    if now < coupon.valid_from or now > coupon.valid_until:
        raise ValueError("This coupon has expired or is not yet valid.")

    if coupon.usage_limit is not None:
        if coupon.used_count >= coupon.usage_limit:
            raise ValueError("This coupon has reached its usage limit.")

    if subtotal < coupon.min_order_amount:
        raise ValueError(
            f"Minimum order amount for this coupon is ₹{coupon.min_order_amount}."
        )

    if coupon.discount_type == "percentage":
        discount = subtotal * coupon.discount_value / Decimal("100")
    else:
        discount = coupon.discount_value

    if coupon.max_discount is not None:
        discount = min(discount, coupon.max_discount)

    discount = min(discount, subtotal)
    return discount.quantize(Decimal("0.01"))


def get_order_coupon(data, subtotal):
    code = data.get("coupon_code") or ""

    if not isinstance(code, str):
        raise ValueError("Invalid coupon code.")

    code = code.strip().upper()

    if not code:
        return None, Decimal("0.00")

    try:
        coupon = Coupon.objects.select_for_update().get(code=code)
    except Coupon.DoesNotExist:
        raise ValueError("Invalid coupon code.")

    discount = calculate_coupon_discount(coupon, subtotal)

    return coupon, discount


def record_coupon_usage(coupon):
    if coupon:
        coupon.used_count += 1
        coupon.save(update_fields=["used_count"])


def get_order_coupon(data, subtotal):
    code = data.get("coupon_code")

    if not code:
        return None, Decimal("0.00")

    code = code.strip().upper()

    if not code:
        return None, Decimal("0.00")

    try:
        coupon = Coupon.objects.select_for_update().get(code=code)
    except Coupon.DoesNotExist:
        raise ValueError("Invalid coupon code.")

    discount = calculate_coupon_discount(coupon, subtotal)

    return coupon, discount


def record_coupon_usage(coupon):
    if coupon:
        coupon.used_count += 1
        coupon.save(update_fields=["used_count"])

class ValidateCouponView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            code = request.data.get("code", "").strip().upper()

            if not code:
                raise ValueError("Please enter a coupon code.")

            items = validate_cart(request.data.get("items"))

            subtotal = Decimal("0.00")

            for item in items:
                try:
                    product = Product.objects.get(
                        id=item["product_id"],
                        is_available=True
                    )
                except Product.DoesNotExist:
                    raise ValueError(
                        f"Product {item['product_id']} is unavailable."
                    )

                if product.stock < item["quantity"]:
                    raise ValueError(
                        f"Insufficient stock for {product.name}."
                    )

                subtotal += product.price * item["quantity"]

            try:
                coupon = Coupon.objects.get(code=code)
            except Coupon.DoesNotExist:
                raise ValueError("Invalid coupon code.")

            discount = calculate_coupon_discount(coupon, subtotal)
            final_amount = subtotal - discount

            return Response({
                "message": "Coupon applied successfully!",
                "code": coupon.code,
                "subtotal": str(subtotal),
                "discount": str(discount),
                "total_amount": str(final_amount),
            })

        except ValueError as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

class PlaceOrderView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        try:
            shipping = get_shipping_fields(request.data)
            items = validate_cart(request.data.get("items"))

            if request.data.get("payment_method", "cod") != "cod":
                return Response(
                    {"error": "Invalid payment method."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            order_items = []
            total_amount = Decimal("0.00")

            for item in items:
                try:
                    product = Product.objects.select_for_update().get(
                        id=item["product_id"]
                    )
                except Product.DoesNotExist:
                    return Response(
                        {"error": f"Product {item['product_id']} not found."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                quantity = item["quantity"]

                if not product.is_available or product.stock < quantity:
                    return Response(
                        {
                            "error": (
                                f"{product.name} is unavailable "
                                "or has insufficient stock."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                total_amount += product.price * quantity

                order_items.append({
                    "product": product,
                    "product_name": product.name,
                    "quantity": quantity,
                    "price": product.price,
                })

            coupon, discount_amount = get_order_coupon(
                request.data,
                total_amount
            )

            final_amount = total_amount - discount_amount

            order = Order.objects.create(
                user=request.user,
                **shipping,
                subtotal_amount=total_amount,
                discount_amount=discount_amount,
                coupon=coupon,
                total_amount=final_amount,
                payment_method="cod",
                payment_status="pending",
            )

            for item in order_items:
                OrderItem.objects.create(
                    order=order,
                    **item
                )

                product = item["product"]
                product.stock -= item["quantity"]
                product.save(update_fields=["stock"])
            record_coupon_usage(coupon)

            return Response(
                {
                    "message": "Order placed successfully!",
                    "order": OrderSerializer(order).data
                },
                status=status.HTTP_201_CREATED
            )

        except ValueError as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )


class CreateRazorpayOrderView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        try:
            shipping = get_shipping_fields(request.data)
            items = validate_cart(request.data.get("items"))

            order_items = []
            total_amount = Decimal("0.00")

            for item in items:
                try:
                    product = Product.objects.select_for_update().get(
                        id=item["product_id"]
                    )
                except Product.DoesNotExist:
                    return Response(
                        {"error": f"Product {item['product_id']} not found."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                quantity = item["quantity"]

                if not product.is_available or product.stock < quantity:
                    return Response(
                        {
                            "error": (
                                f"{product.name} is unavailable "
                                "or has insufficient stock."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                total_amount += product.price * quantity

                order_items.append({
                    "product": product,
                    "product_name": product.name,
                    "quantity": quantity,
                    "price": product.price,
                })

            coupon, discount_amount = get_order_coupon(
                request.data,
                total_amount
            )

            final_amount = total_amount - discount_amount

            if final_amount <= 0:
                return Response(
                    {"error": "Invalid order amount after discount."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            order = Order.objects.create(
                user=request.user,
                **shipping,
                subtotal_amount=total_amount,
                discount_amount=discount_amount,
                coupon=coupon,
                total_amount=final_amount,
                payment_method="razorpay",
                payment_status="pending",
            )

            for item in order_items:
                OrderItem.objects.create(
                    order=order,
                    **item
                )

            client = get_razorpay_client()

            amount_in_paise = int(final_amount * 100)

            razorpay_order = client.order.create({
                "amount": amount_in_paise,
                "currency": "INR",
                "receipt": f"cartify_order_{order.id}",
                "notes": {
                    "cartify_order_id": str(order.id),
                    "customer": request.user.username,
                }
            })

            order.razorpay_order_id = razorpay_order["id"]
            order.save(update_fields=["razorpay_order_id"])

            # Reserve stock while payment is pending.
            for item in order_items:
                product = item["product"]
                product.stock -= item["quantity"]
                product.save(update_fields=["stock"])

            return Response(
                {
                    "message": "Razorpay order created successfully.",
                    "order_id": order.id,
                    "razorpay_order_id": razorpay_order["id"],
                    "razorpay_key_id": settings.RAZORPAY_KEY_ID,
                    "amount": amount_in_paise,
                    "currency": "INR",
                    "order": OrderSerializer(order).data,
                },
                status=status.HTTP_201_CREATED
            )

        except ValueError as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception:
            return Response(
                {
                    "error": (
                        "Unable to create Razorpay order. "
                        "Check your API keys and server logs."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY
            )


class VerifyRazorpayPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        razorpay_order_id = request.data.get("razorpay_order_id")
        razorpay_payment_id = request.data.get("razorpay_payment_id")
        razorpay_signature = request.data.get("razorpay_signature")

        if not all([
            razorpay_order_id,
            razorpay_payment_id,
            razorpay_signature
        ]):
            return Response(
                {"error": "Payment verification details are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        order = get_object_or_404(
            Order.objects.select_for_update(),
            razorpay_order_id=razorpay_order_id,
            user=request.user,
            payment_method="razorpay",
        )

        if order.payment_status == "paid":
            return Response({
                "message": "Payment has already been verified.",
                "order": OrderSerializer(order).data,
            })

        try:
            client = get_razorpay_client()

            # Use the Razorpay order ID stored in our database.
            client.utility.verify_payment_signature({
                "razorpay_order_id": order.razorpay_order_id,
                "razorpay_payment_id": razorpay_payment_id,
                "razorpay_signature": razorpay_signature,
            })

            # Confirm the payment status with Razorpay.
            payment = client.payment.fetch(razorpay_payment_id)

            if payment.get("order_id") != order.razorpay_order_id:
                return Response(
                    {"error": "Payment does not belong to this order."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if payment.get("status") != "captured":
                return Response(
                    {
                        "error": (
                            "Payment has not been captured yet. "
                            "Please check the payment status."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            order.razorpay_payment_id = razorpay_payment_id
            order.payment_status = "paid"
            order.status = "confirmed"

            order.save(update_fields=[
                "razorpay_payment_id",
                "payment_status",
                "status",
            ])

            return Response({
                "message": "Payment verified successfully!",
                "order": OrderSerializer(order).data,
            })

        except razorpay.errors.SignatureVerificationError:
            return Response(
                {"error": "Invalid payment signature."},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception:
            return Response(
                {
                    "error": (
                        "Unable to verify payment. "
                        "Please contact support if money was deducted."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY
            )


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        try:
            order = Order.objects.prefetch_related("items").get(
                id=order_id,
                user=request.user
            )
        except Order.DoesNotExist:
            return Response(
                {"error": "Order not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(OrderSerializer(order).data)



class DownloadInvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        try:
            order = (
                Order.objects
                .select_related("user", "coupon")
                .prefetch_related("items")
                .get(id=order_id, user=request.user)
            )
        except Order.DoesNotExist:
            return Response(
                {"error": "Order not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=45,
            bottomMargin=55
        )

        styles = getSampleStyleSheet()

        navy = colors.HexColor("#172554")
        blue = colors.HexColor("#2563EB")
        light_blue = colors.HexColor("#EFF6FF")
        light_grey = colors.HexColor("#F8FAFC")
        grey = colors.HexColor("#64748B")
        dark = colors.HexColor("#1E293B")
        green = colors.HexColor("#15803D")

        title_style = ParagraphStyle(
            "CartifyTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            textColor=blue,
            alignment=0,
            spaceAfter=3
        )

        subtitle_style = ParagraphStyle(
            "CartifySubtitle",
            parent=styles["Normal"],
            fontSize=8,
            textColor=grey
        )

        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=navy,
            spaceBefore=8,
            spaceAfter=9
        )

        normal_style = ParagraphStyle(
            "InvoiceNormal",
            parent=styles["Normal"],
            fontSize=9,
            leading=14,
            textColor=dark
        )

        right_style = ParagraphStyle(
            "InvoiceRight",
            parent=normal_style,
            alignment=TA_RIGHT
        )

        story = []

        # ------------------------------------------------
        # HEADER
        # ------------------------------------------------

        brand = [
            Paragraph("CARTIFY", title_style),
            Paragraph(
                "YOUR SHOPPING DESTINATION",
                subtitle_style
            )
        ]

        invoice_heading = Paragraph(
            "<b>INVOICE</b><br/>"
            "<font size='9' color='#64748B'>"
            "Order purchase receipt"
            "</font>",
            right_style
        )

        header = Table(
            [[brand, invoice_heading]],
            colWidths=[290, 180]
        )

        header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 15),
            ("LINEBELOW", (0, 0), (-1, -1), 2, blue),
        ]))

        story.append(header)
        story.append(Spacer(1, 20))

        # ------------------------------------------------
        # INVOICE DETAILS
        # ------------------------------------------------

        invoice_number = f"CARTIFY-INV-{order.id:06d}"

        order_date = localtime(
            order.created_at
        ).strftime("%d %B %Y, %I:%M %p")

        invoice_details = [
            [
                Paragraph("<b>Invoice Number</b>", normal_style),
                Paragraph("<b>Order ID</b>", normal_style),
                Paragraph("<b>Invoice Date</b>", normal_style)
            ],
            [
                invoice_number,
                f"#{order.id}",
                order_date
            ]
        ]

        details_table = Table(
            invoice_details,
            colWidths=[155, 105, 210]
        )

        details_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), light_blue),
            ("TEXTCOLOR", (0, 0), (-1, -1), dark),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

        story.append(details_table)
        story.append(Spacer(1, 20))

        # ------------------------------------------------
        # CUSTOMER DETAILS
        # ------------------------------------------------

        story.append(
            Paragraph("BILL TO / DELIVERY ADDRESS", heading_style)
        )

        address = (
            f"{escape(order.address)}, "
            f"{escape(order.city)}, "
            f"{escape(order.state)} - "
            f"{escape(order.pincode)}"
        )

        customer_content = [
            Paragraph(
                f"<b>{escape(order.full_name)}</b>",
                normal_style
            ),
            Paragraph(
                f"Phone: {escape(order.phone)}",
                normal_style
            ),
            Paragraph(
                address,
                normal_style
            )
        ]

        customer_table = Table(
            [[customer_content]],
            colWidths=[470]
        )

        customer_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), light_grey),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ]))

        story.append(customer_table)
        story.append(Spacer(1, 20))

        # ------------------------------------------------
        # PRODUCT TABLE
        # ------------------------------------------------

        story.append(
            Paragraph("ORDER SUMMARY", heading_style)
        )

        product_data = [[
            "PRODUCT",
            "QTY",
            "UNIT PRICE",
            "TOTAL"
        ]]

        subtotal_from_items = Decimal("0.00")

        for item in order.items.all():
            line_total = item.price * item.quantity
            subtotal_from_items += line_total

            product_data.append([
                Paragraph(
                    escape(item.product_name),
                    normal_style
                ),
                str(item.quantity),
                f"INR {item.price:,.2f}",
                f"INR {line_total:,.2f}"
            ])

        product_table = Table(
            product_data,
            colWidths=[220, 45, 100, 105],
            repeatRows=1
        )

        product_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                light_grey
            ]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("ALIGN", (1, 0), (-1, 0), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))

        story.append(product_table)
        story.append(Spacer(1, 20))

        # ------------------------------------------------
        # AMOUNT SUMMARY
        # ------------------------------------------------

        subtotal = order.subtotal_amount

        if subtotal == Decimal("0.00"):
            subtotal = subtotal_from_items

        discount = order.discount_amount
        total = order.total_amount

        amount_data = [
            ["Subtotal", f"INR {subtotal:,.2f}"],
            ["Coupon Discount", f"- INR {discount:,.2f}"],
            ["Total Amount", f"INR {total:,.2f}"]
        ]

        amount_table = Table(
            amount_data,
            colWidths=[350, 120]
        )

        amount_table.setStyle(TableStyle([
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -2), "Helvetica"),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("TEXTCOLOR", (0, 0), (-1, -1), dark),
            ("BACKGROUND", (0, -1), (-1, -1), light_blue),
            ("LINEABOVE", (0, -1), (-1, -1), 1, blue),
            ("TOPPADDING", (0, 0), (-1, -1), 11),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
        ]))

        story.append(amount_table)
        story.append(Spacer(1, 20))

        # ------------------------------------------------
        # PAYMENT INFORMATION
        # ------------------------------------------------

        story.append(
            Paragraph("PAYMENT INFORMATION", heading_style)
        )

        payment_status = order.get_payment_status_display()

        payment_color = (
            "#15803D"
            if order.payment_status == "paid"
            else "#B45309"
            if order.payment_status == "pending"
            else "#DC2626"
        )

        payment_data = [
            [
                Paragraph("<b>Payment Method</b>", normal_style),
                Paragraph(
                    escape(order.get_payment_method_display()),
                    normal_style
                )
            ],
            [
                Paragraph("<b>Payment Status</b>", normal_style),
                Paragraph(
                    f"<font color='{payment_color}'>"
                    f"<b>{escape(payment_status)}</b></font>",
                    normal_style
                )
            ]
        ]

        payment_table = Table(
            payment_data,
            colWidths=[150, 320]
        )

        payment_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), light_grey),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ]))

        story.append(payment_table)
        story.append(Spacer(1, 35))

        # ------------------------------------------------
        # FOOTER
        # ------------------------------------------------

        thank_you_style = ParagraphStyle(
            "ThankYou",
            parent=normal_style,
            alignment=1,
            fontSize=12,
            textColor=blue,
            fontName="Helvetica-Bold"
        )

        footer_text_style = ParagraphStyle(
            "FooterText",
            parent=normal_style,
            alignment=1,
            fontSize=8,
            textColor=grey
        )

        story.append(
            Paragraph(
                "Thank you for shopping with Cartify!",
                thank_you_style
            )
        )

        story.append(Spacer(1, 5))

        story.append(
            Paragraph(
                "This invoice was generated electronically.",
                footer_text_style
            )
        )

        # Page number footer
        def draw_footer(canvas, doc):
            canvas.saveState()

            canvas.setStrokeColor(
                colors.HexColor("#CBD5E1")
            )
            canvas.line(40, 35, A4[0] - 40, 35)

            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(grey)

            canvas.drawString(
                40,
                22,
                "CARTIFY - YOUR SHOPPING DESTINATION"
            )

            canvas.drawRightString(
                A4[0] - 40,
                22,
                f"Page {doc.page}"
            )

            canvas.restoreState()

        document.build(
            story,
            onFirstPage=draw_footer,
            onLaterPages=draw_footer
        )

        pdf = buffer.getvalue()
        buffer.close()

        response = HttpResponse(
            pdf,
            content_type="application/pdf"
        )

        response["Content-Disposition"] = (
            f'attachment; filename="Cartify_Invoice_{order.id}.pdf"'
        )

        return response


class MyOrdersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = (
            Order.objects
            .filter(user=request.user)
            .prefetch_related("items")
            .order_by("-created_at")
        )

        return Response(OrderSerializer(orders, many=True).data)


class AdminOrderStatusView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response(
                {"error": "Order not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        new_status = request.data.get("status")

        valid_statuses = [
            "pending",
            "confirmed",
            "shipped",
            "delivered",
            "cancelled",
        ]

        if new_status not in valid_statuses:
            return Response(
                {"error": "Invalid order status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.status = new_status
        order.save(update_fields=["status"])

        return Response({
            "message": "Order status updated successfully!",
            "order_id": order.id,
            "status": order.status,
        })


class AdminOrdersView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        orders = Order.objects.all().prefetch_related(
            "items"
        ).order_by("-created_at")

        return Response(OrderSerializer(orders, many=True).data)


class AdminCouponListCreateView(ListCreateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = CouponSerializer

    def get_queryset(self):
        return Coupon.objects.all().order_by('-created_at')


class AdminCouponDetailView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = CouponSerializer
    queryset = Coupon.objects.all()
