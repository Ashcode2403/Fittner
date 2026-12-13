from django.conf import settings
from django.db import models


class VerificationRequest(models.Model):

    class VerificationType(models.TextChoices):
        TRAINER = 'TRAINER', 'Trainer'
        GYM = 'GYM', 'Gym'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='verification_requests'
    )

    verification_type = models.CharField(
        max_length=20,
        choices=VerificationType.choices
    )

    document = models.FileField(
        upload_to='verification/documents/'
    )

    document_name = models.CharField(
        max_length=255,
        blank=True
    )

    # ── Verification Application Fee ─────────────────────────────────────────
    # Tracks whether the mandatory ₹500 fee was paid before submission.
    # Set to True by the payment success handler; a request should never be
    # visible to the admin until this is True.
    payment_fee_paid = models.BooleanField(
        default=False,
        help_text='True once the ₹500 verification application fee has been settled.'
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    admin_notes = models.TextField(
        blank=True
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return (
            f'{self.user.email} - '
            f'{self.verification_type} - '
            f'{self.status}'
        )


    def save(self, *args, **kwargs):
        old_status = None

        if self.pk:
            old_status = (
                VerificationRequest.objects
                .filter(pk=self.pk)
                .values_list('status', flat=True)
                .first()
            )

        super().save(*args, **kwargs)

        if (
            self.status == self.Status.APPROVED
            and old_status != self.Status.APPROVED
        ):
            if self.verification_type == self.VerificationType.TRAINER:
                from trainers.models import TrainerProfile

                TrainerProfile.objects.filter(
                    user=self.user
                ).update(is_verified=True)

            elif self.verification_type == self.VerificationType.GYM:
                from gyms.models import GymProfile

                GymProfile.objects.filter(
                    owner=self.user
                ).update(is_verified=True)

            from notifications.models import Notification
            from notifications.email_service import send_verification_status_email

            Notification.objects.create(
                recipient=self.user,
                notification_type=Notification.NotificationType.VERIFICATION,
                title='Verification Approved',
                message=f'Your {self.get_verification_type_display()} verification request has been approved.',
                related_object_id=self.id,
            )
            send_verification_status_email(self)

        elif (
            self.status == self.Status.REJECTED
            and old_status != self.Status.REJECTED
        ):
            if self.verification_type == self.VerificationType.TRAINER:
                from trainers.models import TrainerProfile

                TrainerProfile.objects.filter(
                    user=self.user
                ).update(is_verified=False)

            elif self.verification_type == self.VerificationType.GYM:
                from gyms.models import GymProfile

                GymProfile.objects.filter(
                    owner=self.user
                ).update(is_verified=False)

            from notifications.models import Notification
            from notifications.email_service import send_verification_status_email

            Notification.objects.create(
                recipient=self.user,
                notification_type=Notification.NotificationType.VERIFICATION,
                title='Verification Rejected',
                message=f'Your {self.get_verification_type_display()} verification request was rejected. {self.admin_notes}'.strip(),
                related_object_id=self.id,
            )
            send_verification_status_email(self)