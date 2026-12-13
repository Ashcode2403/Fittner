"""
notifications/management/commands/test_brevo_smtp.py

Management command to test the Brevo SMTP connection and send a test email.
Usage:
    python manage.py test_brevo_smtp [--to recipient@example.com]
"""

from django.core.management.base import BaseCommand
from django.conf import settings
from django.core.mail import get_connection, EmailMultiAlternatives
import smtplib


class Command(BaseCommand):
    help = "Test Brevo SMTP connectivity and send a test email."

    def add_arguments(self, parser):
        parser.add_argument(
            '--to',
            type=str,
            default=getattr(settings, 'BREVO_SENDER_EMAIL', 'ashfaque3392@gmail.com'),
            help='Recipient email address for the test message.'
        )

    def handle(self, *args, **options):
        recipient = options['to']
        host = getattr(settings, 'EMAIL_HOST', 'None')
        port = getattr(settings, 'EMAIL_PORT', 'None')
        use_tls = getattr(settings, 'EMAIL_USE_TLS', False)
        user = getattr(settings, 'EMAIL_HOST_USER', '')
        password = getattr(settings, 'EMAIL_HOST_PASSWORD', '')
        sender_email = getattr(settings, 'BREVO_SENDER_EMAIL', 'ashfaque3392@gmail.com')
        sender_name = getattr(settings, 'BREVO_SENDER_NAME', 'Fittnerr')
        from_email = f"{sender_name} <{sender_email}>"

        self.stdout.write(self.style.NOTICE("=== Brevo SMTP Diagnostic ==="))
        self.stdout.write(f"EMAIL_BACKEND:       {settings.EMAIL_BACKEND}")
        self.stdout.write(f"EMAIL_HOST:          {host}")
        self.stdout.write(f"EMAIL_PORT:          {port}")
        self.stdout.write(f"EMAIL_USE_TLS:       {use_tls}")
        self.stdout.write(f"EMAIL_HOST_USER:     {user or '(not set)'}")
        self.stdout.write(f"EMAIL_HOST_PASSWORD: {'[CONFIGURED]' if password else '[NOT SET]'}")
        self.stdout.write(f"BREVO_SENDER_EMAIL:  {sender_email}")
        self.stdout.write(f"BREVO_SENDER_NAME:   {sender_name}")
        self.stdout.write(f"DEFAULT_FROM_EMAIL:  {from_email}")
        self.stdout.write(f"Target Recipient:    {recipient}")
        self.stdout.write("==============================")

        if not password:
            self.stdout.write(
                self.style.WARNING(
                    "Warning: EMAIL_HOST_PASSWORD is not set. Please save your Brevo SMTP key in .env"
                )
            )

        self.stdout.write("Testing SMTP server handshake...")
        try:
            connection = get_connection(
                backend='django.core.mail.backends.smtp.EmailBackend',
                host=host,
                port=port,
                username=user,
                password=password,
                use_tls=use_tls,
                timeout=15,
            )
            connection.open()
            self.stdout.write(self.style.SUCCESS("[OK] Successfully established connection with Brevo SMTP server!"))
            connection.close()
        except smtplib.SMTPAuthenticationError as auth_err:
            self.stdout.write(
                self.style.ERROR(f"[FAILED] SMTP Authentication failed: {auth_err}")
            )
            return
        except Exception as conn_err:
            self.stdout.write(
                self.style.ERROR(f"[FAILED] Could not connect to SMTP server: {conn_err}")
            )
            return

        if not password:
            self.stdout.write(
                self.style.WARNING(
                    "Skipping email dispatch: EMAIL_HOST_PASSWORD is not set. Please save your Brevo credentials in .env and rerun."
                )
            )
            return

        self.stdout.write(f"Sending test email to {recipient}...")
        try:
            subject = "Fittner - Brevo SMTP Test"
            html_content = f"""
            <div style="font-family: Arial, sans-serif; max-width: 500px; padding: 20px; border: 1px solid #ece7dc; border-radius: 8px;">
                <h2 style="color: #15140f; margin-top: 0;">Fittner SMTP Test</h2>
                <p style="color: #4a4638;">Your Brevo SMTP email configuration is active and working properly.</p>
                <div style="background: #faf8f3; padding: 12px; border-radius: 6px; font-size: 13px;">
                    <strong>Host:</strong> {host}:{port}<br>
                    <strong>Sender:</strong> {from_email}<br>
                    <strong>Recipient:</strong> {recipient}
                </div>
                <p style="font-size: 12px; color: #7a7566; margin-top: 15px;">&copy; Fittner Platform</p>
            </div>
            """
            text_content = f"Fittner SMTP Test - Your Brevo SMTP configuration ({host}:{port}) is working properly."

            msg = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=from_email,
                to=[recipient],
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send(fail_silently=False)

            self.stdout.write(self.style.SUCCESS(f"[OK] Test email successfully sent to {recipient}!"))
        except Exception as send_err:
            self.stdout.write(
                self.style.ERROR(f"[FAILED] Failed to dispatch email: {send_err}")
            )

