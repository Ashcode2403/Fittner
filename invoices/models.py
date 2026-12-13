from django.conf import settings
from django.db import models

from bookings.models import Booking
from payments.models import Payment


class Invoice(models.Model):

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        ISSUED = 'ISSUED', 'Issued'
        PAID = 'PAID', 'Paid'
        CANCELLED = 'CANCELLED', 'Cancelled'

    invoice_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True
    )

    booking = models.OneToOneField(
        Booking,
        on_delete=models.PROTECT,
        related_name='invoice'
    )

    payment = models.OneToOneField(
        Payment,
        on_delete=models.PROTECT,
        related_name='invoice',
        null=True,
        blank=True
    )

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='invoices'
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
        default=Status.DRAFT
    )

    issued_at = models.DateTimeField(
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
        return f'{self.invoice_number} - {self.client.email}'