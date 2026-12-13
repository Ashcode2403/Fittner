from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'client',
        'booking',
        'amount',
        'currency',
        'status',
        'method',
        'transaction_id',
        'paid_at',
        'created_at',
    )

    list_filter = (
        'status',
        'method',
        'currency',
        'created_at',
    )

    search_fields = (
        'client__email',
        'transaction_id',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )