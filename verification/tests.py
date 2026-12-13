from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from trainers.models import TrainerProfile
from .models import VerificationRequest
from payments.models import Payment


class VerificationTests(APITestCase):

    def setUp(self):
        self.trainer_user = User.objects.create_user(
            email='trainer@test.com',
            password='StrongPassword123!',
            first_name='John',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )

        self.other_trainer_user = User.objects.create_user(
            email='othertrainer@test.com',
            password='StrongPassword123!',
            first_name='Other',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )

        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        self.trainer = TrainerProfile.objects.create(
            user=self.trainer_user,
            years_of_experience=5,
            consultation_fee=1000,
            is_verified=False,
        )

        self.other_trainer = TrainerProfile.objects.create(
            user=self.other_trainer_user,
            years_of_experience=3,
            consultation_fee=800,
            is_verified=False,
        )

        self.client.force_authenticate(
            user=self.trainer_user
        )

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _make_pdf(self, name='doc.pdf'):
        return SimpleUploadedFile(
            name,
            b'%PDF-1.4 fake verification document',
            content_type='application/pdf',
        )

    def _initiate_and_pay(self, verification_type='TRAINER', document=None):
        # Helper: calls initiate-payment, then immediately marks payment as success.
        # Returns (success_response, VerificationRequest) tuple.
        if document is None:
            document = self._make_pdf()

        init_url = reverse('verification-initiate-payment')
        init_res = self.client.post(
            init_url,
            {
                'verification_type': verification_type,
                'document_name': 'Test Certificate',
                'document': document,
            },
            format='multipart',
        )
        if init_res.status_code != 201:
            return init_res, None

        payment_id = init_res.data['payment_id']
        vr_id = init_res.data['verification_request_id']

        success_url = reverse('payment-success', kwargs={'pk': payment_id})
        success_res = self.client.post(success_url, {}, format='json')

        vr = VerificationRequest.objects.get(id=vr_id)
        return success_res, vr

    # ── Tests ──────────────────────────────────────────────────────────────────

    def test_trainer_can_submit_trainer_verification(self):
        # Full happy path: initiate-payment -> payment success -> VR is paid+pending.
        success_res, vr = self._initiate_and_pay('TRAINER')


        self.assertEqual(success_res.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(vr)
        self.assertEqual(vr.verification_type, VerificationRequest.VerificationType.TRAINER)
        self.assertEqual(vr.status, VerificationRequest.Status.PENDING)
        self.assertTrue(vr.payment_fee_paid)

    def test_trainer_cannot_submit_gym_verification(self):
        # A TRAINER user trying to submit GYM verification should get 403.
        init_url = reverse('verification-initiate-payment')
        response = self.client.post(
            init_url,
            {
                'verification_type': 'GYM',
                'document_name': 'Gym Document',
                'document': self._make_pdf(),
            },
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(VerificationRequest.objects.count(), 0)

    def test_duplicate_pending_verification_rejected(self):
        # If a user already has a PAID+PENDING request, a second initiation should be rejected.
        # Create an already-paid pending request directly
        VerificationRequest.objects.create(
            user=self.trainer_user,
            verification_type=VerificationRequest.VerificationType.TRAINER,
            document_name='Existing Certificate',
            status=VerificationRequest.Status.PENDING,
            payment_fee_paid=True,   # already paid -> blocks re-submission
        )

        init_url = reverse('verification-initiate-payment')
        response = self.client.post(
            init_url,
            {
                'verification_type': 'TRAINER',
                'document_name': 'Another Certificate',
                'document': self._make_pdf(),
            },
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # Only the original request should exist (no new draft created)
        self.assertEqual(VerificationRequest.objects.count(), 1)

    def test_verification_list_only_shows_own_requests(self):
        # GET /api/v1/verification/ should only return the authenticated user's own paid requests.
        own_request = VerificationRequest.objects.create(
            user=self.trainer_user,
            verification_type=VerificationRequest.VerificationType.TRAINER,
            document_name='My Certificate',
            payment_fee_paid=True,   # must be paid to appear in list
        )

        # Another trainer's request — should not appear in this user's list
        VerificationRequest.objects.create(
            user=self.other_trainer_user,
            verification_type=VerificationRequest.VerificationType.TRAINER,
            document_name='Other Certificate',
            payment_fee_paid=True,
        )

        url = reverse('verification-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], own_request.id)

    def test_unpaid_draft_not_shown_in_list(self):
        # A draft VerificationRequest with payment_fee_paid=False should NOT appear in list.
        VerificationRequest.objects.create(
            user=self.trainer_user,
            verification_type=VerificationRequest.VerificationType.TRAINER,
            document_name='Draft Certificate',
            payment_fee_paid=False,   # unpaid draft -> invisible
        )

        url = reverse('verification-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_approval_marks_trainer_verified(self):
        verification = VerificationRequest.objects.create(
            user=self.trainer_user,
            verification_type=VerificationRequest.VerificationType.TRAINER,
            document_name='Trainer Certificate',
            status=VerificationRequest.Status.PENDING,
            payment_fee_paid=True,
        )

        verification.status = VerificationRequest.Status.APPROVED
        verification.save()

        self.trainer.refresh_from_db()

        self.assertTrue(self.trainer.is_verified)

    def test_rejection_keeps_trainer_unverified(self):
        verification = VerificationRequest.objects.create(
            user=self.trainer_user,
            verification_type=VerificationRequest.VerificationType.TRAINER,
            document_name='Trainer Certificate',
            status=VerificationRequest.Status.PENDING,
            payment_fee_paid=True,
        )

        verification.status = VerificationRequest.Status.REJECTED
        verification.save()

        self.trainer.refresh_from_db()

        self.assertFalse(self.trainer.is_verified)
