from django.db.models import Q

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone

from accounts.models import User
from memberships.models import Membership
from .models import Conversation, Message
from .serializers import (
    ConversationSerializer,
    MessageSerializer,
)


class ConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Conversation.objects
            .filter(participants=self.request.user)
            .filter(
                participants__role=User.Role.TRAINER,
                participants__memberships__status=Membership.Status.ACTIVE,
                participants__memberships__start_date__lte=timezone.localdate(),
                participants__memberships__end_date__gte=timezone.localdate(),
            )
            .distinct()
            .prefetch_related('participants')
            .order_by('-updated_at')
        )

    def perform_create(self, serializer):
        conversation = serializer.save()
        conversation.participants.add(self.request.user)


class ConversationDetailView(generics.RetrieveAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Conversation.objects
            .filter(participants=self.request.user)
            .filter(
                participants__role=User.Role.TRAINER,
                participants__memberships__status=Membership.Status.ACTIVE,
                participants__memberships__start_date__lte=timezone.localdate(),
                participants__memberships__end_date__gte=timezone.localdate(),
            )
            .distinct()
            .prefetch_related('participants')
        )


class MessageListCreateView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        conversation_id = self.kwargs['conversation_id']

        return (
            Message.objects
            .filter(
                conversation_id=conversation_id
            )
            .filter(
                Q(conversation__participants=self.request.user)
            )
            .filter(
                conversation__participants__role=User.Role.TRAINER,
                conversation__participants__memberships__status=Membership.Status.ACTIVE,
                conversation__participants__memberships__start_date__lte=timezone.localdate(),
                conversation__participants__memberships__end_date__gte=timezone.localdate(),
            )
            .distinct()
            .select_related('sender')
            .order_by('created_at')
        )

    def perform_create(self, serializer):
        conversation_id = self.kwargs['conversation_id']

        conversation = Conversation.objects.filter(
            id=conversation_id,
            participants=self.request.user
        ).first()

        if not conversation:
            raise PermissionDenied(
                'You are not a participant in this conversation.'
            )

        has_active_trainer_membership = conversation.participants.filter(
            role=User.Role.TRAINER,
            memberships__status=Membership.Status.ACTIVE,
            memberships__start_date__lte=timezone.localdate(),
            memberships__end_date__gte=timezone.localdate(),
        ).exists()
        if not has_active_trainer_membership:
            raise PermissionDenied(
                'Messaging requires the trainer to have an active membership.'
            )

        serializer.save(
            conversation=conversation,
            sender=self.request.user
        )


class MessageDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(
            conversation__participants=self.request.user
        )

    def perform_update(self, serializer):
        message = self.get_object()

        if message.sender != self.request.user:
            raise PermissionDenied(
                'You can only edit your own messages.'
            )

        serializer.save()