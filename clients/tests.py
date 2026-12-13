from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import ClientProfile


User = get_user_model()


class ClientProfileTests(APITestCase):

    def setUp(self):
        self.client_user = User.objects.create_user(
            email='client@example.com',
            password='TestPass123',
            role=User.Role.CLIENT,
        )

        self.trainer_user = User.objects.create_user(
            email='trainer@example.com',
            password='TestPass123',
            role=User.Role.TRAINER,
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_client_can_get_profile(self):
        self.authenticate(self.client_user)

        response = self.client.get('/api/v1/clients/profile/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], self.client_user.email)

    def test_client_can_update_profile(self):
        self.authenticate(self.client_user)

        response = self.client.patch(
            '/api/v1/clients/profile/',
            {
                'bio': 'I want to improve my fitness.',
                'gender': 'MALE',
                'location': 'Kannur, Kerala',
                'fitness_goal': 'Muscle building',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        profile = ClientProfile.objects.get(user=self.client_user)

        self.assertEqual(
            profile.bio,
            'I want to improve my fitness.'
        )
        self.assertEqual(
            profile.location,
            'Kannur, Kerala'
        )
        self.assertEqual(
            profile.fitness_goal,
            'Muscle building'
        )

    def test_client_can_update_full_name_and_username(self):
        self.authenticate(self.client_user)

        response = self.client.patch(
            '/api/v1/clients/profile/',
            {
                'first_name': 'Jamie',
                'last_name': 'Fitness Client',
                'username': 'jamiefit',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client_user.refresh_from_db()
        self.assertEqual(self.client_user.first_name, 'Jamie')
        self.assertEqual(self.client_user.last_name, 'Fitness Client')
        self.assertEqual(self.client_user.username, 'jamiefit')

    def test_client_cannot_use_another_accounts_username(self):
        User.objects.create_user(
            email='existing@example.com',
            password='TestPass123',
            username='takenclient',
            role=User.Role.CLIENT,
        )
        self.authenticate(self.client_user)

        response = self.client.patch(
            '/api/v1/clients/profile/',
            {'username': 'takenclient'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_client_profile_is_created_automatically(self):
        self.authenticate(self.client_user)

        response = self.client.get('/api/v1/clients/profile/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertTrue(
            ClientProfile.objects.filter(
                user=self.client_user
            ).exists()
        )

    def test_trainer_cannot_access_client_profile(self):
        self.authenticate(self.trainer_user)

        response = self.client.get('/api/v1/clients/profile/')

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_unauthenticated_user_cannot_access_profile(self):
        response = self.client.get('/api/v1/clients/profile/')

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )