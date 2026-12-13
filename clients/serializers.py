from rest_framework import serializers
from accounts.models import User

from .models import ClientProfile


class ClientProfileSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    username = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=150,
    )
    email = serializers.EmailField(
        source='user.email',
        read_only=True,
    )

    class Meta:
        model = ClientProfile
        fields = [
            'id',
            'first_name',
            'last_name',
            'username',
            'email',
            'profile_photo',
            'bio',
            'date_of_birth',
            'gender',
            'location',
            'fitness_goal',

            # keep your existing fields here
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'email',
            'created_at',
            'updated_at',
        ]

    def validate_username(self, value):
        username = value or None
        if username and User.objects.filter(username=username).exclude(
            pk=self.instance.user_id
        ).exists():
            raise serializers.ValidationError(
                'This username is already in use.'
            )
        return username

    def update(self, instance, validated_data):
        user_fields = {}
        for field in ('first_name', 'last_name', 'username'):
            if field in validated_data:
                user_fields[field] = validated_data.pop(field)

        if user_fields:
            for field, value in user_fields.items():
                setattr(instance.user, field, value)
            instance.user.save(update_fields=[*user_fields, 'updated_at'])

        return super().update(instance, validated_data)