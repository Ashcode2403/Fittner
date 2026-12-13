from rest_framework import serializers
from accounts.models import User
from .models import (
    TrainerProfile,
    TrainerEducation,
    TrainerExperience,
    TrainerCertification,
    TrainerLanguage,
    TrainerSpecialization,
    TrainerService,
    TrainerAvailability,
)

class TrainerProfileSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(
        source='user.first_name',
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    last_name = serializers.CharField(
        source='user.last_name',
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    username = serializers.CharField(
        source='user.username',
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=150,
    )
    email = serializers.EmailField(
        source='user.email',
        read_only=True,
    )
    gender = serializers.ChoiceField(
        choices=TrainerProfile.Gender.choices,
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    bio = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    location = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    years_of_experience = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=0,
    )
    consultation_fee = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        allow_null=True,
    )
    date_of_birth = serializers.DateField(
        required=False,
        allow_null=True,
    )

    class Meta:
        model = TrainerProfile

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
            'years_of_experience',
            'consultation_fee',
            'is_verified',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'email',
            'is_verified',
            'created_at',
            'updated_at',
        ]

    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
        else:
            data = dict(data)

        if data.get('gender') is None:
            data['gender'] = ''
        if data.get('bio') is None:
            data['bio'] = ''
        if data.get('location') is None:
            data['location'] = ''
        if data.get('first_name') is None:
            data['first_name'] = ''
        if data.get('last_name') is None:
            data['last_name'] = ''
        if data.get('date_of_birth') == '':
            data['date_of_birth'] = None
        if data.get('consultation_fee') in ('', None):
            data['consultation_fee'] = None
        if data.get('years_of_experience') in ('', None):
            data['years_of_experience'] = 0

        return super().to_internal_value(data)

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
        user_data = validated_data.pop('user', {})
        if user_data:
            user = instance.user
            for field, value in user_data.items():
                setattr(user, field, value)
            user.save(update_fields=[*user_data.keys(), 'updated_at'])

        return super().update(instance, validated_data)

class TrainerEducationSerializer(serializers.ModelSerializer):

    class Meta:
        model = TrainerEducation

        fields = [
            'id',
            'institution',
            'qualification',
            'field_of_study',
            'start_year',
            'end_year',
            'description',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
        ]

class TrainerExperienceSerializer(serializers.ModelSerializer):

    class Meta:
        model = TrainerExperience

        fields = [
            'id',
            'organization',
            'position',
            'start_date',
            'end_date',
            'is_current',
            'description',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
        ]


class TrainerCertificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = TrainerCertification

        fields = [
            'id',
            'name',
            'issuing_organization',
            'certificate_number',
            'issue_date',
            'expiry_date',
            'certificate_file',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
        ]

class TrainerLanguageSerializer(serializers.ModelSerializer):

    class Meta:
        model = TrainerLanguage

        fields = [
            'id',
            'language',
            'proficiency',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
        ]

class TrainerSpecializationSerializer(serializers.ModelSerializer):

    class Meta:
        model = TrainerSpecialization

        fields = [
            'id',
            'name',
            'description',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
        ]

class TrainerServiceSerializer(serializers.ModelSerializer):

    class Meta:
        model = TrainerService

        fields = [
            'id',
            'name',
            'description',
            'price',
            'duration_minutes',
            'is_active',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
        ]

class TrainerAvailabilitySerializer(
    serializers.ModelSerializer
):

    class Meta:
        model = TrainerAvailability

        fields = [
            'id',
            'day_of_week',
            'start_time',
            'end_time',
            'is_available',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
        ]

    def validate(self, attrs):
        start_time = attrs.get('start_time')
        end_time = attrs.get('end_time')

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError({
                'end_time': 'End time must be after start time.'
            })

        return attrs


class TrainerDiscoverySerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    email = serializers.EmailField(source='user.email', read_only=True)
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    services_count = serializers.IntegerField(
        source='services.count',
        read_only=True
    )
    specializations = serializers.SerializerMethodField()
    services = serializers.SerializerMethodField()
    available_days = serializers.SerializerMethodField()

    class Meta:
        model = TrainerProfile
        fields = [
            'id',
            'name',
            'email',
            'user_id',
            'username',
            'profile_photo',
            'bio',
            'gender',
            'location',
            'years_of_experience',
            'consultation_fee',
            'is_verified',
            'services_count',
            'specializations',
            'services',
            'available_days',
        ]

    def get_name(self, obj):
        full_name = obj.user.get_full_name()
        if full_name and full_name.strip():
            return full_name.strip()
        if obj.user.username and obj.user.username.strip():
            return obj.user.username.strip()
        return obj.user.email

    def get_specializations(self, obj):
        return list(
            dict.fromkeys(
                obj.specializations.values_list(
                    'name',
                    flat=True
                )
            )
        )

    def get_services(self, obj):
        active_services = [
            service for service in obj.services.all()
            if service.is_active
        ]
        return TrainerServiceSerializer(active_services, many=True).data

    def get_available_days(self, obj):
        days = []
        for avail in obj.availabilities.all():
            if avail.is_available:
                days.append(avail.get_day_of_week_display())
        return list(dict.fromkeys(days))

class TrainerDetailSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    email = serializers.EmailField(source='user.email', read_only=True)
    user = serializers.IntegerField(source='user.id', read_only=True)
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    services = serializers.SerializerMethodField()

    specializations = TrainerSpecializationSerializer(
        many=True,
        read_only=True
    )

    educations = TrainerEducationSerializer(
        many=True,
        read_only=True
    )

    experiences = TrainerExperienceSerializer(
        many=True,
        read_only=True
    )

    languages = TrainerLanguageSerializer(
        many=True,
        read_only=True
    )

    certifications = TrainerCertificationSerializer(
        many=True,
        read_only=True
    )

    availabilities = TrainerAvailabilitySerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = TrainerProfile

        fields = [
            'id',
            'user',
            'user_id',
            'username',
            'name',
            'email',
            'profile_photo',
            'bio',
            'date_of_birth',
            'gender',
            'location',
            'years_of_experience',
            'consultation_fee',
            'is_verified',
            'services',
            'specializations',
            'educations',
            'experiences',
            'languages',
            'certifications',
            'availabilities',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'name',
            'email',
            'is_verified',
            'created_at',
            'updated_at',
        ]

    def get_name(self, obj):
        return obj.user.get_full_name() or obj.user.email

    def get_services(self, obj):
        active_services = [
            service for service in obj.services.all()
            if service.is_active
        ]
        return TrainerServiceSerializer(active_services, many=True).data