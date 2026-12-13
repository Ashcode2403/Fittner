from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    TrainerProfile,
    TrainerService,
    TrainerSpecialization,
)


User = get_user_model()


class TrainerProfileTests(APITestCase):

    def setUp(self):
        self.trainer_user = User.objects.create_user(
            email='trainer@example.com',
            password='TestPass123',
            first_name='John',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )

        self.client_user = User.objects.create_user(
            email='client@example.com',
            password='TestPass123',
            role=User.Role.CLIENT,
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_trainer_can_get_profile(self):
        self.authenticate(self.trainer_user)

        response = self.client.get(
            '/api/v1/trainers/profile/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['email'],
            self.trainer_user.email
        )
    def test_trainer_can_update_profile(self):
        self.authenticate(self.trainer_user)

        response = self.client.patch(
            '/api/v1/trainers/profile/',
            {
                'bio': 'Certified fitness trainer.',
                'gender': 'MALE',
                'location': 'Kannur, Kerala',
                'years_of_experience': 5,
                'consultation_fee': '500.00',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        profile = TrainerProfile.objects.get(
            user=self.trainer_user
        )

        self.assertEqual(
            profile.location,
            'Kannur, Kerala'
        )

        self.assertEqual(
            profile.years_of_experience,
            5
        )

    def test_trainer_can_update_full_name_and_username(self):
        self.authenticate(self.trainer_user)

        response = self.client.patch(
            '/api/v1/trainers/profile/',
            {
                'first_name': 'Taylor',
                'last_name': 'Coach Smith',
                'username': 'taylorcoach',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.trainer_user.refresh_from_db()
        self.assertEqual(self.trainer_user.first_name, 'Taylor')
        self.assertEqual(self.trainer_user.last_name, 'Coach Smith')
        self.assertEqual(self.trainer_user.username, 'taylorcoach')

        detail_response = self.client.get(
            f'/api/v1/trainers/discover/{TrainerProfile.objects.get(user=self.trainer_user).id}/'
        )
        self.assertEqual(detail_response.data['name'], 'Taylor Coach Smith')
        self.assertEqual(detail_response.data['username'], 'taylorcoach')

    def test_trainer_cannot_take_another_users_username(self):
        User.objects.create_user(
            email='existing@example.com',
            password='TestPass123',
            username='takenname',
            role=User.Role.CLIENT,
        )
        self.authenticate(self.trainer_user)

        response = self.client.patch(
            '/api/v1/trainers/profile/',
            {'username': 'takenname'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_client_cannot_access_trainer_management_profile(self):
        self.authenticate(self.client_user)

        response = self.client.get(
            '/api/v1/trainers/profile/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_trainer_patch_profile_with_null_and_empty_fields(self):
        self.authenticate(self.trainer_user)

        payload = {
            'first_name': 'Alex',
            'last_name': 'Turner',
            'username': None,
            'bio': '',
            'location': '',
            'gender': None,
            'years_of_experience': 0,
            'consultation_fee': '0.00',
            'date_of_birth': None,
        }

        response = self.client.patch(
            '/api/v1/trainers/profile/',
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        profile = TrainerProfile.objects.get(user=self.trainer_user)
        self.assertEqual(profile.gender, '')
        self.assertEqual(self.trainer_user.first_name, 'Alex')
        self.assertEqual(self.trainer_user.last_name, 'Turner')


class TrainerDiscoveryTests(APITestCase):

    def setUp(self):
        self.trainer_user = User.objects.create_user(
            email='trainer@example.com',
            password='TestPass123',
            first_name='John',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )

        self.client_user = User.objects.create_user(
            email='client@example.com',
            password='TestPass123',
            role=User.Role.CLIENT,
        )

        self.trainer_profile = TrainerProfile.objects.create(
            user=self.trainer_user,
            bio='Experienced fitness trainer.',
            location='Kannur, Kerala',
            years_of_experience=5,
            consultation_fee=500,
            is_verified=True,
        )

        self.service = TrainerService.objects.create(
            trainer=self.trainer_profile,
            name='Personal Training',
            description='One-to-one fitness training.',
            price=500,
            duration_minutes=60,
            is_active=True,
        )

        self.specialization = TrainerSpecialization.objects.create(
            trainer=self.trainer_profile,
            name='Weight Loss',
            description='Weight loss and fitness coaching.',
        )

    def authenticate(self):
        self.client.force_authenticate(
            user=self.client_user
        )

    def test_client_can_discover_trainers(self):
        self.authenticate()

        response = self.client.get(
            '/api/v1/trainers/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            len(response.data),
            1
        )

    def test_client_can_filter_trainers_by_location(self):
        self.authenticate()

        response = self.client.get(
            '/api/v1/trainers/?location=Kannur'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            len(response.data),
            1
        )

    def test_client_can_filter_trainers_by_specialization(self):
        self.authenticate()

        response = self.client.get(
            '/api/v1/trainers/?specialization=Weight Loss'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            len(response.data),
            1
        )

    def test_client_can_search_trainers(self):
        self.authenticate()

        # Search by name match
        response = self.client.get('/api/v1/trainers/?search=John')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        # Search by non-matching query
        response_empty = self.client.get('/api/v1/trainers/?search=NonExistentTrainerXYZ')
        self.assertEqual(response_empty.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response_empty.data), 0)

    def test_client_can_filter_by_fee_and_experience_ranges(self):
        self.authenticate()

        # Matches fee 500, exp 5
        response = self.client.get('/api/v1/trainers/?min_experience=3&max_experience=10&min_fee=100&max_fee=1000')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        # Fee out of range
        response_empty = self.client.get('/api/v1/trainers/?max_fee=200')
        self.assertEqual(response_empty.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response_empty.data), 0)

    def test_client_can_view_trainer_details(self):
        self.authenticate()

        response = self.client.get(
            f'/api/v1/trainers/discover/{self.trainer_profile.id}/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['email'],
            self.trainer_user.email
        )
        self.assertEqual(
            response.data['user_id'],
            self.trainer_user.id
        )

        self.assertEqual(
            len(response.data['services']),
            1
        )
        self.assertTrue(response.data['services'][0]['is_active'])

        TrainerService.objects.create(
            trainer=self.trainer_profile,
            name='Inactive Service',
            price=100,
            is_active=False,
        )

        response = self.client.get(
            f'/api/v1/trainers/discover/{self.trainer_profile.id}/'
        )
        self.assertEqual(
            [service['name'] for service in response.data['services']],
            ['Personal Training'],
        )

        self.assertEqual(
            len(response.data['specializations']),
            1
        )

    def test_unauthenticated_user_cannot_discover_trainers(self):
        response = self.client.get(
            '/api/v1/trainers/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )