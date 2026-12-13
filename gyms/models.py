from django.conf import settings
from django.db import models


class GymProfile(models.Model):

    class GymType(models.TextChoices):
        GYM = 'GYM', 'Gym'
        FITNESS_CENTER = 'FITNESS_CENTER', 'Fitness Center'
        CROSSFIT = 'CROSSFIT', 'CrossFit'
        WOMEN_ONLY = 'WOMEN_ONLY', 'Women Only'
        OTHER = 'OTHER', 'Other'

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='owned_gyms'
    )

    name = models.CharField(
        max_length=255
    )

    description = models.TextField(
        blank=True
    )

    gym_type = models.CharField(
        max_length=30,
        choices=GymType.choices,
        default=GymType.GYM
    )

    profile_image = models.ImageField(
        upload_to='gyms/profile/',
        blank=True,
        null=True
    )

    phone = models.CharField(
        max_length=30,
        blank=True
    )

    email = models.EmailField(
        blank=True
    )

    address = models.TextField()

    city = models.CharField(
        max_length=100
    )

    state = models.CharField(
        max_length=100
    )

    country = models.CharField(
        max_length=100,
        default='India'
    )

    postal_code = models.CharField(
        max_length=20,
        blank=True
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    facilities = models.JSONField(
        default=list,
        blank=True
    )

    is_verified = models.BooleanField(
        default=False
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.name


class GymTrainer(models.Model):

    gym = models.ForeignKey(
        GymProfile,
        on_delete=models.CASCADE,
        related_name='gym_trainers'
    )

    trainer = models.ForeignKey(
        'trainers.TrainerProfile',
        on_delete=models.CASCADE,
        related_name='gym_assignments'
    )

    joined_at = models.DateField(
        null=True,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['gym', 'trainer'],
                name='unique_gym_trainer'
            )
        ]

    def __str__(self):
        return f'{self.gym.name} - {self.trainer.user.email}'