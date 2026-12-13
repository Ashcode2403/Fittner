from django.contrib import admin

from .models import VerificationRequest


@admin.register(VerificationRequest)
class VerificationRequestAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'verification_type',
        'payment_fee_paid',
        'status',
        'created_at',
        'reviewed_at',
    )

    list_filter = (
        'verification_type',
        'payment_fee_paid',
        'status',
        'created_at',
    )

    search_fields = (
        'user__email',
        'document_name',
    )

    readonly_fields = (
        'payment_fee_paid',
        'created_at',
        'updated_at',
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(payment_fee_paid=True)

