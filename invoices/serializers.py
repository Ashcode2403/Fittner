from rest_framework import serializers

from .models import Invoice


class InvoiceSerializer(serializers.ModelSerializer):

    client_name = serializers.CharField(
        source='client.get_full_name',
        read_only=True
    )

    client_email = serializers.EmailField(
        source='client.email',
        read_only=True
    )

    booking_date = serializers.DateField(
        source='booking.booking_date',
        read_only=True
    )

    trainer_name = serializers.CharField(
        source='booking.trainer.user.get_full_name',
        read_only=True
    )

    service_name = serializers.CharField(
        source='booking.service.name',
        read_only=True
    )

    class Meta:
        model = Invoice

        fields = [
            'id',
            'invoice_number',
            'booking',
            'payment',
            'client',
            'client_name',
            'client_email',
            'booking_date',
            'trainer_name',
            'service_name',
            'amount',
            'currency',
            'status',
            'issued_at',
            'notes',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'invoice_number',
            'payment',
            'client',
            'client_name',
            'client_email',
            'booking_date',
            'trainer_name',
            'service_name',
            'amount',
            'currency',
            'status',
            'issued_at',
            'created_at',
            'updated_at',
        ]