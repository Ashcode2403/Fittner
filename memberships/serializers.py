from rest_framework import serializers

from .models import MembershipPlan, Membership


class MembershipPlanSerializer(serializers.ModelSerializer):

    class Meta:
        model = MembershipPlan

        fields = [
            'id',
            'name',
            'description',
            'price',
            'duration_months',
            'is_active',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
        ]


class MembershipSerializer(serializers.ModelSerializer):

    plan_name = serializers.CharField(
        source='plan.name',
        read_only=True
    )

    plan_price = serializers.DecimalField(
        source='plan.price',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )

    is_current = serializers.BooleanField(
        read_only=True
    )
    payment_id = serializers.IntegerField(
        source='payment.id',
        read_only=True
    )

    class Meta:
        model = Membership

        fields = [
            'id',
            'user',
            'plan',
            'plan_name',
            'plan_price',
            'start_date',
            'end_date',
            'status',
            'auto_renew',
            'is_current',
            'payment_id',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'user',
            'status',
            'is_current',
            'created_at',
            'updated_at',
        ]