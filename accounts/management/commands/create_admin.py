
import os

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Create the initial Fittner superuser"

    def handle(self, *args, **options):
        User = get_user_model()

        email = os.getenv("ADMIN_EMAIL")
        password = os.getenv("ADMIN_PASSWORD")

        if not email or not password:
            raise CommandError(
                "ADMIN_EMAIL and ADMIN_PASSWORD must be configured."
            )

        user = User.objects.filter(email=email).first()

        if user:
            self.stdout.write(
                self.style.WARNING(
                    f"An account with {email} already exists."
                )
            )
            return

        User.objects.create_superuser(
            email=email,
            password=password,
            role=User.Role.ADMIN,
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Superuser {email} created successfully."
            )
        )
