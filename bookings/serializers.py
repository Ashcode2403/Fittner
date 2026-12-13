from datetime import datetime, timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import Booking
from trainers.models import TrainerAvailability


class BookingSerializer(serializers.ModelSerializer):

    trainer_name = serializers.CharField(
        source='trainer.user.get_full_name',
        read_only=True,
    )

    service_name = serializers.CharField(
        source='service.name',
        read_only=True,
    )

    client_email = serializers.EmailField(
        source='client.email',
        read_only=True,
    )

    class Meta:
        model = Booking

        fields = [
            'id',
            'client',
            'client_email',
            'trainer',
            'trainer_name',
            'service',
            'service_name',
            'booking_date',
            'start_time',
            'end_time',
            'price',
            'status',
            'notes',
            'cancellation_reason',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'client',
            'client_email',
            'trainer',
            'trainer_name',
            'price',
            'status',
            'end_time',
            'service_name',
            'created_at',
            'updated_at',
        ]

    def create(self, validated_data):
        request = self.context['request']
        service = validated_data['service']

        return Booking.objects.create(
            client=request.user,
            trainer=service.trainer,
            service=service,
            booking_date=validated_data['booking_date'],
            start_time=validated_data['start_time'],
            end_time=validated_data['end_time'],
            price=service.price,
            notes=validated_data.get('notes', ''),
        )

    def validate(self, attrs):
        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError({
                'detail': 'Authentication is required.'
            })

        service = attrs.get('service')
        booking_date = attrs.get('booking_date')
        start_time = attrs.get('start_time')

        if not service:
            raise serializers.ValidationError({
                'service': 'Please select a service.'
            })

        if not booking_date:
            raise serializers.ValidationError({
                'booking_date': 'Booking date is required.'
            })

        if not start_time:
            raise serializers.ValidationError({
                'start_time': 'Start time is required.'
            })

        if not service.is_active:
            raise serializers.ValidationError({
                'service': 'This service is currently unavailable.'
            })

        if booking_date < timezone.localdate():
            raise serializers.ValidationError({
                'booking_date': 'Booking date cannot be in the past.'
            })

        trainer = service.trainer

        # Calculate end time from service duration
        start_datetime = datetime.combine(
            booking_date,
            start_time,
        )

        end_datetime = (
            start_datetime
            + timedelta(minutes=service.duration_minutes)
        )

        end_time = end_datetime.time()

        # Check complete service duration fits trainer availability
        availability_exists = TrainerAvailability.objects.filter(
            trainer=trainer,
            day_of_week=booking_date.weekday(),
            is_available=True,
            start_time__lte=start_time,
            end_time__gte=end_time,
        ).exists()

        if not availability_exists:
            raise serializers.ValidationError({
                'start_time': (
                    'The complete service duration does not fit '
                    'within the trainer availability.'
                )
            })

        # Prevent overlapping bookings
        overlapping_booking = Booking.objects.filter(
            trainer=trainer,
            booking_date=booking_date,
            status__in=[
                Booking.Status.PENDING,
                Booking.Status.CONFIRMED,
            ],
            start_time__lt=end_time,
            end_time__gt=start_time,
        ).exists()

        if overlapping_booking:
            raise serializers.ValidationError({
                'start_time': 'This time slot is already booked.'
            })

        attrs['trainer'] = trainer
        attrs['end_time'] = end_time

        return attrs

    def validate_cancellation_reason(self, value):
        if value and len(value.strip()) < 3:
            raise serializers.ValidationError(
                'Cancellation reason must contain at least 3 characters.'
            )

        return value


class TrainerBookingSerializer(serializers.ModelSerializer):

    client_name = serializers.CharField(
        source='client.get_full_name',
        read_only=True,
    )

    client_email = serializers.EmailField(
        source='client.email',
        read_only=True,
    )

    service_name = serializers.CharField(
        source='service.name',
        read_only=True,
    )

    class Meta:
        model = Booking

        fields = [
            'id',
            'client',
            'client_name',
            'client_email',
            'trainer',
            'service',
            'service_name',
            'booking_date',
            'start_time',
            'end_time',
            'price',
            'status',
            'notes',
            'cancellation_reason',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'client',
            'client_name',
            'client_email',
            'trainer',
            'service',
            'service_name',
            'booking_date',
            'start_time',
            'end_time',
            'price',
            'created_at',
            'updated_at',
        ]

    def validate_status(self, value):
        current_status = self.instance.status if self.instance else None

        allowed_transitions = {
            Booking.Status.PENDING: [
                Booking.Status.CONFIRMED,
                Booking.Status.CANCELLED,
            ],
            Booking.Status.CONFIRMED: [
                Booking.Status.COMPLETED,
                Booking.Status.CANCELLED,
            ],
            Booking.Status.COMPLETED: [],
            Booking.Status.CANCELLED: [],
        }

        if current_status:
            allowed = allowed_transitions.get(current_status, [])

            if value not in allowed:
                raise serializers.ValidationError(
                    f'Cannot change booking status from '
                    f'{current_status} to {value}.'
                )

        return value