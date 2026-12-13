from django.contrib import admin

from .models import GymProfile, GymTrainer


@admin.register(GymProfile)
class GymProfileAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'name',
        'owner',
        'gym_type',
        'city',
        'state',
        'is_verified',
        'is_active',
        'created_at',
    )

    list_filter = (
        'gym_type',
        'is_verified',
        'is_active',
        'state',
        'city',
    )

    search_fields = (
        'name',
        'owner__email',
        'city',
        'state',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )


@admin.register(GymTrainer)
class GymTrainerAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'gym',
        'trainer',
        'joined_at',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'created_at',
    )

    search_fields = (
        'gym__name',
        'trainer__user__email',
    )

    readonly_fields = (
        'created_at',
    )