from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import GymProfile, GymTrainer
from trainers.models import TrainerProfile


User = get_user_model()


class GymTests(APITestCase):

    def setUp(self):
        self.gym_user = User.objects.create_user(
            email='gym@example.com',
            password='TestPass123',
            first_name='Test',
            last_name='Gym',
            role=User.Role.GYM,
        )

        self.other_gym_user = User.objects.create_user(
            email='othergym@example.com',
            password='TestPass123',
            role=User.Role.GYM,
        )

        self.client_user = User.objects.create_user(
            email='client@example.com',
            password='TestPass123',
            role=User.Role.CLIENT,
        )

        self.trainer_user = User.objects.create_user(
            email='trainer@example.com',
            password='TestPass123',
            first_name='John',
            last_name='Trainer',
            role=User.Role.TRAINER,
        )

        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='TestPass123',
            role=User.Role.ADMIN,
        )

        self.trainer_profile = TrainerProfile.objects.create(
            user=self.trainer_user,
            location='Kannur, Kerala',
            years_of_experience=5,
            consultation_fee=500,
        )

        self.gym = GymProfile.objects.create(
            owner=self.gym_user,
            name='Test Fitness Gym',
            description='A test fitness gym.',
            gym_type='FITNESS',
            phone='9876543210',
            email='gym@example.com',
            address='Kannur',
            city='Kannur',
            state='Kerala',
            country='India',
            postal_code='670001',
            is_active=True,
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_gym_owner_can_view_own_gym(self):
        self.authenticate(self.gym_user)

        response = self.client.get(
            f'/api/v1/gyms/{self.gym.id}/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_admin_can_read_gyms_but_cannot_create_them(self):
        self.authenticate(self.admin_user)

        response = self.client.get('/api/v1/gyms/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        response = self.client.post(
            '/api/v1/gyms/',
            {'name': 'Admin Created Gym', 'gym_type': 'FITNESS'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_read_gym_details_but_cannot_update_them(self):
        self.authenticate(self.admin_user)

        response = self.client.get(f'/api/v1/gyms/{self.gym.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.patch(
            f'/api/v1/gyms/{self.gym.id}/',
            {'name': 'Unauthorized Admin Update'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_gym_owner_can_update_own_gym(self):
        self.authenticate(self.gym_user)

        response = self.client.patch(
            f'/api/v1/gyms/{self.gym.id}/',
            {
                'name': 'Updated Fitness Gym',
                'description': 'Updated gym description.',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.gym.refresh_from_db()

        self.assertEqual(
            self.gym.name,
            'Updated Fitness Gym'
        )

    def test_other_gym_owner_cannot_update_gym(self):
        self.authenticate(self.other_gym_user)

        response = self.client.patch(
            f'/api/v1/gyms/{self.gym.id}/',
            {
                'name': 'Unauthorized Update',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_client_can_browse_gyms(self):
        self.authenticate(self.client_user)

        list_response = self.client.get('/api/v1/gyms/')
        detail_response = self.client.get(
            f'/api/v1/gyms/{self.gym.id}/'
        )

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data[0]['id'], self.gym.id)

    def test_client_cannot_create_gym(self):
        self.authenticate(self.client_user)

        response = self.client.post(
            '/api/v1/gyms/',
            {
                'name': 'Client Gym',
                'description': 'Should not be created.',
                'gym_type': 'FITNESS',
                'city': 'Kannur',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_gym_owner_can_assign_trainer(self):
        self.authenticate(self.gym_user)

        response = self.client.post(
            f'/api/v1/gyms/{self.gym.id}/trainers/',
            {
                'trainer': self.trainer_profile.id,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertTrue(
            GymTrainer.objects.filter(
                gym=self.gym,
                trainer=self.trainer_profile,
            ).exists()
        )

    def test_other_gym_owner_cannot_assign_trainer_to_own_gym(self):
        self.authenticate(self.other_gym_user)

        response = self.client.post(
            f'/api/v1/gyms/{self.gym.id}/trainers/',
            {
                'trainer': self.trainer_profile.id,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_gym_owner_can_view_assigned_trainers(self):
        GymTrainer.objects.create(
            gym=self.gym,
            trainer=self.trainer_profile,
        )

        self.authenticate(self.gym_user)

        response = self.client.get(
            f'/api/v1/gyms/{self.gym.id}/trainers/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            len(response.data),
            1
        )

    def test_client_can_view_but_cannot_manage_gym_trainers(self):
        GymTrainer.objects.create(
            gym=self.gym,
            trainer=self.trainer_profile,
        )
        self.authenticate(self.client_user)

        list_response = self.client.get(
            f'/api/v1/gyms/{self.gym.id}/trainers/'
        )
        create_response = self.client.post(
            f'/api/v1/gyms/{self.gym.id}/trainers/',
            {'trainer': self.trainer_profile.id},
            format='json',
        )

        self.assertEqual(
            list_response.status_code,
            status.HTTP_200_OK
        )
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(
            create_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )