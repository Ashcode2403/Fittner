import json
from decimal import Decimal
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User, AuditLog, PlatformSetting, SupportTicket
from trainers.models import TrainerProfile
from verification.models import VerificationRequest
from bookings.models import Booking
from memberships.models import MembershipPlan, Membership
from payments.models import Payment


class AdminPortalTestSuite(APITestCase):

    def setUp(self):
        # 1. Admin user
        self.admin_user = User.objects.create_user(
            email='admin_test@fittner.com',
            password='AdminPassword123!',
            first_name='Admin',
            last_name='User',
            role=User.Role.ADMIN,
        )

        # 2. Superuser (no explicit ADMIN role, tests is_superuser branch)
        self.super_user = User.objects.create_user(
            email='superuser_test@fittner.com',
            password='SuperPassword123!',
            first_name='Super',
            last_name='User',
            role=User.Role.CLIENT,
            is_superuser=True,
            is_staff=True,
        )

        # 3. Regular client user
        self.client_user = User.objects.create_user(
            email='client_test@fittner.com',
            password='ClientPassword123!',
            first_name='Regular',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        # 4. Regular trainer user
        self.trainer_user = User.objects.create_user(
            email='trainer_test@fittner.com',
            password='TrainerPassword123!',
            first_name='Pro',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )
        self.trainer_profile = TrainerProfile.objects.create(
            user=self.trainer_user,
            years_of_experience=4,
            consultation_fee=1200,
            is_verified=False,
        )

        # 5. Regular gym user
        self.gym_user = User.objects.create_user(
            email='gym_test@fittner.com',
            password='GymPassword123!',
            first_name='Elite',
            last_name='Gym',
            role=User.Role.GYM,
        )

    # =========================================================================
    # 1. PERMISSIONS TESTS
    # =========================================================================

    def test_unauthenticated_user_denied(self):
        """Unauthenticated requests must be rejected with 401."""
        response = self.client.get('/api/v1/admin/dashboard/stats/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_client_role_denied(self):
        """Clients must be rejected with 403 Forbidden."""
        self.client.force_authenticate(user=self.client_user)
        response = self.client.get('/api/v1/admin/dashboard/stats/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_trainer_role_denied(self):
        """Trainers must be rejected with 403 Forbidden."""
        self.client.force_authenticate(user=self.trainer_user)
        response = self.client.get('/api/v1/admin/dashboard/stats/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_gym_role_denied(self):
        """Gyms must be rejected with 403 Forbidden."""
        self.client.force_authenticate(user=self.gym_user)
        response = self.client.get('/api/v1/admin/dashboard/stats/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_role_allowed(self):
        """Platform admins with role=ADMIN must be allowed access."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/v1/admin/dashboard/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_superuser_allowed(self):
        """Superusers must be allowed access even if role is not ADMIN."""
        self.client.force_authenticate(user=self.super_user)
        response = self.client.get('/api/v1/admin/dashboard/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # =========================================================================
    # 2. AUDIT LOG IMMUTABILITY TESTS
    # =========================================================================

    def test_audit_log_cannot_be_updated(self):
        """AuditLog records must be strictly append-only (editing raises ValueError)."""
        log = AuditLog.objects.create(
            admin=self.admin_user,
            action=AuditLog.Action.USER_SUSPEND,
            object_repr='test@example.com',
            detail='Initial note',
        )
        self.assertIsNotNone(log.pk)

        log.detail = 'Attempted modification'
        with self.assertRaises(ValueError) as ctx:
            log.save()
        self.assertIn('immutable', str(ctx.exception).lower())

    def test_audit_log_cannot_be_deleted(self):
        """AuditLog records must never be deleted (deletion raises ValueError)."""
        log = AuditLog.objects.create(
            admin=self.admin_user,
            action=AuditLog.Action.USER_UNSUSPEND,
            object_repr='test@example.com',
            detail='Initial note',
        )
        with self.assertRaises(ValueError) as ctx:
            log.delete()
        self.assertIn('cannot be deleted', str(ctx.exception).lower())

    # =========================================================================
    # 3. PLATFORM SETTING TESTS
    # =========================================================================

    def test_platform_setting_get_and_fallback(self):
        """PlatformSetting.get() retrieves value and returns fallback when missing."""
        PlatformSetting.objects.create(
            key='TEST_CONFIG',
            value='42',
            description='Test config',
        )
        self.assertEqual(PlatformSetting.get('TEST_CONFIG'), '42')
        self.assertEqual(PlatformSetting.get('NON_EXISTENT_KEY', 'default_val'), 'default_val')

    # =========================================================================
    # 4. DASHBOARD STATS API
    # =========================================================================

    def test_dashboard_stats_structure(self):
        """Dashboard stats API returns proper dictionary format with accurate counts."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/v1/admin/dashboard/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()

        self.assertIn('users', data)
        self.assertIn('bookings', data)
        self.assertIn('verification', data)
        self.assertIn('memberships', data)
        self.assertIn('revenue', data)
        self.assertIn('support', data)
        self.assertGreaterEqual(data['users']['total'], 5)

    # =========================================================================
    # 5. USER SUSPENSION AND ACTIVATION WORKFLOW
    # =========================================================================

    def test_admin_can_suspend_and_unsuspend_user(self):
        """Admin can suspend a regular user with reason, then lift suspension."""
        self.client.force_authenticate(user=self.admin_user)

        # 1. Suspend client
        suspend_res = self.client.post(
            f'/api/v1/admin/users/{self.client_user.id}/suspend/',
            data={'reason': 'Violating terms of service.'},
            format='json',
        )
        self.assertEqual(suspend_res.status_code, status.HTTP_200_OK)

        self.client_user.refresh_from_db()
        self.assertTrue(self.client_user.is_suspended)
        self.assertEqual(self.client_user.suspension_reason, 'Violating terms of service.')
        self.assertIsNotNone(self.client_user.suspended_at)

        # Verify audit log was created
        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.USER_SUSPEND,
                target_user=self.client_user,
            ).exists()
        )

        # 2. Unsuspend client
        unsuspend_res = self.client.post(
            f'/api/v1/admin/users/{self.client_user.id}/unsuspend/',
            data={},
            format='json',
        )
        self.assertEqual(unsuspend_res.status_code, status.HTTP_200_OK)

        self.client_user.refresh_from_db()
        self.assertFalse(self.client_user.is_suspended)
        self.assertEqual(self.client_user.suspension_reason, '')
        self.assertIsNone(self.client_user.suspended_at)

    def test_admin_cannot_suspend_protected_admin_or_superuser(self):
        """Admin protection rule prevents suspending another admin or superuser."""
        self.client.force_authenticate(user=self.admin_user)

        # Attempt to suspend superuser
        response = self.client.post(
            f'/api/v1/admin/users/{self.super_user.id}/suspend/',
            data={'reason': 'Should fail'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.super_user.refresh_from_db()
        self.assertFalse(self.super_user.is_suspended)

    # =========================================================================
    # 6. VERIFICATION APPROVE & REJECT WORKFLOW
    # =========================================================================

    def test_verification_approval_and_rejection(self):
        """Admin can approve a verification request, updating profile verified status."""
        vr = VerificationRequest.objects.create(
            user=self.trainer_user,
            verification_type='TRAINER',
            status='PENDING',
            payment_fee_paid=True,
            document_name='cert.pdf',
        )

        self.client.force_authenticate(user=self.admin_user)

        # Approve
        approve_res = self.client.post(
            f'/api/v1/admin/verifications/{vr.id}/action/',
            data={'action': 'APPROVE', 'reason': 'All documents verified.'},
            format='json',
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)

        vr.refresh_from_db()
        self.assertEqual(vr.status, 'APPROVED')
        self.trainer_profile.refresh_from_db()
        self.assertTrue(self.trainer_profile.is_verified)

        # Revoke/Reject requires reason
        revoke_res = self.client.post(
            f'/api/v1/admin/verifications/{vr.id}/action/',
            data={'action': 'REVOKE', 'reason': 'Invalid accreditation found.'},
            format='json',
        )
        self.assertEqual(revoke_res.status_code, status.HTTP_200_OK)
        vr.refresh_from_db()
        self.assertEqual(vr.status, 'REJECTED')
        self.trainer_profile.refresh_from_db()
        self.assertFalse(self.trainer_profile.is_verified)

    # =========================================================================
    # 7. SUPPORT TICKET CREATION & REPLY
    # =========================================================================

    def test_client_submits_ticket_and_admin_replies(self):
        """Authenticated client submits a ticket; Admin replies and marks resolved."""
        # Client submits ticket
        self.client.force_authenticate(user=self.client_user)
        create_res = self.client.post(
            '/api/v1/admin/tickets/create/',
            data={
                'subject': 'Booking payment issue',
                'description': 'Payment succeeded but booking shows pending.',
                'category': 'BILLING',
                'priority': 'HIGH',
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        ticket_id = create_res.json()['ticket_id']

        ticket = SupportTicket.objects.get(pk=ticket_id)
        self.assertEqual(ticket.submitter, self.client_user)
        self.assertEqual(ticket.status, 'OPEN')

        # Admin replies
        self.client.force_authenticate(user=self.admin_user)
        reply_res = self.client.post(
            f'/api/v1/admin/tickets/{ticket_id}/reply/',
            data={
                'reply': 'We have manually confirmed your booking.',
                'status': 'RESOLVED',
            },
            format='json',
        )
        self.assertEqual(reply_res.status_code, status.HTTP_200_OK)

        ticket.refresh_from_db()
        self.assertEqual(ticket.admin_reply, 'We have manually confirmed your booking.')
        self.assertEqual(ticket.status, 'RESOLVED')
        self.assertEqual(ticket.assigned_admin, self.admin_user)
        self.assertIsNotNone(ticket.resolved_at)

    # =========================================================================
    # 8. PLATFORM SETTINGS MANAGEMENT API
    # =========================================================================

    def test_admin_update_platform_setting(self):
        """Admin can update platform setting value via PATCH endpoint."""
        setting = PlatformSetting.objects.create(
            key='VERIFICATION_FEE_TEST',
            value='500',
            description='Test verification fee',
        )

        self.client.force_authenticate(user=self.admin_user)
        patch_res = self.client.patch(
            f'/api/v1/admin/settings/{setting.id}/',
            data={'value': '750'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)

        setting.refresh_from_db()
        self.assertEqual(setting.value, '750')

        # Verify setting change audit logged
        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.SETTING_CHANGE,
                object_repr='VERIFICATION_FEE_TEST',
            ).exists()
        )
