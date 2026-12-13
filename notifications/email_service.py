"""
notifications/email_service.py

Reusable Email Notification Service for Fittner using Brevo SMTP.

Features:
  - Responsive HTML email rendering with fallback plain text.
  - Idempotent delivery to prevent duplicate emails (backed by EmailLog).
  - Background asynchronous dispatch via ThreadPoolExecutor.
  - Robust exception handling: SMTP failures never break user flows.
  - Zero credential leakage in logs or responses.
"""

from concurrent.futures import ThreadPoolExecutor
import logging
import sys
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import close_old_connections
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from .models import EmailLog


logger = logging.getLogger(__name__)

# Dedicated thread pool for async email dispatch off the main web thread
_email_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix='fittner_email_worker')


class EmailService:
    """
    Central service for composing and sending transactional emails via Brevo SMTP.
    """

    @classmethod
    def send_email(
        cls,
        recipient_email: str,
        subject: str,
        template_name: str,
        context: dict,
        email_type: str,
        idempotency_key: str = None,
        async_send: bool = True,
    ) -> bool:
        """
        Send an HTML email with text fallback.

        :param recipient_email: Email address of recipient
        :param subject: Email subject line
        :param template_name: Relative template path (e.g. 'emails/welcome.html')
        :param context: Dictionary passed to template rendering
        :param email_type: Descriptive type tag (e.g. 'WELCOME', 'BOOKING_CONFIRMED')
        :param idempotency_key: Unique key to prevent duplicates
        :param async_send: If True, execute in background thread pool
        :return: True if queued or sent, False if skipped as duplicate or failed
        """
        if not recipient_email or not recipient_email.strip():
            logger.warning("EmailService: Aborted sending %s email - empty recipient.", email_type)
            return False

        recipient_email = recipient_email.strip().lower()

        # 1. Deduplication check via idempotency key
        if idempotency_key:
            already_sent = EmailLog.objects.filter(
                idempotency_key=idempotency_key,
                status=EmailLog.Status.SENT
            ).exists()
            if already_sent:
                logger.info(
                    "EmailService: Duplicate suppressed for key %s (type: %s, to: %s).",
                    idempotency_key, email_type, recipient_email
                )
                return False

        # Render email content synchronously to catch template syntax issues early
        try:
            full_context = {
                'brand_name': 'Fittner',
                'sender_name': getattr(settings, 'BREVO_SENDER_NAME', 'Fittnerr'),
                'support_email': getattr(settings, 'BREVO_SENDER_EMAIL', 'ashfaque3392@gmail.com'),
                'recipient_email': recipient_email,
                **context,
            }
            html_content = render_to_string(template_name, full_context)
            text_content = strip_tags(html_content).strip()
        except Exception as exc:
            logger.error("EmailService: Failed to render template '%s' for %s: %s", template_name, recipient_email, exc)
            return False

        def _send_worker():
            close_old_connections()
            try:
                from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'Fittnerr <ashfaque3392@gmail.com>')
                msg = EmailMultiAlternatives(
                    subject=subject,
                    body=text_content,
                    from_email=from_email,
                    to=[recipient_email],
                )
                msg.attach_alternative(html_content, "text/html")
                msg.send(fail_silently=False)

                if idempotency_key:
                    EmailLog.objects.update_or_create(
                        idempotency_key=idempotency_key,
                        defaults={
                            'recipient': recipient_email,
                            'email_type': email_type,
                            'subject': subject,
                            'status': EmailLog.Status.SENT,
                            'error_message': '',
                        }
                    )
                logger.info("EmailService: Successfully sent %s email to %s", email_type, recipient_email)
                return True

            except Exception as exc:
                error_msg = str(exc)
                logger.error("EmailService: SMTP send failed for %s to %s: %s", email_type, recipient_email, error_msg)
                if idempotency_key:
                    try:
                        EmailLog.objects.update_or_create(
                            idempotency_key=idempotency_key,
                            defaults={
                                'recipient': recipient_email,
                                'email_type': email_type,
                                'subject': subject,
                                'status': EmailLog.Status.FAILED,
                                'error_message': error_msg[:500],
                            }
                        )
                    except Exception as log_exc:
                        logger.error("EmailService: Failed to update EmailLog: %s", log_exc)
                return False
            finally:
                close_old_connections()

        is_test_runner = 'test' in sys.argv
        should_async = async_send and getattr(settings, 'EMAIL_ASYNC', True) and not is_test_runner

        if should_async:
            _email_executor.submit(_send_worker)
            return True
        else:
            return _send_worker()



# ============================================================================
# High-Level Event Notification Helpers
# ============================================================================

def send_welcome_email(user, async_send: bool = True) -> bool:
    """
    Send welcome email to newly registered user (both standard & Google allauth).
    Deduplicated per user.
    """
    if not user or not user.email:
        return False

    display_name = user.get_full_name() or user.first_name or user.email.split('@')[0]
    idempotency_key = f"welcome:{user.id}"

    dashboard_url = 'http://127.0.0.1:8000/'
    if getattr(user, 'role', '') == 'TRAINER':
        dashboard_url = 'http://127.0.0.1:8000/trainer/dashboard/'
    elif getattr(user, 'role', '') == 'GYM':
        dashboard_url = 'http://127.0.0.1:8000/gym/dashboard/'
    else:
        dashboard_url = 'http://127.0.0.1:8000/client/dashboard/'

    return EmailService.send_email(
        recipient_email=user.email,
        subject="Welcome to Fittner! Let's get moving",
        template_name="emails/welcome.html",
        context={
            'user': user,
            'recipient_name': display_name,
            'action_url': dashboard_url,
        },
        email_type="WELCOME",
        idempotency_key=idempotency_key,
        async_send=async_send,
    )


def send_booking_confirmation_email(booking, async_send: bool = True) -> bool:
    """
    Send booking confirmation email to client and trainer.
    """
    if not booking or not booking.client:
        return False

    client = booking.client
    trainer_user = booking.trainer.user if booking.trainer else None
    display_name = client.get_full_name() or client.first_name or client.email.split('@')[0]

    # Email to Client
    client_sent = EmailService.send_email(
        recipient_email=client.email,
        subject=f"Booking Confirmed: {booking.service.name if booking.service else 'Session'}",
        template_name="emails/booking_confirmed.html",
        context={
            'booking': booking,
            'recipient_name': display_name,
            'action_url': 'http://127.0.0.1:8000/clients/bookings/',
        },
        email_type="BOOKING_CONFIRMED",
        idempotency_key=f"booking_confirmed_client:{booking.id}",
        async_send=async_send,
    )

    # Email to Trainer
    if trainer_user and trainer_user.email:
        trainer_name = trainer_user.get_full_name() or trainer_user.first_name or trainer_user.email.split('@')[0]
        EmailService.send_email(
            recipient_email=trainer_user.email,
            subject=f"New Confirmed Booking: {booking.service.name if booking.service else 'Session'}",
            template_name="emails/booking_confirmed.html",
            context={
                'booking': booking,
                'recipient_name': trainer_name,
                'action_url': 'http://127.0.0.1:8000/trainer/bookings/',
            },
            email_type="BOOKING_CONFIRMED",
            idempotency_key=f"booking_confirmed_trainer:{booking.id}",
            async_send=async_send,
        )

    return client_sent


def send_booking_status_email(booking, previous_status: str = None, async_send: bool = True) -> bool:
    """
    Send booking status update email (e.g. CANCELLED or COMPLETED).
    """
    if not booking:
        return False

    client = booking.client
    trainer_user = booking.trainer.user if booking.trainer else None
    id_base = f"booking_status:{booking.id}:{booking.status}"

    # Notify client
    if client and client.email:
        client_name = client.get_full_name() or client.first_name or client.email.split('@')[0]
        EmailService.send_email(
            recipient_email=client.email,
            subject=f"Booking #{booking.id} Status: {booking.get_status_display()}",
            template_name="emails/booking_status.html",
            context={
                'booking': booking,
                'recipient_name': client_name,
                'action_url': 'http://127.0.0.1:8000/clients/bookings/',
            },
            email_type="BOOKING_STATUS",
            idempotency_key=f"{id_base}:client",
            async_send=async_send,
        )

    # Notify trainer
    if trainer_user and trainer_user.email:
        trainer_name = trainer_user.get_full_name() or trainer_user.first_name or trainer_user.email.split('@')[0]
        EmailService.send_email(
            recipient_email=trainer_user.email,
            subject=f"Booking #{booking.id} Status: {booking.get_status_display()}",
            template_name="emails/booking_status.html",
            context={
                'booking': booking,
                'recipient_name': trainer_name,
                'action_url': 'http://127.0.0.1:8000/trainer/bookings/',
            },
            email_type="BOOKING_STATUS",
            idempotency_key=f"{id_base}:trainer",
            async_send=async_send,
        )

    return True


def send_payment_confirmation_email(payment, async_send: bool = True) -> bool:
    """
    Send payment receipt email to client.
    """
    if not payment or not payment.client:
        return False

    client = payment.client
    display_name = client.get_full_name() or client.first_name or client.email.split('@')[0]

    return EmailService.send_email(
        recipient_email=client.email,
        subject=f"Payment Confirmation - #{payment.id} ({payment.currency} {payment.amount})",
        template_name="emails/payment_confirmation.html",
        context={
            'payment': payment,
            'recipient_name': display_name,
            'action_url': 'http://127.0.0.1:8000/clients/payments/',
        },
        email_type="PAYMENT_CONFIRMATION",
        idempotency_key=f"payment_success:{payment.id}",
        async_send=async_send,
    )


def send_invoice_email(invoice, async_send: bool = True) -> bool:
    """
    Send invoice notification email to client.
    """
    if not invoice or not invoice.client:
        return False

    client = invoice.client
    display_name = client.get_full_name() or client.first_name or client.email.split('@')[0]

    return EmailService.send_email(
        recipient_email=client.email,
        subject=f"Invoice {invoice.invoice_number} from Fittner",
        template_name="emails/invoice.html",
        context={
            'invoice': invoice,
            'recipient_name': display_name,
            'action_url': 'http://127.0.0.1:8000/clients/invoices/',
        },
        email_type="INVOICE",
        idempotency_key=f"invoice:{invoice.id}:{invoice.invoice_number}",
        async_send=async_send,
    )


def send_verification_status_email(verification_request, async_send: bool = True) -> bool:
    """
    Send verification review result (APPROVED / REJECTED) to Trainer or Gym owner.
    """
    if not verification_request or not verification_request.user:
        return False

    user = verification_request.user
    display_name = user.get_full_name() or user.first_name or user.email.split('@')[0]
    status_display = verification_request.get_status_display()

    return EmailService.send_email(
        recipient_email=user.email,
        subject=f"Verification Update: {status_display} - Fittner",
        template_name="emails/verification_status.html",
        context={
            'verification_request': verification_request,
            'verification_type': verification_request.get_verification_type_display(),
            'status': verification_request.status,
            'admin_notes': verification_request.admin_notes,
            'recipient_name': display_name,
            'action_url': 'http://127.0.0.1:8000/',
        },
        email_type="VERIFICATION_STATUS",
        idempotency_key=f"verification:{verification_request.id}:{verification_request.status}",
        async_send=async_send,
    )


def send_membership_activation_email(membership, async_send: bool = True) -> bool:
    """
    Send membership activation confirmation email.
    """
    if not membership or not membership.user:
        return False

    user = membership.user
    display_name = user.get_full_name() or user.first_name or user.email.split('@')[0]

    return EmailService.send_email(
        recipient_email=user.email,
        subject=f"Membership Activated: {membership.plan.name}",
        template_name="emails/membership_activated.html",
        context={
            'membership': membership,
            'recipient_name': display_name,
            'action_url': 'http://127.0.0.1:8000/client/dashboard/',
        },
        email_type="MEMBERSHIP_ACTIVATION",
        idempotency_key=f"membership_activated:{membership.id}",
        async_send=async_send,
    )


def send_membership_expiry_email(membership, days_left: int = None, async_send: bool = True) -> bool:
    """
    Send membership expiration notice / reminder.
    """
    if not membership or not membership.user:
        return False

    user = membership.user
    display_name = user.get_full_name() or user.first_name or user.email.split('@')[0]
    subject = (
        f"Your Fittner membership expires in {days_left} days"
        if days_left and days_left > 0
        else "Your Fittner membership has expired"
    )

    return EmailService.send_email(
        recipient_email=user.email,
        subject=subject,
        template_name="emails/membership_expiry.html",
        context={
            'membership': membership,
            'days_left': days_left,
            'recipient_name': display_name,
            'action_url': 'http://127.0.0.1:8000/clients/payments/',
        },
        email_type="MEMBERSHIP_EXPIRY",
        idempotency_key=f"membership_expiry:{membership.id}:{days_left}",
        async_send=async_send,
    )


def send_account_notification_email(
    user,
    title: str,
    message: str,
    action_url: str = None,
    action_text: str = None,
    async_send: bool = True
) -> bool:
    """
    Send important account or security notification email.
    """
    if not user or not user.email:
        return False

    display_name = user.get_full_name() or user.first_name or user.email.split('@')[0]
    from django.utils import timezone
    date_str = timezone.now().strftime('%Y%m%d%H%M')

    return EmailService.send_email(
        recipient_email=user.email,
        subject=title,
        template_name="emails/account_notification.html",
        context={
            'user': user,
            'recipient_name': display_name,
            'title': title,
            'message': message,
            'action_url': action_url,
            'action_text': action_text,
        },
        email_type="ACCOUNT_NOTIFICATION",
        idempotency_key=f"account_notice:{user.id}:{title[:30]}:{date_str}",
        async_send=async_send,
    )


def send_verification_fee_confirmation_email(verification_request, async_send: bool = True) -> bool:
    """
    Send confirmation email after the ₹500 verification application fee is paid.
    Informs the user their verification request is now under admin review.
    """
    if not verification_request or not verification_request.user:
        return False

    user = verification_request.user
    display_name = user.get_full_name() or user.first_name or user.email.split('@')[0]
    vtype = verification_request.get_verification_type_display()

    return EmailService.send_email(
        recipient_email=user.email,
        subject=f"Verification Application Submitted – {vtype} | Fittner",
        template_name="emails/verification_fee_paid.html",
        context={
            'verification_request': verification_request,
            'verification_type': vtype,
            'recipient_name': display_name,
            'action_url': 'http://127.0.0.1:8000/',
        },
        email_type="VERIFICATION_FEE_PAID",
        idempotency_key=f"verification_fee_paid:{verification_request.id}",
        async_send=async_send,
    )
