"""
memberships/management/commands/check_membership_expiries.py

Daily/periodic job to detect memberships expiring soon or expired,
issue in-app notifications, and send branded email notices via Brevo.
"""

from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from memberships.models import Membership
from notifications.models import Notification
from notifications.email_service import send_membership_expiry_email


class Command(BaseCommand):
    help = "Check for expiring and expired memberships, dispatch in-app and email notices."

    def handle(self, *args, **options):
        today = timezone.localdate()
        reminder_threshold = today + timedelta(days=3)

        self.stdout.write(f"Checking membership expiries for {today}...")

        # 1. Expiring soon (e.g. exactly 3 days away)
        expiring_soon = Membership.objects.filter(
            status=Membership.Status.ACTIVE,
            end_date=reminder_threshold,
        ).select_related('user', 'plan')

        expiring_count = 0
        for membership in expiring_soon:
            Notification.objects.get_or_create(
                recipient=membership.user,
                notification_type=Notification.NotificationType.MEMBERSHIP,
                title='Membership expiring soon',
                message=(
                    f'Your {membership.plan.name} membership will expire on '
                    f'{membership.end_date}. Renew today to stay active.'
                ),
                related_object_id=membership.id,
            )
            send_membership_expiry_email(membership, days_left=3)
            expiring_count += 1

        # 2. Expired memberships (end_date < today)
        expired = Membership.objects.filter(
            status=Membership.Status.ACTIVE,
            end_date__lt=today,
        ).select_related('user', 'plan')

        expired_count = 0
        for membership in expired:
            membership.status = Membership.Status.EXPIRED
            membership.save(update_fields=['status', 'updated_at'])

            Notification.objects.get_or_create(
                recipient=membership.user,
                notification_type=Notification.NotificationType.MEMBERSHIP,
                title='Membership expired',
                message=(
                    f'Your {membership.plan.name} membership expired on '
                    f'{membership.end_date}.'
                ),
                related_object_id=membership.id,
            )
            send_membership_expiry_email(membership, days_left=0)
            expired_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Notified {expiring_count} expiring soon, updated {expired_count} expired memberships."
            )
        )
