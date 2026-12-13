from datetime import date, timedelta

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from memberships.models import Membership, MembershipPlan
from .models import Conversation, Message


class MessagingTests(APITestCase):

    def setUp(self):
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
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
        plan = MembershipPlan.objects.create(
            name='Trainer Monthly',
            price=999,
            duration_months=1,
            is_active=True,
        )
        Membership.objects.create(
            user=self.trainer_user,
            plan=plan,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            status=Membership.Status.ACTIVE,
        )

        self.other_user = User.objects.create_user(
            email='other@test.com',
            password='StrongPassword123!',
            first_name='Other',
            last_name='User',
            role=User.Role.CLIENT,
        )

        self.client.force_authenticate(
            user=self.client_user
        )

    def test_client_can_create_conversation_with_trainer(self):
        url = reverse('conversation-list-create')

        response = self.client.post(
            url,
            {
                'participant': self.trainer_user.id,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        conversation = Conversation.objects.get()

        self.assertTrue(
            conversation.participants.filter(
                id=self.client_user.id
            ).exists()
        )

        self.assertTrue(
            conversation.participants.filter(
                id=self.trainer_user.id
            ).exists()
        )

    def test_duplicate_conversation_is_not_created(self):
        conversation = Conversation.objects.create()
        conversation.participants.add(
            self.client_user,
            self.trainer_user,
        )

        url = reverse('conversation-list-create')

        response = self.client.post(
            url,
            {
                'participant': self.trainer_user.id,
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            Conversation.objects.count(),
            1,
        )

        self.assertEqual(
            response.data['id'],
            conversation.id,
        )

    def test_client_cannot_start_conversation_with_unsubscribed_trainer(self):
        Membership.objects.filter(user=self.trainer_user).delete()

        response = self.client.post(
            reverse('conversation-list-create'),
            {'participant': self.trainer_user.id},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Conversation.objects.count(), 0)

    def test_participant_can_send_message(self):
        conversation = Conversation.objects.create()
        conversation.participants.add(
            self.client_user,
            self.trainer_user,
        )

        url = reverse(
            'message-list-create',
            kwargs={
                'conversation_id': conversation.id,
            },
        )

        response = self.client.post(
            url,
            {
                'message': 'Hello trainer!',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        message = Message.objects.get()

        self.assertEqual(
            message.sender,
            self.client_user,
        )

        self.assertEqual(
            message.message,
            'Hello trainer!',
        )

    def test_trainer_can_send_message_using_message_field(self):
        conversation = Conversation.objects.create()
        conversation.participants.add(
            self.client_user,
            self.trainer_user,
        )
        self.client.force_authenticate(user=self.trainer_user)

        url = reverse(
            'message-list-create',
            kwargs={'conversation_id': conversation.id},
        )
        response = self.client.post(
            url,
            {'message': 'I can see your message.'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['message'], 'I can see your message.')
        self.assertEqual(
            Message.objects.get().message,
            'I can see your message.',
        )

    def test_message_without_text_is_rejected_instead_of_saved_blank(self):
        conversation = Conversation.objects.create()
        conversation.participants.add(
            self.client_user,
            self.trainer_user,
        )

        response = self.client.post(
            reverse(
                'message-list-create',
                kwargs={'conversation_id': conversation.id},
            ),
            {'content': 'Wrong API field'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Message.objects.count(), 0)

    def test_non_participant_cannot_access_conversation(self):
        conversation = Conversation.objects.create()
        conversation.participants.add(
            self.client_user,
            self.trainer_user,
        )

        self.client.force_authenticate(
            user=self.other_user
        )

        url = reverse(
            'conversation-detail',
            kwargs={
                'pk': conversation.id,
            },
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_sender_can_edit_own_message(self):
        conversation = Conversation.objects.create()
        conversation.participants.add(
            self.client_user,
            self.trainer_user,
        )

        message = Message.objects.create(
            conversation=conversation,
            sender=self.client_user,
            message='Original message',
        )

        url = reverse(
            'message-detail',
            kwargs={
                'pk': message.id,
            },
        )

        response = self.client.patch(
            url,
            {
                'message': 'Updated message',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        message.refresh_from_db()

        self.assertEqual(
            message.message,
            'Updated message',
        )