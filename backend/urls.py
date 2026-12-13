"""
URL configuration for backend project.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from drf_spectacular.views import (  # type: ignore[import-not-found]
    SpectacularAPIView,
    SpectacularSwaggerView,
)

# ── Allauth Google OAuth views (Fittner integration) ─────────────────────────
from accounts.allauth_views import (
    FittnerGoogleLoginInitView,
    fittner_google_callback,
    FittnerTokenHandoffView,
)

# ── Account page views ────────────────────────────────────────────────────────
from accounts.views import (
    client_dashboard_page,
    client_login_page,
    client_register_page,
    trainer_dashboard_page,
    trainer_login_page,
    trainer_register_page,
    admin_login_page,
    admin_register_page,
    admin_dashboard_page,
    admin_gyms_page,
    admin_trainers_page,
    admin_reports_page,
    admin_memberships_page,
    admin_users_page,
    admin_verifications_page,
    admin_bookings_page,
    admin_payments_page,
    admin_tickets_page,
    admin_settings_page,
    admin_audit_log_page,
)

# ── Client page views ─────────────────────────────────────────────────────────
from clients.views import (
    client_profile_page,
    client_browse_trainers_page,
    client_trainer_details_page,
    client_browse_gyms_page,
    client_gym_details_page,
    client_bookings_page,
    client_booking_detail_page,
    client_book_trainer_page,
    client_checkout_page,
    client_payments_page,
    client_invoices_page,
    client_invoice_detail_page,
    client_chat_list_page,
    client_chat_window_page,
    client_notifications_page,
    client_membership_page,
    client_feed_page,
)

# ── Trainer page views ────────────────────────────────────────────────────────
from trainers.views import (
    trainer_edit_profile_page,
    trainer_profile_setup_page,
    trainer_public_profile_page,
    trainer_pricing_page,
    trainer_availability_page,
    trainer_bookings_page,
    trainer_booking_detail_page,
    trainer_earnings_page,
    trainer_payments_page,
    trainer_invoices_page,
    trainer_membership_page,
    trainer_chat_list_page,
    trainer_chat_window_page,
    trainer_feed_page,
    trainer_my_posts_page,
    trainer_verification_page,
    trainer_notifications_page,
)

# ── Gym page views ────────────────────────────────────────────────────────────
from gyms.views import (
    gym_login_page,
    gym_register_page,
    gym_dashboard_page,
    gym_profile_page,
    gym_trainers_page,
    gym_verification_page,
    gym_membership_page,
    gym_chat_list_page,
    gym_chat_window_page,
    gym_feed_page,
    gym_notifications_page,
)


urlpatterns = [

    path('', TemplateView.as_view(template_name='public/index.html'), name='home'),

    # ── Custom Admin Auth (must precede Django admin url) ─────────────────────
    path('admin-portal/login/',    admin_login_page,    name='admin-login-page'),
    path('admin-portal/register/', admin_register_page, name='admin-register-page'),

    # ── Django Native Admin ───────────────────────────────────────────────────
    path('admin/', admin.site.urls),

    # ── API schema ────────────────────────────────────────────────────────────
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),

    # ── REST API ──────────────────────────────────────────────────────────────
    path('api/v1/auth/',          include('accounts.urls')),
    path('api/v1/clients/',       include('clients.urls')),
    path('api/v1/trainers/',      include('trainers.urls')),
    path('api/v1/bookings/',      include('bookings.urls')),
    path('api/v1/payments/',      include('payments.urls')),
    path('api/v1/invoices/',      include('invoices.urls')),
    path('api/v1/notifications/', include('notifications.urls')),
    path('api/v1/messaging/',     include('messaging.urls')),
    path('api/v1/verification/',  include('verification.urls')),
    path('api/v1/memberships/',   include('memberships.urls')),
    path('api/v1/feed/',          include('feed.urls')),
    path('api/v1/gyms/',          include('gyms.urls')),
    path('api/v1/admin/',         include('admin_portal.urls')),

    # ── Django Allauth Google OAuth ───────────────────────────────────────────
    #
    # ORDERING MATTERS: Fittner's custom callback and helper views are listed
    # BEFORE the broad allauth include so Django resolves them first.
    #
    # 1. Token handoff — server-session → localStorage bridge (no tokens in URL)
    path(
        'accounts/google/token-handoff/',
        FittnerTokenHandoffView.as_view(),
        name='google-token-handoff',
    ),
    # 2. Role-aware Google login initiator (sets role in session, redirects to Google)
    #    Usage: /accounts/google/login/fittner/?role=CLIENT
    path(
        'accounts/google/login/fittner/',
        FittnerGoogleLoginInitView.as_view(),
        name='google-login-init',
    ),
    # 3. Google OAuth callback — allauth exchanges code, Fittner issues JWTs.
    #    This overrides allauth's default callback at the same path.
    path(
        'accounts/google/login/callback/',
        fittner_google_callback,
        name='google_callback',
    ),
    # 4. Remaining allauth URLs (social-account management, etc.)
    path('accounts/', include('allauth.urls')),

    # ─────────────────────────────────────────────────────────────────────────
    # CLIENT HTML PAGES
    # ─────────────────────────────────────────────────────────────────────────

    # Auth
    path('client/login/',    client_login_page,    name='client-login-page'),
    path('client/register/', client_register_page, name='client-register-page'),
    path('client/dashboard/', client_dashboard_page, name='client-dashboard-page'),

    # Profile
    path('clients/profile/', client_profile_page, name='client-profile-page'),

    # Trainers
    path('clients/trainers/',        client_browse_trainers_page,  name='client-browse-trainers-page'),
    path('clients/trainers/<int:id>/', client_trainer_details_page, name='client-trainer-details-page'),
    path('clients/book/<int:trainer_id>/', client_book_trainer_page, name='client-book-trainer-page'),

    # Gyms
    path('clients/gyms/',          client_browse_gyms_page,  name='client-browse-gyms-page'),
    path('clients/gyms/<int:id>/', client_gym_details_page,  name='client-gym-details-page'),

    # Bookings
    path('clients/bookings/',          client_bookings_page,       name='client-bookings-page'),
    path('clients/bookings/<int:id>/', client_booking_detail_page, name='client-booking-detail-page'),

    # Checkout
    path('clients/checkout/<int:booking_id>/', client_checkout_page, name='client-checkout-page'),

    # Payments & Invoices
    path('clients/payments/',           client_payments_page,      name='client-payments-page'),
    path('clients/invoices/',           client_invoices_page,      name='client-invoices-page'),
    path('clients/invoices/<int:id>/',  client_invoice_detail_page, name='client-invoice-detail-page'),

    # Messaging
    path('clients/messages/',          client_chat_list_page,   name='client-chat-list-page'),
    path('clients/messages/<int:id>/', client_chat_window_page, name='client-chat-window-page'),

    # Notifications
    path('clients/notifications/', client_notifications_page, name='client-notifications-page'),

    # Membership
    path('clients/membership/', client_membership_page, name='client-membership-page'),

    # Feed
    path('clients/feed/', client_feed_page, name='client-feed-page'),

    # ─────────────────────────────────────────────────────────────────────────
    # TRAINER HTML PAGES
    # ─────────────────────────────────────────────────────────────────────────

    # Auth
    path('trainer/login/',    trainer_login_page,    name='trainer-login-page'),
    path('trainer/register/', trainer_register_page, name='trainer-register-page'),
    path('trainer/dashboard/', trainer_dashboard_page, name='trainer-dashboard-page'),

    # Profile
    path('trainer/profile-setup/', trainer_profile_setup_page, name='trainer-profile-setup-page'),
    path('trainer/profile/',       trainer_edit_profile_page,  name='trainer-edit-profile-page'),
    path('trainer/public-profile/', trainer_public_profile_page, name='trainer-public-profile-page'),

    # Services & Availability
    path('trainer/services/',     trainer_pricing_page,      name='trainer-pricing-page'),
    path('trainer/availability/', trainer_availability_page, name='trainer-availability-page'),

    # Bookings
    path('trainer/bookings/',          trainer_bookings_page,       name='trainer-bookings-page'),
    path('trainer/bookings/<int:id>/', trainer_booking_detail_page, name='trainer-booking-detail-page'),

    # Financials
    path('trainer/earnings/',  trainer_earnings_page,  name='trainer-earnings-page'),
    path('trainer/payments/',  trainer_payments_page,  name='trainer-payments-page'),
    path('trainer/invoices/',  trainer_invoices_page,  name='trainer-invoices-page'),

    # Membership
    path('trainer/membership/', trainer_membership_page, name='trainer-membership-page'),

    # Messaging
    path('trainer/messages/',          trainer_chat_list_page,   name='trainer-chat-list-page'),
    path('trainer/messages/<int:id>/', trainer_chat_window_page, name='trainer-chat-window-page'),

    # Feed
    path('trainer/feed/',  trainer_feed_page,     name='trainer-feed-page'),
    path('trainer/posts/', trainer_my_posts_page, name='trainer-my-posts-page'),

    # Verification
    path('trainer/verification/', trainer_verification_page, name='trainer-verification-page'),

    # Notifications
    path('trainer/notifications/', trainer_notifications_page, name='trainer-notifications-page'),

    # ─────────────────────────────────────────────────────────────────────────
    # GYM HTML PAGES
    # ─────────────────────────────────────────────────────────────────────────

    # Auth
    path('gym/login/',    gym_login_page,    name='gym-login-page'),
    path('gym/register/', gym_register_page, name='gym-register-page'),
    path('gym/dashboard/', gym_dashboard_page, name='gym-dashboard-page'),

    # Profile
    path('gym/profile/', gym_profile_page, name='gym-profile-page'),

    # Trainers
    path('gym/trainers/', gym_trainers_page, name='gym-trainers-page'),

    # Verification
    path('gym/verification/', gym_verification_page, name='gym-verification-page'),

    # Membership
    path('gym/membership/', gym_membership_page, name='gym-membership-page'),

    # Messaging
    path('gym/messages/',          gym_chat_list_page,   name='gym-chat-list-page'),
    path('gym/messages/<int:id>/', gym_chat_window_page, name='gym-chat-window-page'),

    # Feed
    path('gym/feed/', gym_feed_page, name='gym-feed-page'),

    # Notifications
    path('gym/notifications/', gym_notifications_page, name='gym-notifications-page'),

    # ─────────────────────────────────────────────────────────────────────────
    # ADMIN PORTAL HTML PAGES
    # ─────────────────────────────────────────────────────────────────────────

    path('admin-portal/dashboard/',     admin_dashboard_page,     name='admin-dashboard-page'),
    path('admin-portal/gyms/',          admin_gyms_page,          name='admin-gyms-page'),
    path('admin-portal/trainers/',      admin_trainers_page,      name='admin-trainers-page'),
    path('admin-portal/reports/',       admin_reports_page,       name='admin-reports-page'),
    path('admin-portal/memberships/',   admin_memberships_page,   name='admin-memberships-page'),
    # ── New Super Admin Management System pages ───────────────────────────
    path('admin-portal/users/',         admin_users_page,         name='admin-users-page'),
    path('admin-portal/verifications/', admin_verifications_page, name='admin-verifications-page'),
    path('admin-portal/bookings/',      admin_bookings_page,      name='admin-bookings-page'),
    path('admin-portal/payments/',      admin_payments_page,      name='admin-payments-page'),
    path('admin-portal/tickets/',       admin_tickets_page,       name='admin-tickets-page'),
    path('admin-portal/settings/',      admin_settings_page,      name='admin-settings-page'),
    path('admin-portal/audit-log/',     admin_audit_log_page,     name='admin-audit-log-page'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)