from rest_framework import generics
from accounts.permissions import IsClient, IsTrainer

from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    ListAPIView,
    RetrieveUpdateAPIView,
)

from datetime import datetime, timedelta

from django.utils import timezone

from trainers.models import TrainerAvailability
from trainers.models import TrainerService
from .models import Booking

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.models import Notification
from notifications.email_service import (
    send_booking_confirmation_email,
    send_booking_status_email,
)

from .models import Booking,TrainerProfile
from .serializers import BookingSerializer, TrainerBookingSerializer


class BookingListCreateView(generics.ListCreateAPIView):

    serializer_class = BookingSerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        return Booking.objects.filter(
            client=self.request.user
        ).select_related(
            'trainer__user',
            'service',
        ).order_by('-created_at')

    def perform_create(self, serializer):
        service = serializer.validated_data['service']

        serializer.save(
            client=self.request.user,
            trainer=service.trainer,
            price=service.price,
        )

    def perform_update(self, serializer):
        old_status = self.get_object().status

        booking = serializer.save()

        if old_status != booking.status:
            if booking.status == Booking.Status.CONFIRMED:
                Notification.objects.create(
                    recipient=booking.client,
                    notification_type=Notification.NotificationType.BOOKING,
                    title='Booking confirmed',
                    message=(
                        f'Your booking with '
                        f'{booking.trainer.user.get_full_name() or booking.trainer.user.email} '
                        f'has been confirmed.'
                    ),
                    related_object_id=booking.id,
                )
                send_booking_confirmation_email(booking)

            elif booking.status == Booking.Status.CANCELLED:
                Notification.objects.create(
                    recipient=booking.client,
                    notification_type=Notification.NotificationType.BOOKING,
                    title='Booking cancelled',
                    message=(
                        f'Your booking with '
                        f'{booking.trainer.user.get_full_name() or booking.trainer.user.email} '
                        f'has been cancelled.'
                    ),
                    related_object_id=booking.id,
                )
                send_booking_status_email(booking, previous_status=old_status)


class BookingDetailView(RetrieveUpdateAPIView):

    serializer_class = BookingSerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        return Booking.objects.filter(
            client=self.request.user
        ).select_related(
            'trainer__user',
            'service',
        )


class TrainerBookingListView(generics.ListAPIView):

    serializer_class = TrainerBookingSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        try:
            trainer = self.request.user.trainer_profile
        except TrainerProfile.DoesNotExist:
            return Booking.objects.none()

        return Booking.objects.filter(
            trainer=trainer
        ).select_related(
            'client',
            'service',
        ).order_by(
            'booking_date',
            'start_time',
        )


class TrainerBookingDetailView(RetrieveUpdateAPIView):

    serializer_class = TrainerBookingSerializer
    permission_classes = [IsTrainer]

    def get_queryset(self):
        try:
            trainer = self.request.user.trainer_profile
        except TrainerProfile.DoesNotExist:
            return Booking.objects.none()

        return Booking.objects.filter(
            trainer=trainer
        ).select_related(
            'client',
            'service',
        )

    def perform_update(self, serializer):
        old_status = self.get_object().status
        booking = serializer.save()
        if old_status != booking.status:
            if booking.status == Booking.Status.CONFIRMED:
                Notification.objects.create(
                    recipient=booking.client,
                    notification_type=Notification.NotificationType.BOOKING,
                    title='Booking confirmed',
                    message=(
                        f'Your booking with '
                        f'{booking.trainer.user.get_full_name() or booking.trainer.user.email} '
                        f'has been confirmed.'
                    ),
                    related_object_id=booking.id,
                )
                send_booking_confirmation_email(booking)
            elif booking.status == Booking.Status.CANCELLED:
                Notification.objects.create(
                    recipient=booking.client,
                    notification_type=Notification.NotificationType.BOOKING,
                    title='Booking cancelled by trainer',
                    message=(
                        f'Your booking with '
                        f'{booking.trainer.user.get_full_name() or booking.trainer.user.email} '
                        f'has been cancelled.'
                    ),
                    related_object_id=booking.id,
                )
                send_booking_status_email(booking, previous_status=old_status)
            elif booking.status == Booking.Status.COMPLETED:
                Notification.objects.create(
                    recipient=booking.client,
                    notification_type=Notification.NotificationType.BOOKING,
                    title='Booking completed',
                    message=(
                        f'Your session with '
                        f'{booking.trainer.user.get_full_name() or booking.trainer.user.email} '
                        f'is marked as completed.'
                    ),
                    related_object_id=booking.id,
                )
                send_booking_status_email(booking, previous_status=old_status)

class BookingCancelView(APIView):
    permission_classes = [IsClient]

    def post(self, request, pk):
        try:
            booking = Booking.objects.get(
                pk=pk,
                client=request.user
            )
        except Booking.DoesNotExist:
            return Response(
                {'detail': 'Booking not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if booking.status == Booking.Status.CANCELLED:
            return Response(
                {'detail': 'Booking is already cancelled.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if booking.status == Booking.Status.COMPLETED:
            return Response(
                {'detail': 'Completed bookings cannot be cancelled.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reason = request.data.get('cancellation_reason', '').strip()

        if len(reason) < 3:
            return Response(
                {
                    'cancellation_reason':
                    'Please provide a valid cancellation reason.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        booking.status = Booking.Status.CANCELLED
        booking.cancellation_reason = reason
        booking.save(
            update_fields=[
                'status',
                'cancellation_reason',
                'updated_at'
            ]
        )
        Notification.objects.create(
            recipient=booking.trainer.user,
            notification_type=Notification.NotificationType.BOOKING,
            title='Booking cancelled by client',
            message=(
                f'{booking.client.get_full_name() or booking.client.email} '
                f'has cancelled the booking scheduled for '
                f'{booking.booking_date}.'
            ),
            related_object_id=booking.id,
        )
        send_booking_status_email(booking, previous_status=Booking.Status.PENDING)

        return Response(
            {
                'message': 'Booking cancelled successfully.',
                'booking_id': booking.id,
                'status': booking.status,
                'cancellation_reason': booking.cancellation_reason,
            },
            status=status.HTTP_200_OK
        )

class BookingAvailabilityView(APIView):
    permission_classes = [IsClient]

    def get(self, request):
        service_id = request.query_params.get('service') or request.query_params.get('service_id')
        booking_date = request.query_params.get('date') or request.query_params.get('booking_date')

        if not service_id:
            return Response(
                {'service': 'Service ID is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not booking_date:
            return Response(
                {'date': 'Booking date is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            service = TrainerService.objects.select_related(
                'trainer',
                'trainer__user'
            ).get(
                id=service_id,
                is_active=True
            )
        except TrainerService.DoesNotExist:
            return Response(
                {'service': 'Service not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            selected_date = datetime.strptime(
                booking_date,
                '%Y-%m-%d'
            ).date()
        except ValueError:
            return Response(
                {'date': 'Use date format YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if selected_date < timezone.localdate():
            return Response(
                {'date': 'Booking date cannot be in the past.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        trainer = service.trainer

        availability = TrainerAvailability.objects.filter(
            trainer=trainer,
            day_of_week=selected_date.weekday(),
            is_available=True,
        ).order_by('start_time')

        if not availability.exists():
            return Response({
                'service': service.id,
                'trainer': trainer.id,
                'date': selected_date,
                'duration_minutes': service.duration_minutes,
                'slots': [],
            })

        existing_bookings = Booking.objects.filter(
            trainer=trainer,
            booking_date=selected_date,
            status__in=[
                Booking.Status.PENDING,
                Booking.Status.CONFIRMED,
            ],
        ).order_by('start_time')

        slots = []

        for availability_period in availability:

            current_datetime = datetime.combine(
                selected_date,
                availability_period.start_time
            )

            availability_end = datetime.combine(
                selected_date,
                availability_period.end_time
            )

            while (
                current_datetime + timedelta(
                    minutes=service.duration_minutes
                )
                <= availability_end
            ):
                slot_start = current_datetime.time()

                slot_end_datetime = (
                    current_datetime
                    + timedelta(minutes=service.duration_minutes)
                )

                slot_end = slot_end_datetime.time()

                is_booked = existing_bookings.filter(
                    start_time__lt=slot_end,
                    end_time__gt=slot_start,
                ).exists()

                if not is_booked:
                    slots.append({
                        'start_time': slot_start.strftime('%H:%M:%S'),
                        'end_time': slot_end.strftime('%H:%M:%S'),
                    })

                current_datetime += timedelta(
                    minutes=service.duration_minutes
                )

        return Response({
            'service': service.id,
            'service_name': service.name,
            'trainer': trainer.id,
            'trainer_name': (
                trainer.user.get_full_name()
                or trainer.user.email
            ),
            'date': selected_date,
            'duration_minutes': service.duration_minutes,
            'slots': slots,
        })