
from django.urls import path

from .views import (
    PlaceOrderView,
    CreateRazorpayOrderView,
    VerifyRazorpayPaymentView,
    ValidateCouponView,
    OrderDetailView,
    MyOrdersView,
    AdminOrderStatusView,
    AdminOrdersView,
    AdminCouponListCreateView,
    AdminCouponDetailView,
    DownloadInvoiceView,
)

urlpatterns = [
    path(
        "place/",
        PlaceOrderView.as_view(),
        name="place-order"
    ),

    path(
        "payment/create/",
        CreateRazorpayOrderView.as_view(),
        name="create-razorpay-order"
    ),

    path(
        "payment/verify/",
        VerifyRazorpayPaymentView.as_view(),
        name="verify-razorpay-payment"
    ),

    path("my/", MyOrdersView.as_view(), name="my-orders"),

    path("admin/", AdminOrdersView.as_view(), name="admin-orders"),

    path(
        "admin/<int:order_id>/status/",
        AdminOrderStatusView.as_view(),
        name="admin-order-status"
    ),
    path(
        "<int:order_id>/invoice/",
        DownloadInvoiceView.as_view(),
        name="download-invoice"
    ),

    path(
        "<int:order_id>/",
        OrderDetailView.as_view(),
        name="order-detail"
    ),
    path(
        "coupons/validate/",
        ValidateCouponView.as_view(),
        name="validate-coupon"
    ),
    path(
    "admin/coupons/",
    AdminCouponListCreateView.as_view(),
    name="admin-coupon-list-create"
    ),

    path(
        "admin/coupons/<int:pk>/",
        AdminCouponDetailView.as_view(),
        name="admin-coupon-detail"
    ),
]
