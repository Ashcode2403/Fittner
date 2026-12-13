from rest_framework import serializers
from django.utils import timezone
from memberships.models import Membership
from bookings.models import Booking

from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    booking_date = serializers.DateField(
        source='booking.booking_date',
        read_only=True
    )

    trainer_name = serializers.SerializerMethodField()
    service_name = serializers.CharField(
        source='booking.service.name',
        read_only=True
    )

    class Meta:
        model = Payment
        fields = [
            'id',
            'booking',
            'membership_plan',
            'verification_request',
            'client',
            'booking_date',
            'trainer_name',
            'service_name',
            'amount',
            'currency',
            'status',
            'method',
            'transaction_id',
            'paid_at',
            'notes',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'client',
            'amount',
            'currency',
            'status',
            'transaction_id',
            'paid_at',
            'booking_date',
            'trainer_name',
            'service_name',
            'created_at',
            'updated_at',
        ]

    def get_trainer_name(self, obj):
        if not obj.booking:
            return None

        trainer = obj.booking.trainer

        return (
            trainer.user.get_full_name()
            or trainer.user.email
        )

    def validate(self, attrs):
        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError({
                'detail': 'Authentication is required.'
            })

        booking = attrs.get('booking')
        membership_plan = attrs.get('membership_plan')
        verification_request = attrs.get('verification_request')

        payment_types = [x for x in [booking, membership_plan, verification_request] if x]
        if not payment_types:
            raise serializers.ValidationError({
                'payment': 'Booking, membership plan, or verification request is required.'
            })

        if len(payment_types) > 1:
            raise serializers.ValidationError({
                'payment':
                    'Payment cannot belong to more than one type.'
            })

        if booking:
            if booking.client != request.user:
                raise serializers.ValidationError({
                    'booking':
                        'You can only pay for your own booking.'
                })

            if booking.status == Booking.Status.CANCELLED:
                raise serializers.ValidationError({
                    'booking':
                        'Cancelled bookings cannot be paid for.'
                })

            if booking.payments.filter(
                status=Payment.Status.SUCCESS
            ).exists():
                raise serializers.ValidationError({
                    'booking':
                        'This booking has already been paid for.'
                })

        if membership_plan:
            if not membership_plan.is_active:
                raise serializers.ValidationError({
                    'membership_plan':
                        'This membership plan is currently unavailable.'
                })

            if Membership.objects.filter(
                user=request.user,
                status=Membership.Status.ACTIVE,
                end_date__gte=timezone.localdate(),
            ).exists():
                raise serializers.ValidationError({
                    'membership_plan':
                        'You already have an active membership.'
                })

        if verification_request:
            if verification_request.user != request.user:
                raise serializers.ValidationError({
                    'verification_request': 'You can only pay for your own verification request.'
                })
            if verification_request.payment_fee_paid:
                raise serializers.ValidationError({
                    'verification_request': 'The fee for this verification request has already been paid.'
                })

        return attrs

    def create(self, validated_data):
        request = self.context['request']

        booking = validated_data.get('booking')
        membership_plan = validated_data.get('membership_plan')
        verification_request = validated_data.get('verification_request')

        if booking:
            amount = booking.price
        elif membership_plan:
            amount = membership_plan.price
        else:
            # Verification fee — fixed at ₹500
            from decimal import Decimal
            amount = Decimal('500.00')

        return Payment.objects.create(
            booking=booking,
            membership_plan=membership_plan,
            verification_request=verification_request,
            client=request.user,
            amount=amount,
            currency='INR',
            status=Payment.Status.PENDING,
            method=Payment.Method.RAZORPAY,
            notes=validated_data.get('notes', ''),
        )