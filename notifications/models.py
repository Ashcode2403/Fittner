from django.conf import settings
from django.db import models


class Notification(models.Model):

    class NotificationType(models.TextChoices):
        GENERAL = 'GENERAL', 'General'
        BOOKING = 'BOOKING', 'Booking'
        PAYMENT = 'PAYMENT', 'Payment'
        INVOICE = 'INVOICE', 'Invoice'
        MESSAGE = 'MESSAGE', 'Message'
        VERIFICATION = 'VERIFICATION', 'Verification'
        MEMBERSHIP = 'MEMBERSHIP', 'Membership'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.GENERAL
    )

    title = models.CharField(
        max_length=255
    )

    message = models.TextField()

    is_read = models.BooleanField(
        default=False
    )

    related_object_id = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f'{self.recipient.email} - {self.title}'


class EmailLog(models.Model):

    class Status(models.TextChoices):
        SENT = 'SENT', 'Sent'
        FAILED = 'FAILED', 'Failed'
        SKIPPED = 'SKIPPED', 'Skipped'

    recipient = models.EmailField(
        db_index=True
    )

    email_type = models.CharField(
        max_length=50,
        db_index=True
    )

    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        db_index=True
    )

    subject = models.CharField(
        max_length=255
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SENT
    )

    error_message = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.email_type} -> {self.recipient} ({self.status})'