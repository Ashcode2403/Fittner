from django.contrib import admin

from .models import ClientProfile


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'gender',
        'location',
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
    )

    ordering = (
        '-created_at',
    )