from rest_framework import serializers
from django.utils import timezone

from memberships.models import Membership
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    message = serializers.CharField(
        allow_blank=False,
        required=True,
    )

    sender_name = serializers.CharField(
        source='sender.get_full_name',
        read_only=True
    )

    sender_email = serializers.EmailField(
        source='sender.email',
        read_only=True
    )

    class Meta:
        model = Message

        fields = [
            'id',
            'conversation',
            'sender',
            'sender_name',
            'sender_email',
            'message',
            'attachment',
            'is_read',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'conversation',
            'sender',
            'sender_name',
            'sender_email',
            'is_read',
            'created_at',
            'updated_at',
        ]


class ConversationSerializer(serializers.ModelSerializer):
    participants = serializers.PrimaryKeyRelatedField(
        many=True,
        read_only=True
    )

    participant = serializers.IntegerField(
        write_only=True,
        required=False
    )

    participant_details = serializers.SerializerMethodField()
    current_user_id = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            'id',
            'participants',
            'participant_details',
            'current_user_id',
            'participant',
            'last_message',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'participants',
            'last_message',
            'created_at',
            'updated_at',
        ]

    def validate_participant(self, value):
        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                'Authentication is required.'
            )

        if value == request.user.id:
            raise serializers.ValidationError(
                'You cannot start a conversation with yourself.'
            )

        from accounts.models import User

        try:
            participant = User.objects.get(
                id=value,
                is_active=True
            )
        except User.DoesNotExist:
            raise serializers.ValidationError(
                'User not found.'
            )

        if participant.role != User.Role.TRAINER:
            raise serializers.ValidationError(
                'You can only start a conversation with a trainer.'
            )

        today = timezone.localdate()
        has_active_membership = Membership.objects.filter(
            user=participant,
            status=Membership.Status.ACTIVE,
            start_date__lte=today,
            end_date__gte=today,
        ).exists()
        if not has_active_membership:
            raise serializers.ValidationError(
                'This trainer is not currently accepting messages.'
            )

        return value

    def create(self, validated_data):
        request = self.context['request']
        participant_id = validated_data.get('participant')

        if not participant_id:
            raise serializers.ValidationError({
                'participant': 'Trainer user ID is required.'
            })

        from accounts.models import User

        participant = User.objects.get(id=participant_id)

        existing_conversation = (
            Conversation.objects
            .filter(participants=request.user)
            .filter(participants=participant)
            .first()
        )

        if existing_conversation:
            return existing_conversation

        conversation = Conversation.objects.create()

        conversation.participants.add(
            request.user,
            participant
        )

        return conversation

    def get_last_message(self, obj):
        message = obj.messages.order_by('-created_at').first()

        if not message:
            return None

        return {
            'id': message.id,
            'sender': message.sender.id,
            'message': message.message,
            'created_at': message.created_at,
        }

    def get_participant_details(self, obj):
        return [
            {
                'id': user.id,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
            }
            for user in obj.participants.all()
        ]

    def get_current_user_id(self, obj):
        request = self.context.get('request')
        return request.user.id if request else None