from django.contrib import admin

from .models import MembershipPlan, Membership


@admin.register(MembershipPlan)
class MembershipPlanAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'name',
        'price',
        'duration_months',
        'is_active',
        'created_at',
    )

    list_filter = (
        'duration_months',
        'is_active',
    )

    search_fields = (
        'name',
        'description',
    )


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'plan',
        'start_date',
        'end_date',
        'status',
        'auto_renew',
        'created_at',
    )

    list_filter = (
        'status',
        'auto_renew',
        'start_date',
        'end_date',
    )

    search_fields = (
        'user__email',
        'plan__name',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )