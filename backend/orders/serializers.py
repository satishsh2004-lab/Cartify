
from rest_framework import serializers
from .models import Order, OrderItem, Coupon

class OrderItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = OrderItem
        fields = [
            'id',
            'product',
            'product_name',
            'quantity',
            'price',
        ]


class OrderSerializer(serializers.ModelSerializer):

    items = OrderItemSerializer(many=True, read_only=True)

    coupon_code = serializers.CharField(
        source='coupon.code',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Order
        fields = [
            'id',
            'full_name',
            'phone',
            'address',
            'city',
            'state',
            'pincode',
            'subtotal_amount',
            'discount_amount',
            'coupon_code',
            'total_amount',
            'payment_method',
            'payment_status',
            'razorpay_order_id',
            'razorpay_payment_id',
            'status',
            'created_at',
            'items',
        ]

        read_only_fields = [
            'id',
            'subtotal_amount',
            'discount_amount',
            'coupon_code',
            'total_amount',
            'payment_status',
            'razorpay_order_id',
            'razorpay_payment_id',
            'status',
            'created_at',
        ]


class CouponSerializer(serializers.ModelSerializer):

    class Meta:
        model = Coupon
        fields = [
            'id',
            'code',
            'discount_type',
            'discount_value',
            'min_order_amount',
            'max_discount',
            'valid_from',
            'valid_until',
            'usage_limit',
            'used_count',
            'is_active',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'used_count',
            'created_at',
        ]

    def validate_code(self, value):
        code = value.strip().upper()

        if not code:
            raise serializers.ValidationError(
                "Coupon code cannot be empty."
            )

        return code

    def validate(self, attrs):
        discount_type = attrs.get(
            'discount_type',
            getattr(self.instance, 'discount_type', 'percentage')
        )

        discount_value = attrs.get(
            'discount_value',
            getattr(self.instance, 'discount_value', None)
        )

        if discount_value is not None and discount_value <= 0:
            raise serializers.ValidationError({
                'discount_value': 'Discount must be greater than zero.'
            })

        if discount_type == 'percentage' and discount_value is not None:
            if discount_value > 100:
                raise serializers.ValidationError({
                    'discount_value': 'Percentage cannot exceed 100.'
                })

        valid_from = attrs.get(
            'valid_from',
            getattr(self.instance, 'valid_from', None)
        )

        valid_until = attrs.get(
            'valid_until',
            getattr(self.instance, 'valid_until', None)
        )

        if valid_from and valid_until and valid_until <= valid_from:
            raise serializers.ValidationError({
                'valid_until': 'End date must be after start date.'
            })

        return attrs
