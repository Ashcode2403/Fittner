"""
admin_portal/management/commands/seed_platform_settings.py

Seeds the PlatformSetting table with default values for the Super Admin System.
Safe to run multiple times — uses get_or_create to avoid duplicates.

Usage:
    python manage.py seed_platform_settings
"""

from django.core.management.base import BaseCommand

from accounts.models import PlatformSetting


DEFAULTS = [
    {
        'key': 'VERIFICATION_FEE_INR',
        'value': '500',
        'description': 'Verification application fee in Indian Rupees (₹). Charged to trainers and gyms before their documents are reviewed.',
        'is_public': True,
    },
    {
        'key': 'PLATFORM_NAME',
        'value': 'Fittner',
        'description': 'Display name of the platform used in emails and UI.',
        'is_public': True,
    },
    {
        'key': 'SUPPORT_EMAIL',
        'value': 'support@fittner.in',
        'description': 'Support email address displayed to users.',
        'is_public': True,
    },
    {
        'key': 'MAX_BOOKING_ADVANCE_DAYS',
        'value': '30',
        'description': 'Maximum number of days in advance a client can book a session.',
        'is_public': False,
    },
    {
        'key': 'MAINTENANCE_MODE',
        'value': 'false',
        'description': 'Set to "true" to put the platform into maintenance mode (API returns 503).',
        'is_public': False,
    },
    {
        'key': 'ALLOW_NEW_REGISTRATIONS',
        'value': 'true',
        'description': 'Set to "false" to prevent new user sign-ups (invite-only mode).',
        'is_public': False,
    },
    {
        'key': 'TRAINER_COMMISSION_PERCENT',
        'value': '10',
        'description': 'Percentage commission retained by Fittner on trainer bookings.',
        'is_public': False,
    },
    {
        'key': 'GYM_COMMISSION_PERCENT',
        'value': '8',
        'description': 'Percentage commission retained by Fittner on gym memberships.',
        'is_public': False,
    },
]


class Command(BaseCommand):
    help = 'Seeds default PlatformSetting records. Safe to run multiple times.'

    def handle(self, *args, **options):
        created_count = 0
        for entry in DEFAULTS:
            _, created = PlatformSetting.objects.get_or_create(
                key=entry['key'],
                defaults={
                    'value': entry['value'],
                    'description': entry['description'],
                    'is_public': entry['is_public'],
                }
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'  Created: {entry["key"]} = {entry["value"]}'))
            else:
                self.stdout.write(f'  Exists (skipped): {entry["key"]}')

        self.stdout.write(self.style.SUCCESS(
            f'\nDone. {created_count} new settings created, {len(DEFAULTS) - created_count} already existed.'
        ))
