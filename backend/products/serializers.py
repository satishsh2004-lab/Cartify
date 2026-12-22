
from rest_framework import serializers
from .models import Product, Category, Wishlist, Review
from orders.models import OrderItem


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source='category.name',
        read_only=True
    )
    average_rating = serializers.FloatField(
    read_only=True,
    allow_null=True
)
    review_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = '__all__'


class WishlistSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
        source='product',
        write_only=True
    )

    class Meta:
        model = Wishlist
        fields = [
            'id',
            'product',
            'product_id',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    product_name = serializers.CharField(
        source='product.name',
        read_only=True
    )

    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
        source='product',
        write_only=True
    )

    verified_purchase = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            'id',
            'product_id',
            'product_name',
            'username',
            'rating',
            'comment',
            'verified_purchase',
            'is_owner',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'id',
            'username',
            'product_name',
            'verified_purchase',
            'is_owner',
            'created_at',
            'updated_at'
        ]

    def get_fields(self):
        fields = super().get_fields()

        # A review's product cannot be changed after creation.
        if self.instance is not None:
            fields['product_id'].read_only = True

        return fields

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError(
                "Rating must be between 1 and 5."
            )
        return value

    def validate(self, attrs):
        request = self.context.get('request')

        if self.instance is None:
            product = attrs.get('product')

            if not request or not request.user.is_authenticated:
                raise serializers.ValidationError(
                    "Please log in to submit a review."
                )

            has_purchased = OrderItem.objects.filter(
                order__user=request.user,
                order__status='delivered',
                product=product
            ).exists()

            if not has_purchased:
                raise serializers.ValidationError(
                    "You can review a product only after it has been delivered."
                )

            already_reviewed = Review.objects.filter(
                user=request.user,
                product=product
            ).exists()

            if already_reviewed:
                raise serializers.ValidationError(
                    "You have already reviewed this product."
                )

        return attrs

    def get_verified_purchase(self, obj):
        return OrderItem.objects.filter(
            order__user=obj.user,
            order__status='delivered',
            product=obj.product
        ).exists()

    def get_is_owner(self, obj):
        request = self.context.get('request')

        return (
            request
            and request.user.is_authenticated
            and obj.user_id == request.user.id
        )
