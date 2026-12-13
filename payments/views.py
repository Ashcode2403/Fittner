from rest_framework import generics
from accounts.permissions import IsClientOrTrainer

from .models import Payment
from .serializers import PaymentSerializer
from django.utils import timezone


from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from bookings.models import Booking
import calendar


def add_months(value, months):
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)
from django.utils import timezone
from memberships.models import Membership


from invoices.models import Invoice
from notifications.models import Notification
from notifications.email_service import (
    send_payment_confirmation_email,
    send_invoice_email,
    send_booking_confirmation_email,
    send_membership_activation_email,
    send_verification_fee_confirmation_email,
)


class PaymentListCreateView(generics.ListCreateAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsClientOrTrainer]

    def get_queryset(self):
        return (
            Payment.objects
            .filter(client=self.request.user)
            .select_related(
                'booking',
                'booking__trainer__user',
                'booking__service',
            )
            .order_by('-created_at')
        )


class PaymentDetailView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsClientOrTrainer]

    def get_queryset(self):
        return (
            Payment.objects
            .filter(client=self.request.user)
            .select_related(
                'booking',
                'booking__trainer__user',
                'booking__service',
            )
        )
    

class PaymentSuccessView(APIView):
    permission_classes = [IsClientOrTrainer]

    def post(self, request, pk):
        try:
            payment = (
                Payment.objects
                .select_related(
                    'booking',
                    'booking__trainer',
                    'booking__trainer__user',
                    'membership_plan',
                )
                .get(
                    id=pk,
                    client=request.user
                )
            )
        except Payment.DoesNotExist:
            return Response(
                {'detail': 'Payment not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if payment.status == Payment.Status.SUCCESS:
            return Response(
                {'detail': 'Payment is already successful.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if payment.status != Payment.Status.PENDING:
            return Response(
                {'detail': 'This payment cannot be completed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment.status = Payment.Status.SUCCESS
        payment.paid_at = timezone.now()
        payment.save(
            update_fields=[
                'status',
                'paid_at',
                'updated_at'
            ]
        )

        # ---------------------------------
        # BOOKING PAYMENT
        # ---------------------------------

        if payment.booking:
            booking = payment.booking

            if booking.status == Booking.Status.CANCELLED:
                return Response(
                    {
                        'detail':
                            'The booking was cancelled before payment '
                            'could be completed.'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if booking.status == Booking.Status.PENDING:
                booking.status = Booking.Status.CONFIRMED
                booking.save(
                    update_fields=[
                        'status',
                        'updated_at'
                    ]
                )

            invoice, created = Invoice.objects.get_or_create(
                booking=booking,
                defaults={
                    'payment': payment,
                    'client': payment.client,
                    'amount': payment.amount,
                    'currency': payment.currency,
                    'status': Invoice.Status.PAID,
                    'issued_at': timezone.now(),
                }
            )

            Notification.objects.create(
                recipient=payment.client,
                notification_type=Notification.NotificationType.PAYMENT,
                title='Payment successful',
                message=(
                    f'Payment of {payment.currency} '
                    f'{payment.amount} was successful.'
                ),
                related_object_id=payment.id,
            )

            Notification.objects.create(
                recipient=booking.trainer.user,
                notification_type=Notification.NotificationType.PAYMENT,
                title='Payment received',
                message=(
                    f'Payment of {payment.currency} '
                    f'{payment.amount} was received for the booking.'
                ),
                related_object_id=payment.id,
            )

            send_payment_confirmation_email(payment)
            send_invoice_email(invoice)
            send_booking_confirmation_email(booking)

            return Response({
                'message': 'Booking payment successful.',
                'payment_id': payment.id,
                'booking_id': booking.id,
                'booking_status': booking.status,
                'invoice_id': invoice.id,
                'invoice_number': invoice.invoice_number,
            })

        # ---------------------------------
        # MEMBERSHIP PAYMENT
        # ---------------------------------

        if payment.membership_plan:
            plan = payment.membership_plan

            today = timezone.localdate()

            start_date = today

            if plan.duration_months == 1:
                end_date = add_months(today, 1)
            elif plan.duration_months == 3:
                end_date = add_months(today, 3)
            elif plan.duration_months == 12:
                end_date = add_months(today, 12)
            else:
                return Response(
                    {
                        'detail':
                            'Unsupported membership duration.'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            membership = Membership.objects.create(
                user=payment.client,
                plan=plan,
                payment=payment,
                start_date=start_date,
                end_date=end_date,
                status=Membership.Status.ACTIVE,
                auto_renew=False,
            )

            Notification.objects.create(
                recipient=payment.client,
                notification_type=Notification.NotificationType.MEMBERSHIP,
                title='Membership activated',
                message=(
                    f'Your {plan.name} membership is now active '
                    f'until {end_date}.'
                ),
                related_object_id=membership.id,
            )

            send_payment_confirmation_email(payment)
            send_membership_activation_email(membership)

            return Response({
                'message': 'Membership payment successful.',
                'payment_id': payment.id,
                'membership_id': membership.id,
                'membership_status': membership.status,
                'start_date': membership.start_date,
                'end_date': membership.end_date,
            })

        # ---------------------------------
        # VERIFICATION FEE PAYMENT
        # ---------------------------------

        if payment.verification_request:
            vr = payment.verification_request

            # Mark the verification request as fee-paid so admins can see it
            vr.payment_fee_paid = True
            vr.save(update_fields=['payment_fee_paid', 'updated_at'])

            Notification.objects.create(
                recipient=payment.client,
                notification_type=Notification.NotificationType.PAYMENT,
                title='Verification fee paid',
                message=(
                    f'Your ₹{payment.amount} verification application fee '
                    f'was received. Your {vr.get_verification_type_display()} '
                    f'verification is now under review.'
                ),
                related_object_id=payment.id,
            )

            send_payment_confirmation_email(payment)
            send_verification_fee_confirmation_email(vr)

            return Response({
                'message': 'Verification fee payment successful. Your application is now under review.',
                'payment_id': payment.id,
                'verification_request_id': vr.id,
                'verification_status': vr.status,
            })

        return Response(
            {'detail': 'Invalid payment type.'},
            status=status.HTTP_400_BAD_REQUEST
        )