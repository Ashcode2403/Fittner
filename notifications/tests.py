from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from .models import Notification


class NotificationTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        self.other_user = User.objects.create_user(
            email='other@test.com',
            password='StrongPassword123!',
            first_name='Other',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        self.notification = Notification.objects.create(
            recipient=self.user,
            notification_type=Notification.NotificationType.GENERAL,
            title='Test notification',
            message='This is a test notification.',
        )

        Notification.objects.create(
            recipient=self.other_user,
            notification_type=Notification.NotificationType.GENERAL,
            title='Other notification',
            message='This belongs to another user.',
        )

        self.client.force_authenticate(user=self.user)

    def test_user_can_only_see_own_notifications(self):
        url = reverse('notification-list')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

        self.assertEqual(
            response.data[0]['id'],
            self.notification.id,
        )

    def test_mark_all_notifications_read(self):
        Notification.objects.create(
            recipient=self.user,
            notification_type=Notification.NotificationType.BOOKING,
            title='Booking',
            message='Booking notification.',
        )

        url = reverse('notification-mark-all-read')

        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Notification.objects.filter(
                recipient=self.user,
                is_read=False,
            ).count(),
            0,
        )

    def test_unread_count(self):
        url = reverse('notification-unread-count')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data['unread_count'],
            1,
        )


from unittest.mock import patch
from django.core import mail
from .models import EmailLog
from .email_service import (
    EmailService,
    send_welcome_email,
    send_account_notification_email,
)


class EmailServiceTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='newuser@test.com',
            password='StrongPassword123!',
            first_name='Alex',
            last_name='Fitt',
            role=User.Role.CLIENT,
        )

    def test_send_welcome_email(self):
        result = send_welcome_email(self.user, async_send=False)
        self.assertTrue(result)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Welcome to Fittner", mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].to, ['newuser@test.com'])
        self.assertTrue(
            EmailLog.objects.filter(
                recipient='newuser@test.com',
                email_type='WELCOME',
                status=EmailLog.Status.SENT,
            ).exists()
        )

    def test_prevent_duplicate_emails(self):
        first_send = send_welcome_email(self.user, async_send=False)
        self.assertTrue(first_send)
        self.assertEqual(len(mail.outbox), 1)

        # Second send with same user should be blocked by idempotency
        second_send = send_welcome_email(self.user, async_send=False)
        self.assertFalse(second_send)
        self.assertEqual(len(mail.outbox), 1)

    def test_handle_smtp_failure_gracefully(self):
        with patch.object(mail.EmailMultiAlternatives, 'send', side_effect=Exception("SMTP Connection timed out")):
            result = send_account_notification_email(
                self.user,
                title="Security Alert",
                message="New login from unusual device.",
                async_send=False,
            )
            self.assertFalse(result)

        # Ensure failure is recorded in EmailLog and did not raise an unhandled error
        failed_log = EmailLog.objects.filter(
            recipient='newuser@test.com',
            email_type='ACCOUNT_NOTIFICATION',
            status=EmailLog.Status.FAILED,
        ).first()
        self.assertIsNotNone(failed_log)
        self.assertIn("SMTP Connection timed out", failed_log.error_message)

    def test_registration_triggers_welcome_email(self):
        url = reverse('register')
        data = {
            'email': 'brandnew@test.com',
            'first_name': 'Brand',
            'last_name': 'New',
            'phone': '9876543210',
            'role': User.Role.CLIENT,
            'password': 'SecurePassword123!',
            'password_confirm': 'SecurePassword123!',
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            EmailLog.objects.filter(
                recipient='brandnew@test.com',
                email_type='WELCOME',
                status=EmailLog.Status.SENT,
            ).exists()
        )