from django.conf import settings
from django.db import models

from bookings.models import Booking


class Payment(models.Model):

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        SUCCESS = 'SUCCESS', 'Success'
        FAILED = 'FAILED', 'Failed'
        REFUNDED = 'REFUNDED', 'Refunded'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class Method(models.TextChoices):
        RAZORPAY = 'RAZORPAY', 'Razorpay'
        CASH = 'CASH', 'Cash'
        OTHER = 'OTHER', 'Other'

    booking = models.ForeignKey(
        Booking,
        on_delete=models.PROTECT,
        related_name='payments',
        null=True,
        blank=True,
    )

    membership_plan = models.ForeignKey(
        'memberships.MembershipPlan',
        on_delete=models.PROTECT,
        related_name='payments',
        null=True,
        blank=True,
    )

    verification_request = models.ForeignKey(
        'verification.VerificationRequest',
        on_delete=models.SET_NULL,
        related_name='payments',
        null=True,
        blank=True,
    )

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=10,
        default='INR'
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    method = models.CharField(
        max_length=20,
        choices=Method.choices,
        default=Method.RAZORPAY
    )

    transaction_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True
    )

    notes = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f'Payment #{self.id} - {self.client.email} - {self.amount} {self.currency}'