
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Avg, Count

from openpyxl import load_workbook

from rest_framework import status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import (
    IsAdminUser,
    IsAuthenticated,
    BasePermission
)
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Product, Category, Wishlist, Review
from .serializers import (
    ProductSerializer,
    CategorySerializer,
    WishlistSerializer,
    ReviewSerializer
)
from .permissions import IsAdminOrReadOnly


class ProductViewSet(viewsets.ModelViewSet):
    queryset = (
        Product.objects
        .annotate(
            average_rating=Avg('reviews__rating'),
            review_count=Count('reviews', distinct=True)
        )
        .order_by('-created_at')
    )
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all().order_by('name')
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]


class WishlistViewSet(viewsets.ModelViewSet):
    serializer_class = WishlistSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Wishlist.objects.filter(
            user=self.request.user
        ).select_related(
            'product',
            'product__category'
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ReviewPermission(BasePermission):

    def has_permission(self, request, view):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True

        return bool(
            request.user and request.user.is_authenticated
        )

    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True

        return obj.user_id == request.user.id


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [ReviewPermission]
    http_method_names = [
        'get',
        'post',
        'patch',
        'put',
        'delete',
        'head',
        'options'
    ]

    def get_queryset(self):
        queryset = Review.objects.select_related(
            'user',
            'product'
        )

        product_id = self.request.query_params.get('product_id')

        if product_id:
            queryset = queryset.filter(product_id=product_id)

        return queryset.order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ExcelProductUploadView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        excel_file = request.FILES.get("file")

        if not excel_file:
            return Response(
                {"error": "Please upload an Excel file."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not excel_file.name.lower().endswith(".xlsx"):
            return Response(
                {"error": "Only .xlsx files are supported."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            workbook = load_workbook(
                excel_file,
                read_only=True,
                data_only=True
            )
            sheet = workbook.active

            headers = [
                str(cell).strip().lower() if cell is not None else ""
                for cell in next(sheet.iter_rows(values_only=True))
            ]

            required_columns = [
                "name",
                "category",
                "description",
                "price",
                "stock"
            ]

            missing = [
                column for column in required_columns
                if column not in headers
            ]

            if missing:
                workbook.close()
                return Response(
                    {"error": f"Missing columns: {', '.join(missing)}"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            column_index = {
                name: headers.index(name)
                for name in headers
            }

            created_count = 0

            with transaction.atomic():
                for row_number, row in enumerate(
                    sheet.iter_rows(values_only=True),
                    start=2
                ):
                    if not any(value is not None for value in row):
                        continue

                    try:
                        name = row[column_index["name"]]
                        category_name = row[column_index["category"]]
                        description = row[column_index["description"]]
                        price = Decimal(str(row[column_index["price"]]))
                        stock = int(row[column_index["stock"]])

                        if not name or not category_name:
                            raise ValueError(
                                "Name and category are required."
                            )

                        if price < 0 or stock < 0:
                            raise ValueError(
                                "Price and stock cannot be negative."
                            )

                        category = Category.objects.get(
                            name__iexact=str(category_name).strip()
                        )

                        available = True

                        if "is_available" in column_index:
                            value = row[column_index["is_available"]]

                            if value is not None:
                                if isinstance(value, bool):
                                    available = value
                                else:
                                    available = str(value).strip().lower() in (
                                        "true",
                                        "yes",
                                        "1"
                                    )

                        Product.objects.create(
                            name=str(name).strip(),
                            category=category,
                            description=str(description or ""),
                            price=price,
                            stock=stock,
                            is_available=available
                        )

                        created_count += 1

                    except (
                        ValueError,
                        TypeError,
                        InvalidOperation,
                        Category.DoesNotExist,
                        IndexError
                    ) as exc:
                        raise ValueError(
                            f"Excel row {row_number}: {exc}"
                        ) from exc

            workbook.close()

            return Response(
                {
                    "message": "Products imported successfully!",
                    "products_created": created_count
                },
                status=status.HTTP_201_CREATED
            )

        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception:
            return Response(
                {
                    "error": (
                        "Unable to read the Excel file. "
                        "Please check its format."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )
