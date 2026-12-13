from django.contrib import admin

from .models import TrainerProfile


@admin.register(TrainerProfile)
class TrainerProfileAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'location',
        'years_of_experience',
        'consultation_fee',
        'is_verified',
        'created_at',
    )

    search_fields = (
        'user__email',
        'user__first_name',
        'user__last_name',
        'location',
    )

    list_filter = (
        'gender',
        'is_verified',
    )

    ordering = (
        '-created_at',
    )