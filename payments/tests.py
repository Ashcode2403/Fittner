from datetime import time

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from bookings.models import Booking
from invoices.models import Invoice
from trainers.models import TrainerProfile, TrainerService
from .models import Payment


class PaymentTests(APITestCase):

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

        self.trainer = TrainerProfile.objects.create(
            user=self.trainer_user,
            years_of_experience=5,
            consultation_fee=1000,
        )

        self.service = TrainerService.objects.create(
            trainer=self.trainer,
            name='Personal Training',
            price=1000,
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

        self.client.force_authenticate(
            user=self.client_user
        )

    def test_create_payment_for_booking(self):
        url = reverse('payment-list-create')

        data = {
            'booking': self.booking.id,
        }

        response = self.client.post(
            url,
            data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        payment = Payment.objects.get(
            booking=self.booking
        )

        self.assertEqual(
            payment.client,
            self.client_user,
        )

        self.assertEqual(
            payment.amount,
            self.booking.price,
        )

        self.assertEqual(
            payment.status,
            Payment.Status.PENDING,
        )

    def test_client_cannot_pay_for_another_clients_booking(self):
        self.booking.client = self.other_client
        self.booking.save()

        url = reverse('payment-list-create')

        response = self.client.post(
            url,
            {
                'booking': self.booking.id,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Payment.objects.count(),
            0,
        )

    def test_cancelled_booking_cannot_be_paid(self):
        self.booking.status = Booking.Status.CANCELLED
        self.booking.save()

        url = reverse('payment-list-create')

        response = self.client.post(
            url,
            {
                'booking': self.booking.id,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Payment.objects.count(),
            0,
        )

    def test_successful_payment_confirms_booking_and_creates_invoice(self):
        payment = Payment.objects.create(
            booking=self.booking,
            client=self.client_user,
            amount=self.booking.price,
            currency='INR',
            status=Payment.Status.PENDING,
            method=Payment.Method.RAZORPAY,
        )

        url = reverse(
            'payment-success',
            kwargs={'pk': payment.id},
        )

        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        payment.refresh_from_db()
        self.booking.refresh_from_db()

        self.assertEqual(
            payment.status,
            Payment.Status.SUCCESS,
        )

        self.assertIsNotNone(
            payment.paid_at
        )

        self.assertEqual(
            self.booking.status,
            Booking.Status.CONFIRMED,
        )

        self.assertTrue(
            Invoice.objects.filter(
                payment=payment,
                booking=self.booking,
            ).exists()
        )

    def test_payment_cannot_be_completed_twice(self):
        payment = Payment.objects.create(
            booking=self.booking,
            client=self.client_user,
            amount=self.booking.price,
            currency='INR',
            status=Payment.Status.PENDING,
            method=Payment.Method.RAZORPAY,
        )

        url = reverse(
            'payment-success',
            kwargs={'pk': payment.id},
        )

        first_response = self.client.post(url)

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        second_response = self.client.post(url)

        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )