# verification/views.py - API views for VerificationRequest, gated behind Rs.500 fee.

from decimal import Decimal

from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from payments.models import Payment

from .models import VerificationRequest
from .serializers import VerificationRequestSerializer

# ── Constants ────────────────────────────────────────────────────────────────

VERIFICATION_FEE = Decimal('500.00')
VERIFICATION_FEE_CURRENCY = 'INR'


# ── Existing read-only / list views ──────────────────────────────────────────

class VerificationRequestListView(
    generics.ListAPIView
):
    "Return only paid (properly submitted) verification requests."
    serializer_class = VerificationRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            VerificationRequest.objects
            .filter(user=self.request.user, payment_fee_paid=True)
            .order_by('-created_at')
        )


class VerificationRequestDetailView(
    generics.RetrieveAPIView
):
    serializer_class = VerificationRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return VerificationRequest.objects.filter(
            user=self.request.user,
            payment_fee_paid=True,
        )


# ── New: initiate verification payment ──────────────────────────────────────

class InitiateVerificationPaymentView(APIView):
    # POST /api/v1/verification/initiate-payment/
    # Validates eligibility, stores document, creates draft VerificationRequest + pending Payment.
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        user = request.user
        verification_type = request.data.get('verification_type', '').upper()
        document = request.FILES.get('document')
        document_name = request.data.get('document_name', '').strip()

        # ── Role check ───────────────────────────────────────────────────────
        if verification_type == 'TRAINER' and user.role != 'TRAINER':
            return Response(
                {'detail': 'Only trainers can submit trainer verification.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if verification_type == 'GYM' and user.role != 'GYM':
            return Response(
                {'detail': 'Only gym owners can submit gym verification.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if verification_type not in ('TRAINER', 'GYM'):
            return Response(
                {'detail': 'verification_type must be TRAINER or GYM.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── Document required ────────────────────────────────────────────────
        if not document:
            return Response(
                {'detail': 'A document file is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if document.size > 10 * 1024 * 1024:
            return Response(
                {'detail': 'Document size cannot exceed 10 MB.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── Duplicate check (only paid + pending requests block re-submission)
        already_pending = VerificationRequest.objects.filter(
            user=user,
            verification_type=verification_type,
            status=VerificationRequest.Status.PENDING,
            payment_fee_paid=True,
        ).exists()

        if already_pending:
            return Response(
                {'detail': 'You already have a pending verification request.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── Create draft VerificationRequest (fee not yet paid) ──────────────
        verification_request = VerificationRequest.objects.create(
            user=user,
            verification_type=verification_type,
            document=document,
            document_name=document_name or document.name,
            payment_fee_paid=False,          # becomes True on payment success
            status=VerificationRequest.Status.PENDING,
        )

        # ── Create pending Payment tied to this VerificationRequest ──────────
        payment = Payment.objects.create(
            client=user,
            verification_request=verification_request,
            amount=VERIFICATION_FEE,
            currency=VERIFICATION_FEE_CURRENCY,
            status=Payment.Status.PENDING,
            method=Payment.Method.RAZORPAY,
            notes=f'Verification application fee — {verification_type}',
        )

        return Response(
            {
                'payment_id': payment.id,
                'verification_request_id': verification_request.id,
                'amount': str(VERIFICATION_FEE),
                'currency': VERIFICATION_FEE_CURRENCY,
                'message': (
                    f'Draft verification request created. '
                    f'Complete the ₹{int(VERIFICATION_FEE)} payment to submit.'
                ),
            },
            status=status.HTTP_201_CREATED,
        )
