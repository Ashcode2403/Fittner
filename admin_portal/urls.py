"""
admin_portal/urls.py

URL patterns for the Super Admin Management System API.
All endpoints require IsPlatformAdmin (role=ADMIN or is_superuser).
"""

from django.urls import path

from .views import (
    # Dashboard
    AdminDashboardStatsView,
    AdminDashboardChartView,
    # Users
    AdminUserListView,
    AdminUserDetailView,
    AdminUserSuspendView,
    AdminUserUnsuspendView,
    AdminUserDeactivateView,
    AdminUserActivateView,
    # Verification
    AdminVerificationListView,
    AdminVerificationActionView,
    # Bookings
    AdminBookingListView,
    AdminBookingCancelView,
    # Membership Plans
    AdminMembershipPlanListView,
    AdminMembershipPlanCreateView,
    AdminMembershipPlanEditView,
    # Memberships
    AdminMembershipListView,
    AdminMembershipCancelView,
    # Payments
    AdminPaymentListView,
    # Support Tickets
    AdminTicketListView,
    AdminTicketCreateView,
    AdminTicketReplyView,
    AdminTicketCloseView,
    # Settings
    AdminPlatformSettingsView,
    AdminPlatformSettingUpdateView,
    AdminPlatformSettingCreateView,
    # Audit Log
    AdminAuditLogView,
)

urlpatterns = [
    # ── Dashboard ─────────────────────────────────────────────────────────────
    path('dashboard/stats/',  AdminDashboardStatsView.as_view(),  name='admin-dashboard-stats'),
    path('dashboard/charts/', AdminDashboardChartView.as_view(),  name='admin-dashboard-charts'),

    # ── Users ─────────────────────────────────────────────────────────────────
    path('users/',                              AdminUserListView.as_view(),        name='admin-user-list'),
    path('users/<int:user_id>/',               AdminUserDetailView.as_view(),      name='admin-user-detail'),
    path('users/<int:user_id>/suspend/',        AdminUserSuspendView.as_view(),     name='admin-user-suspend'),
    path('users/<int:user_id>/unsuspend/',      AdminUserUnsuspendView.as_view(),   name='admin-user-unsuspend'),
    path('users/<int:user_id>/deactivate/',     AdminUserDeactivateView.as_view(),  name='admin-user-deactivate'),
    path('users/<int:user_id>/activate/',       AdminUserActivateView.as_view(),    name='admin-user-activate'),

    # ── Verification ──────────────────────────────────────────────────────────
    path('verifications/',                          AdminVerificationListView.as_view(),   name='admin-verification-list'),
    path('verifications/<int:vr_id>/action/',       AdminVerificationActionView.as_view(), name='admin-verification-action'),

    # ── Bookings ──────────────────────────────────────────────────────────────
    path('bookings/',                              AdminBookingListView.as_view(),   name='admin-booking-list'),
    path('bookings/<int:booking_id>/cancel/',      AdminBookingCancelView.as_view(), name='admin-booking-cancel'),

    # ── Membership Plans ──────────────────────────────────────────────────────
    path('membership-plans/',                         AdminMembershipPlanListView.as_view(),   name='admin-membership-plan-list'),
    path('membership-plans/create/',                  AdminMembershipPlanCreateView.as_view(), name='admin-membership-plan-create'),
    path('membership-plans/<int:plan_id>/edit/',      AdminMembershipPlanEditView.as_view(),   name='admin-membership-plan-edit'),

    # ── Memberships ───────────────────────────────────────────────────────────
    path('memberships/',                                AdminMembershipListView.as_view(),   name='admin-membership-list'),
    path('memberships/<int:membership_id>/cancel/',     AdminMembershipCancelView.as_view(), name='admin-membership-cancel'),

    # ── Payments ──────────────────────────────────────────────────────────────
    path('payments/', AdminPaymentListView.as_view(), name='admin-payment-list'),

    # ── Support Tickets ───────────────────────────────────────────────────────
    path('tickets/',                          AdminTicketListView.as_view(),   name='admin-ticket-list'),
    path('tickets/create/',                   AdminTicketCreateView.as_view(), name='admin-ticket-create'),
    path('tickets/<int:ticket_id>/reply/',    AdminTicketReplyView.as_view(),  name='admin-ticket-reply'),
    path('tickets/<int:ticket_id>/close/',    AdminTicketCloseView.as_view(),  name='admin-ticket-close'),

    # ── Platform Settings ─────────────────────────────────────────────────────
    path('settings/',                          AdminPlatformSettingsView.as_view(),      name='admin-settings-list'),
    path('settings/create/',                   AdminPlatformSettingCreateView.as_view(), name='admin-settings-create'),
    path('settings/<int:setting_id>/',         AdminPlatformSettingUpdateView.as_view(), name='admin-settings-update'),

    # ── Audit Log ─────────────────────────────────────────────────────────────
    path('audit-log/',  AdminAuditLogView.as_view(), name='admin-audit-log'),
    path('audit-logs/', AdminAuditLogView.as_view(), name='admin-audit-logs'),
]
