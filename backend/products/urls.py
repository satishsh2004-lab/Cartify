from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    ProductViewSet,
    CategoryViewSet,
    ExcelProductUploadView,
    WishlistViewSet,
    ReviewViewSet,
)

router = DefaultRouter()

router.register('products', ProductViewSet)
router.register('categories', CategoryViewSet)
router.register('wishlist', WishlistViewSet, basename='wishlist')
router.register('reviews', ReviewViewSet, basename='review')

urlpatterns = [
    path(
        'products/upload-excel/',
        ExcelProductUploadView.as_view(),
        name='upload-excel-products'
    ),
] + router.urls