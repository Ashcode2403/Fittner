from datetime import time, timedelta
from django.utils import timezone
from django.urls import reverse
from rest_framework import response, status
from rest_framework.test import APITestCase

from accounts.models import User
from trainers.models import TrainerProfile, TrainerService, TrainerAvailability
from .models import Booking


class BookingTests(APITestCase):

    def setUp(self):
        # Client
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        # Second client
        self.other_client = User.objects.create_user(
            email='other@test.com',
            password='StrongPassword123!',
            first_name='Other',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        # Trainer
        self.trainer_user = User.objects.create_user(
            email='trainer@test.com',
            password='StrongPassword123!',
            first_name='John',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )

        self.trainer = TrainerProfile.objects.create(
            user=self.trainer_user,
            years_of_experience=5,
            consultation_fee=1000,
        )

        # Service
        self.service = TrainerService.objects.create(
            trainer=self.trainer,
            name='Personal Training',
            description='One hour personal training session',
            price=1000,
            duration_minutes=60,
            is_active=True,
        )

        # Monday availability: 09:00 - 12:00
        TrainerAvailability.objects.create(
            trainer=self.trainer,
            day_of_week=0,
            start_time=time(9, 0),
            end_time=time(12, 0),
            is_available=True,
        )

        self.client.force_authenticate(user=self.client_user)

        today = timezone.localdate()
        days_ahead = (0 - today.weekday()) % 7
        if days_ahead <= 0:
            days_ahead += 7
        self.next_monday = str(today + timedelta(days=days_ahead))

    def test_create_booking(self):
        """
        Client should be able to create a valid booking.
        Trainer, end_time and price should be derived automatically.
        """

        url = reverse('booking-list-create')

        data = {
            'service': self.service.id,
            'booking_date': self.next_monday,
            'start_time': '09:00:00',
            'notes': 'First consultation',
        }

        response = self.client.post(
            url,
            data,
            format='json',
        )

        print("\n========== BOOKING CREATE DEBUG ==========")
        print("STATUS:", response.status_code)
        print("DATA:", response.data)
        print("==========================================")

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        booking = Booking.objects.get(
            client=self.client_user,
        )

        self.assertEqual(
            booking.trainer,
            self.trainer,
        )

        self.assertEqual(
            booking.price,
            self.service.price,
        )

        self.assertEqual(
            booking.start_time,
            time(9, 0),
        )

        self.assertEqual(
            booking.end_time,
            time(10, 0),
        )

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING,
        )

    def test_client_booking_list_and_detail_include_names(self):
        booking = Booking.objects.create(
            client=self.client_user,
            trainer=self.trainer,
            service=self.service,
            booking_date='2026-10-12',
            start_time=time(9, 0),
            end_time=time(10, 0),
            price=self.service.price,
        )

        list_response = self.client.get(reverse('booking-list-create'))
        detail_response = self.client.get(
            reverse('booking-detail', kwargs={'pk': booking.id})
        )
        list_booking = next(
            item for item in list_response.data if item['id'] == booking.id
        )

        for response_data in (list_booking, detail_response.data):
            self.assertEqual(response_data['trainer_name'], 'John Trainer')
            self.assertEqual(response_data['service_name'], 'Personal Training')

    def test_booking_outside_availability_rejected(self):
        """
        Booking should be rejected if the requested time
        is outside trainer availability.
        """

        url = reverse('booking-list-create')

        data = {
            'service': self.service.id,
            'booking_date': '2026-09-28',
            'start_time': '13:00:00',
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Booking.objects.count(),
            0,
        )

    def test_overlapping_booking_rejected(self):
        """
        A second booking overlapping an existing
        pending/confirmed booking should be rejected.
        """

        Booking.objects.create(
            client=self.client_user,
            trainer=self.trainer,
            service=self.service,
            booking_date='2026-09-28',
            start_time=time(9, 0),
            end_time=time(10, 0),
            price=self.service.price,
            status=Booking.Status.PENDING,
        )

        url = reverse('booking-list-create')

        data = {
            'service': self.service.id,
            'booking_date': '2026-09-28',
            'start_time': '09:30:00',
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Booking.objects.count(),
            1,
        )

    def test_other_client_cannot_access_booking(self):
        """
        A client must not be able to retrieve another
        client's booking.
        """

        booking = Booking.objects.create(
            client=self.client_user,
            trainer=self.trainer,
            service=self.service,
            booking_date='2026-09-28',
            start_time=time(9, 0),
            end_time=time(10, 0),
            price=self.service.price,
            status=Booking.Status.PENDING,
        )

        self.client.force_authenticate(user=self.other_client)

        url = reverse(
            'booking-detail',
            kwargs={'pk': booking.id},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_cancel_booking(self):
        """
        Client should be able to cancel their own pending booking.
        """

        booking = Booking.objects.create(
            client=self.client_user,
            trainer=self.trainer,
            service=self.service,
            booking_date='2026-09-28',
            start_time=time(9, 0),
            end_time=time(10, 0),
            price=self.service.price,
            status=Booking.Status.PENDING,
        )

        url = reverse(
            'booking-cancel',
            kwargs={'pk': booking.id},
        )

        data = {
            'cancellation_reason': 'Schedule conflict',
        }

        response = self.client.post(
            url,
            data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        booking.refresh_from_db()

        self.assertEqual(
            booking.status,
            Booking.Status.CANCELLED,
        )

        self.assertEqual(
            booking.cancellation_reason,
            'Schedule conflict',
        )


class TrainerBookingTests(APITestCase):

    def setUp(self):
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        self.other_client = User.objects.create_user(
            email='other@test.com',
            password='StrongPassword123!',
            first_name='Other',
            last_name='Client',
            role=User.Role.CLIENT,
        )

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

        self.trainer = TrainerProfile.objects.create(
            user=self.trainer_user,
            years_of_experience=5,
            consultation_fee=1000,
        )

        self.other_trainer = TrainerProfile.objects.create(
            user=self.other_trainer_user,
            years_of_experience=3,
            consultation_fee=800,
        )

        self.service = TrainerService.objects.create(
            trainer=self.trainer,
            name='Personal Training',
            price=1000,
            duration_minutes=60,
            is_active=True,
        )

        self.other_service = TrainerService.objects.create(
            trainer=self.other_trainer,
            name='Other Training',
            price=800,
            duration_minutes=60,
            is_active=True,
        )

        self.booking = Booking.objects.create(
            client=self.client_user,
            trainer=self.trainer,
            service=self.service,
            booking_date='2026-09-28',
            start_time=time(9, 0),
            end_time=time(10, 0),
            price=1000,
            status=Booking.Status.PENDING,
        )

        self.other_booking = Booking.objects.create(
            client=self.other_client,
            trainer=self.other_trainer,
            service=self.other_service,
            booking_date='2026-09-28',
            start_time=time(10, 0),
            end_time=time(11, 0),
            price=800,
            status=Booking.Status.PENDING,
        )

        self.client.force_authenticate(user=self.trainer_user)

    def test_trainer_can_view_own_bookings(self):
        url = reverse('trainer-booking-list')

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
            self.booking.id,
        )

    def test_trainer_cannot_view_another_trainers_booking(self):
        url = reverse('trainer-booking-detail', kwargs={
            'pk': self.other_booking.id,
        })

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_trainer_can_confirm_booking(self):
        url = reverse('trainer-booking-detail', kwargs={
            'pk': self.booking.id,
        })

        response = self.client.patch(
            url,
            {
                'status': Booking.Status.CONFIRMED,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.CONFIRMED,
        )

    def test_trainer_can_complete_confirmed_booking(self):
        self.booking.status = Booking.Status.CONFIRMED
        self.booking.save()

        url = reverse('trainer-booking-detail', kwargs={
            'pk': self.booking.id,
        })

        response = self.client.patch(
            url,
            {
                'status': Booking.Status.COMPLETED,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.COMPLETED,
        )

    def test_invalid_booking_status_transition_rejected(self):
        self.booking.status = Booking.Status.COMPLETED
        self.booking.save()

        url = reverse('trainer-booking-detail', kwargs={
            'pk': self.booking.id,
        })

        response = self.client.patch(
            url,
            {
                'status': Booking.Status.CONFIRMED,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.COMPLETED,
        )