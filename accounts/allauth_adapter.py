"""
accounts/allauth_adapter.py

Custom Django Allauth adapters for Fittner.

Responsibilities:
  - SocialAccountAdapter: validates role, creates role-specific profiles,
    blocks ADMIN registration, prevents silent account linking by email.
  - AccountAdapter: disables allauth's built-in email/password signup
    (Fittner uses its own registration flow) and sets the correct login URL.
"""
import logging

from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.core.exceptions import ImmediateHttpResponse
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from django.urls import reverse

logger = logging.getLogger(__name__)

from urllib.parse import parse_qs, urlparse

User = get_user_model()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ALLOWED_ROLES = {
    User.Role.CLIENT,
    User.Role.TRAINER,
    User.Role.GYM,
}


def _ensure_role_profile(user):
    """Create the role-specific profile for *user* if it does not yet exist."""
    if not user.pk:
        user.save()

    if user.role == User.Role.CLIENT:
        from clients.models import ClientProfile
        ClientProfile.objects.get_or_create(user=user)

    elif user.role == User.Role.TRAINER:
        from trainers.models import TrainerProfile
        TrainerProfile.objects.get_or_create(user=user)

    elif user.role == User.Role.GYM:
        from gyms.models import GymProfile
        if not GymProfile.objects.filter(owner=user).exists():
            display_name = ' '.join(
                part for part in (user.first_name, user.last_name) if part
            ) or user.email.split('@', 1)[0]
            GymProfile.objects.create(
                owner=user,
                name=display_name,
                email=user.email,
                address='',
                city='',
                state='',
            )


def _role_from_request(request, sociallogin=None):
    """
    Extract the intended role that was stored before the user was redirected to Google.

    Resilient fallback resolution:
      1. Server-side session (request.session['google_oauth_role'])
      2. In-memory sociallogin.state (next query param or role param)
      3. Backup cookie (request.COOKIES['fittner_oauth_role'])
      4. Query param (request.GET['role'])
    """
    role = ''

    # 1. Server session
    if hasattr(request, 'session'):
        role = request.session.get('google_oauth_role', '')

    # 2. sociallogin state (retained in memory on sociallogin even across session flushes)
    if not role and sociallogin and hasattr(sociallogin, 'state') and isinstance(sociallogin.state, dict):
        next_val = str(sociallogin.state.get('next', '') or '')
        if 'role=' in next_val:
            parsed = parse_qs(urlparse(next_val).query)
            role = parsed.get('role', [''])[0]
        if not role:
            role = sociallogin.state.get('role', '')

    # 3. Backup cookie (set during login initiation)
    if not role and hasattr(request, 'COOKIES'):
        role = request.COOKIES.get('fittner_oauth_role', '')

    # 4. GET query params fallback
    if not role and hasattr(request, 'GET'):
        role = request.GET.get('role', '')

    role = str(role or '').upper().strip()

    # Re-persist recovered role back into the active session
    if role and hasattr(request, 'session'):
        request.session['google_oauth_role'] = role
        request.session.modified = True

    return role


# ---------------------------------------------------------------------------
# Account Adapter (controls allauth's email/password behaviour)
# ---------------------------------------------------------------------------

class FittnerAccountAdapter(DefaultAccountAdapter):
    """
    Adapter for allauth's *account* (email/password) subsystem.

    - Disables allauth's own signup page — Fittner has its own.
    - Returns the correct login URL for the allauth redirect flow.
    - Preserves google_oauth_role if allauth triggers logout during OAuth callback.
    """

    def is_open_for_signup(self, request):
        # Allauth's own signup form is disabled; Fittner has its own.
        return False

    def get_login_redirect_url(self, request):
        # After allauth finishes authentication it will redirect here, but
        # FittnerGoogleCallbackView intercepts the flow before allauth can
        # issue its own redirect, so this is only used as a fallback.
        return '/'

    def get_email_verification_login_redirect_url(self, request):
        return '/'

    def logout(self, request):
        role = request.session.get('google_oauth_role') if hasattr(request, 'session') else None
        super().logout(request)
        if role and hasattr(request, 'session'):
            request.session['google_oauth_role'] = role
            request.session.modified = True


# ---------------------------------------------------------------------------
# Social Account Adapter (controls Google OAuth behaviour)
# ---------------------------------------------------------------------------

class FittnerSocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Custom allauth social-account adapter for Fittner.

    Handles:
    1. Blocking ADMIN role assignment.
    2. Preventing silent account linking by matching email only.
    3. Role validation for existing Google-linked accounts.
    4. Creating role-specific profiles for new users.
    5. Populating the user's name from the Google profile.
    """

    # ------------------------------------------------------------------ #
    # is_open_for_signup
    # ------------------------------------------------------------------ #
    def is_open_for_signup(self, request, sociallogin):
        """
        Allow Google signup only for permitted roles.
        Blocks unknown or ADMIN role requests.
        """
        role = _role_from_request(request, sociallogin)
        if role not in _ALLOWED_ROLES:
            logger.warning(
                "Allauth Google signup blocked: invalid role %r from %s",
                role,
                request.META.get('REMOTE_ADDR'),
            )
            # Redirect back to the home page with an error message.
            raise ImmediateHttpResponse(
                HttpResponseRedirect('/?google_error=invalid_role')
            )
        return True

    # ------------------------------------------------------------------ #
    # pre_social_login  (fires for both new and existing accounts)
    # ------------------------------------------------------------------ #
    def pre_social_login(self, request, sociallogin):
        """
        Called just before allauth would complete the social login.

        We intercept here to:
        - Check if this Google subject already exists via GoogleIdentity and connect it.
        - Prevent automatic linking of an existing email-only account
          to a Google identity (the user must link explicitly).
        - Enforce that an existing Google-linked account can't change role.
        """
        if not sociallogin.is_existing:
            from accounts.models import GoogleIdentity
            google_sub = str(sociallogin.account.uid or '').strip()
            if google_sub:
                gid = GoogleIdentity.objects.select_related('user').filter(subject=google_sub).first()
                if gid:
                    sociallogin.connect(request, gid.user)

        if sociallogin.is_existing:
            # The SocialAccount already exists → returning user.
            existing_user = sociallogin.account.user
            requested_role = _role_from_request(request, sociallogin)

            if requested_role and existing_user.role != requested_role:
                logger.warning(
                    "Allauth role mismatch: user %s has role %s but requested %s",
                    existing_user.email,
                    existing_user.role,
                    requested_role,
                )
                raise ImmediateHttpResponse(
                    HttpResponseRedirect(
                        f'/?google_error=wrong_role&role={existing_user.role}'
                    )
                )
            return  # All good — existing user with matching role.

        # New social login — check if the email already exists in Fittner
        # without a Google SocialAccount link.
        email = sociallogin.email_addresses
        for email_obj in email:
            try:
                existing_user = User.objects.get(
                    email__iexact=email_obj.email
                )
            except User.DoesNotExist:
                continue

            # An account already exists with this email but without a Google
            # SocialAccount → do NOT silently link them.
            logger.info(
                "Allauth Google login blocked: email %s already registered "
                "without Google SocialAccount link.",
                email_obj.email,
            )
            raise ImmediateHttpResponse(
                HttpResponseRedirect(
                    '/?google_error=email_exists'
                )
            )

    # ------------------------------------------------------------------ #
    # populate_user
    # ------------------------------------------------------------------ #
    def populate_user(self, request, sociallogin, data):
        """
        Populate the Fittner User instance with data from Google's profile.
        Sets first_name, last_name, email, role, and marks email as verified.
        """
        user = super().populate_user(request, sociallogin, data)

        role = _role_from_request(request, sociallogin)
        if role in _ALLOWED_ROLES:
            user.role = role

        # Google emails are always verified.
        user.is_email_verified = True
        # Users created via Google should not have a usable password.
        user.set_unusable_password()

        return user

    # ------------------------------------------------------------------ #
    # save_user
    # ------------------------------------------------------------------ #
    def save_user(self, request, sociallogin, form=None):
        """
        Persist the new user, create GoogleIdentity, and create role-specific profile.
        """
        user = super().save_user(request, sociallogin, form=form)
        from accounts.models import GoogleIdentity
        google_sub = str(sociallogin.account.uid or '').strip()
        if google_sub:
            GoogleIdentity.objects.get_or_create(
                user=user,
                defaults={'subject': google_sub}
            )
        _ensure_role_profile(user)
        from notifications.email_service import send_welcome_email
        send_welcome_email(user)
        return user
