from rest_framework import serializers

from .models import GymProfile, GymTrainer


class GymTrainerSerializer(serializers.ModelSerializer):

    trainer_name = serializers.CharField(
        source='trainer.user.get_full_name',
        read_only=True
    )

    trainer_email = serializers.EmailField(
        source='trainer.user.email',
        read_only=True
    )

    class Meta:
        model = GymTrainer

        fields = [
            'id',
            'gym',
            'trainer',
            'trainer_name',
            'trainer_email',
            'joined_at',
            'is_active',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'gym',
            'trainer_name',
            'trainer_email',
            'created_at',
        ]


class GymProfileSerializer(serializers.ModelSerializer):

    owner_name = serializers.CharField(
        source='owner.get_full_name',
        read_only=True
    )

    owner_email = serializers.EmailField(
        source='owner.email',
        read_only=True
    )

    trainers_count = serializers.IntegerField(
        source='gym_trainers.count',
        read_only=True
    )

    class Meta:
        model = GymProfile

        fields = [
            'id',
            'owner',
            'owner_name',
            'owner_email',
            'name',
            'description',
            'gym_type',
            'profile_image',
            'phone',
            'email',
            'address',
            'city',
            'state',
            'country',
            'postal_code',
            'latitude',
            'longitude',
            'facilities',
            'is_verified',
            'is_active',
            'trainers_count',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'owner',
            'owner_name',
            'owner_email',
            'is_verified',
            'trainers_count',
            'created_at',
            'updated_at',
        ]