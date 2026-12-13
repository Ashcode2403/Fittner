from django.contrib import admin

from .models import Notification, EmailLog


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'recipient',
        'notification_type',
        'title',
        'is_read',
        'created_at',
    )

    list_filter = (
        'notification_type',
        'is_read',
        'created_at',
    )

    search_fields = (
        'recipient__email',
        'title',
        'message',
    )

    readonly_fields = (
        'created_at',
    )


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'email_type',
        'recipient',
        'subject',
        'status',
        'created_at',
    )

    list_filter = (
        'email_type',
        'status',
        'created_at',
    )

    search_fields = (
        'recipient',
        'subject',
        'idempotency_key',
        'error_message',
    )

    readonly_fields = (
        'created_at',
    )