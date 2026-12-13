from datetime import date

from dateutil.relativedelta import relativedelta
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from payments.models import Payment
from .models import Membership, MembershipPlan


class MembershipTests(APITestCase):

    def setUp(self):
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        self.plan = MembershipPlan.objects.create(
            name='Monthly Plan',
            description='One month fitness membership',
            price=999,
            duration_months=1,
            is_active=True,
        )

        self.three_month_plan = MembershipPlan.objects.create(
            name='3 Month Plan',
            description='Three month fitness membership',
            price=2499,
            duration_months=3,
            is_active=True,
        )

        self.client.force_authenticate(
            user=self.client_user
        )

    def test_active_plans_are_visible(self):
        url = reverse('membership-plan-list')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            2,
        )

    def test_client_can_view_own_memberships(self):
        membership = Membership.objects.create(
            user=self.client_user,
            plan=self.plan,
            start_date=date.today(),
            end_date=date.today() + relativedelta(months=1),
            status=Membership.Status.ACTIVE,
        )

        url = reverse('membership-list')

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
            membership.id,
        )

    def test_membership_cannot_be_created_directly(self):
        url = reverse('membership-list')

        data = {
            'plan': self.plan.id,
            'start_date': str(date.today()),
            'end_date': str(
                date.today() + relativedelta(months=1)
            ),
            'status': Membership.Status.ACTIVE,
        }

        response = self.client.post(
            url,
            data,
            format='json',
        )

        self.assertIn(
            response.status_code,
            [
                status.HTTP_405_METHOD_NOT_ALLOWED,
                status.HTTP_400_BAD_REQUEST,
            ],
        )

        self.assertEqual(
            Membership.objects.count(),
            0,
        )

    def test_membership_payment_creates_active_membership(self):
        payment = Payment.objects.create(
            membership_plan=self.plan,
            client=self.client_user,
            amount=self.plan.price,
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

        self.assertEqual(
            payment.status,
            Payment.Status.SUCCESS,
        )

        membership = Membership.objects.get(
            payment=payment
        )

        self.assertEqual(
            membership.user,
            self.client_user,
        )

        self.assertEqual(
            membership.plan,
            self.plan,
        )

        self.assertEqual(
            membership.status,
            Membership.Status.ACTIVE,
        )

        self.assertEqual(
            membership.start_date,
            date.today(),
        )

        self.assertEqual(
            membership.end_date,
            date.today() + relativedelta(months=1),
        )

    def test_trainer_can_buy_membership_through_payment_flow(self):
        trainer = User.objects.create_user(
            email='trainer@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )
        self.client.force_authenticate(user=trainer)

        payment_response = self.client.post(
            reverse('payment-list-create'),
            {'membership_plan': self.plan.id},
            format='json',
        )

        self.assertEqual(
            payment_response.status_code,
            status.HTTP_201_CREATED,
        )
        payment_id = payment_response.data['id']

        completion_response = self.client.post(
            reverse('payment-success', kwargs={'pk': payment_id}),
        )

        self.assertEqual(
            completion_response.status_code,
            status.HTTP_200_OK,
        )
        self.assertTrue(
            Membership.objects.filter(
                user=trainer,
                payment_id=payment_id,
                status=Membership.Status.ACTIVE,
            ).exists()
        )

    def test_active_membership_prevents_another_membership_payment(self):
        Membership.objects.create(
            user=self.client_user,
            plan=self.plan,
            start_date=date.today(),
            end_date=date.today() + relativedelta(months=1),
            status=Membership.Status.ACTIVE,
        )

        url = reverse('payment-list-create')

        response = self.client.post(
            url,
            {
                'membership_plan': self.three_month_plan.id,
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