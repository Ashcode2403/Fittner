from django.conf import settings
from django.db import models


class TrainerProfile(models.Model):

    class Gender(models.TextChoices):
        MALE = 'MALE', 'Male'
        FEMALE = 'FEMALE', 'Female'
        OTHER = 'OTHER', 'Other'
        PREFER_NOT_TO_SAY = (
            'PREFER_NOT_TO_SAY',
            'Prefer not to say',
        )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='trainer_profile',
    )

    profile_photo = models.ImageField(
        upload_to='trainers/profile/',
        blank=True,
        null=True,
    )

    bio = models.TextField(blank=True)

    date_of_birth = models.DateField(
        blank=True,
        null=True,
    )

    gender = models.CharField(
        max_length=30,
        choices=Gender.choices,
        blank=True,
    )

    location = models.CharField(
        max_length=255,
        blank=True,
    )

    years_of_experience = models.PositiveIntegerField(
        default=0,
    )

    consultation_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    is_verified = models.BooleanField(
        default=False,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    def __str__(self):
        return f'Trainer Profile - {self.user.email}'



class TrainerEducation(models.Model):

    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.CASCADE,
        related_name='educations',
    )

    institution = models.CharField(
        max_length=255,
    )

    qualification = models.CharField(
        max_length=255,
    )

    field_of_study = models.CharField(
        max_length=255,
        blank=True,
    )

    start_year = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    end_year = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    description = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f'{self.qualification} - {self.institution}'


class TrainerExperience(models.Model):

    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.CASCADE,
        related_name='experiences',
    )

    organization = models.CharField(
        max_length=255,
    )

    position = models.CharField(
        max_length=255,
    )

    start_date = models.DateField()

    end_date = models.DateField(
        null=True,
        blank=True,
    )

    is_current = models.BooleanField(
        default=False,
    )

    description = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f'{self.position} - {self.organization}'



class TrainerCertification(models.Model):

    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.CASCADE,
        related_name='certifications',
    )

    name = models.CharField(
        max_length=255,
    )

    issuing_organization = models.CharField(
        max_length=255,
        blank=True,
    )

    certificate_number = models.CharField(
        max_length=255,
        blank=True,
    )

    issue_date = models.DateField(
        null=True,
        blank=True,
    )

    expiry_date = models.DateField(
        null=True,
        blank=True,
    )

    certificate_file = models.FileField(
        upload_to='trainers/certifications/',
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f'{self.name} - {self.trainer.user.email}'

class TrainerLanguage(models.Model):

    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.CASCADE,
        related_name='languages',
    )

    language = models.CharField(
        max_length=100,
    )

    class Proficiency(models.TextChoices):
        BASIC = 'BASIC', 'Basic'
        CONVERSATIONAL = 'CONVERSATIONAL', 'Conversational'
        FLUENT = 'FLUENT', 'Fluent'
        NATIVE = 'NATIVE', 'Native'

    proficiency = models.CharField(
        max_length=30,
        choices=Proficiency.choices,
        default=Proficiency.CONVERSATIONAL,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f'{self.language} - {self.trainer.user.email}'


class TrainerSpecialization(models.Model):

    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.CASCADE,
        related_name='specializations',
    )

    name = models.CharField(
        max_length=255,
    )

    description = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f'{self.name} - {self.trainer.user.email}'

class TrainerService(models.Model):

    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.CASCADE,
        related_name='services',
    )

    name = models.CharField(
        max_length=255,
    )

    description = models.TextField(
        blank=True,
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )

    duration_minutes = models.PositiveIntegerField(
        default=60,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    def __str__(self):
        return f'{self.name} - {self.trainer.user.email}'



class TrainerAvailability(models.Model):

    class DayOfWeek(models.IntegerChoices):
        MONDAY = 0, 'Monday'
        TUESDAY = 1, 'Tuesday'
        WEDNESDAY = 2, 'Wednesday'
        THURSDAY = 3, 'Thursday'
        FRIDAY = 4, 'Friday'
        SATURDAY = 5, 'Saturday'
        SUNDAY = 6, 'Sunday'

    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.CASCADE,
        related_name='availabilities',
    )

    day_of_week = models.IntegerField(
        choices=DayOfWeek.choices,
    )

    start_time = models.TimeField()

    end_time = models.TimeField()

    is_available = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    def __str__(self):
        return (
            f'{self.trainer.user.email} - '
            f'{self.get_day_of_week_display()} '
            f'{self.start_time} - {self.end_time}'
        )

