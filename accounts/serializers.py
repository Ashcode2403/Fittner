from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    profile_photo = serializers.SerializerMethodField()

    class Meta:
        model = User

        fields = [
            'id',
            'email',
            'phone',
            'first_name',
            'last_name',
            'role',
            'profile_photo',
            'is_email_verified',
            'date_joined',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'profile_photo',
            'is_email_verified',
            'date_joined',
            'created_at',
        ]

    def get_profile_photo(self, obj):
        try:
            request = self.context.get('request')
            photo = None
            if obj.role == User.Role.TRAINER and hasattr(obj, 'trainer_profile') and obj.trainer_profile.profile_photo:
                photo = obj.trainer_profile.profile_photo
            elif obj.role == User.Role.CLIENT and hasattr(obj, 'client_profile') and obj.client_profile.profile_photo:
                photo = obj.client_profile.profile_photo
            elif obj.role == User.Role.GYM and hasattr(obj, 'gym_profile') and obj.gym_profile.profile_image:
                photo = obj.gym_profile.profile_image

            if photo:
                if request:
                    return request.build_absolute_uri(photo.url)
                return photo.url
        except Exception:
            return None
        return None


class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
    )

    password_confirm = serializers.CharField(
        write_only=True
    )

    class Meta:
        model = User

        fields = [
            'email',
            'phone',
            'first_name',
            'last_name',
            'role',
            'password',
            'password_confirm',
        ]

    def validate_email(self, value):
        return value.lower().strip()

    def validate(self, attrs):

        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })

        return attrs

    def create(self, validated_data):

        validated_data.pop('password_confirm')

        password = validated_data.pop('password')

        user = User(**validated_data)

        user.set_password(password)

        user.save()

        return user


class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()

    password = serializers.CharField(
        write_only=True
    )

    def validate(self, attrs):

        email = attrs['email'].lower().strip()

        password = attrs['password']

        user = authenticate(
            username=email,
            password=password,
        )

        if not user:
            raise serializers.ValidationError(
                'Invalid email or password.'
            )

        if not user.is_active:
            raise serializers.ValidationError(
                'This account is inactive.'
            )

        attrs['user'] = user

        return attrs