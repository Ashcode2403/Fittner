from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, OTPVerification


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    model = User

    list_display = (
        'email',
        'first_name',
        'last_name',
        'role',
        'is_email_verified',
        'is_active',
        'is_staff',
    )

    list_filter = (
        'role',
        'is_email_verified',
        'is_active',
        'is_staff',
    )

    search_fields = (
        'email',
        'first_name',
        'last_name',
        'phone',
    )

    ordering = (
        '-created_at',
    )

    fieldsets = (
        (
            None,
            {
                'fields': (
                    'email',
                    'password',
                )
            },
        ),

        (
            'Personal information',
            {
                'fields': (
                    'first_name',
                    'last_name',
                    'phone',
                )
            },
        ),

        (
            'Fittner',
            {
                'fields': (
                    'role',
                    'is_email_verified',
                )
            },
        ),

        (
            'Permissions',
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'groups',
                    'user_permissions',
                )
            },
        ),

        (
            'Important dates',
            {
                'fields': (
                    'last_login',
                    'date_joined',
                    'created_at',
                    'updated_at',
                )
            },
        ),
    )

    readonly_fields = (
        'created_at',
        'updated_at',
        'last_login',
        'date_joined',
    )


@admin.register(OTPVerification)
class OTPVerificationAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'purpose',
        'expires_at',
        'attempts',
        'is_used',
        'created_at',
    )

    list_filter = (
        'purpose',
        'is_used',
    )

    search_fields = (
        'user__email',
    )

    ordering = (
        '-created_at',
    )