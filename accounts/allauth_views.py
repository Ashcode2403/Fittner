"""
accounts/allauth_views.py

Allauth-based Google OAuth views for Fittner.

Flow:
  1. FittnerGoogleLoginInitView
       - Receives the desired role as ?role=CLIENT|TRAINER|GYM query param.
       - Validates the role server-side.
       - Stores it securely in the Django session.
       - Redirects to allauth's standard Google login URL to start the
         OAuth 2.0 authorization-code flow with Google.

  2. fittner_google_callback  (mounted at /accounts/google/login/callback/)
       - Created via GoogleOAuth2Adapter.adapter_view(FittnerCallbackHandler).
       - Allauth handles the code exchange, state validation, and user
         authentication / creation (custom adapters in allauth_adapter.py).
       - After allauth completes authentication this handler:
           a. Issues SimpleJWT access + refresh tokens.
           b. Stores them in a one-time server-side session entry.
           c. Redirects to the token-handoff page.
       - If allauth raises ImmediateHttpResponse (adapter blocked the login)
         the response is passed through transparently.

  3. FittnerTokenHandoffView  (/accounts/google/token-handoff/)
       - Renders a minimal HTML page.
       - The page reads the JWT tokens from the session via a JSON script tag
         (never in the URL).
       - Inline JS writes them to localStorage then redirects to the dashboard.

Security notes:
  - JWT tokens are never placed in redirect URL query parameters.
  - The session entry uses a one-time pop so tokens are consumed immediately.
  - allauth handles CSRF / OAuth state validation for the callback.
  - Role is only stored in the server-side session, never trusted from the URL
    after the initiation step.
"""
import logging

from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.views import OAuth2CallbackView
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponseForbidden, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views import View
from rest_framework_simplejwt.tokens import RefreshToken

logger = logging.getLogger(__name__)

User = get_user_model()

_ALLOWED_ROLES = {
    User.Role.CLIENT,
    User.Role.TRAINER,
    User.Role.GYM,
}

# Session keys (internal; single-use)
_SESSION_ROLE_KEY   = 'google_oauth_role'
_SESSION_TOKENS_KEY = 'google_oauth_jwt_tokens'


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _post_login_destination(user):
    """Return the URL the user should land on after Google sign-in."""
    role = user.role

    if role == User.Role.CLIENT:
        try:
            profile = user.client_profile
            if not (getattr(profile, 'location', '') or '').strip() or \
               not (getattr(profile, 'fitness_goal', '') or '').strip():
                return '/clients/profile/#complete-profile'
        except Exception:
            return '/clients/profile/#complete-profile'

    elif role == User.Role.TRAINER:
        try:
            profile = user.trainer_profile
            if not (getattr(profile, 'bio', '') or '').strip() or \
               not (getattr(profile, 'location', '') or '').strip():
                return '/trainer/profile-setup/'
        except Exception:
            return '/trainer/profile-setup/'

    if role == User.Role.TRAINER:
        return '/trainer/dashboard/'
    if role == User.Role.GYM:
        return '/gym/dashboard/'
    return '/client/dashboard/'


# ---------------------------------------------------------------------------
# 1. Initiation view — validates role, saves to session, redirects to allauth
# ---------------------------------------------------------------------------

class FittnerGoogleLoginInitView(View):
    """
    Entry point for the allauth Google OAuth flow.

    URL:  /accounts/google/login/fittner/?role=CLIENT
          /accounts/google/login/fittner/?role=TRAINER
          /accounts/google/login/fittner/?role=GYM
    """

    def get(self, request, *args, **kwargs):
        role = request.GET.get('role', '').upper().strip()

        if role not in _ALLOWED_ROLES:
            logger.warning(
                "Google OAuth init rejected: invalid/missing role %r from %s",
                role,
                request.META.get('REMOTE_ADDR', '?'),
            )
            return HttpResponseForbidden(
                "A valid account role (CLIENT, TRAINER, or GYM) is required."
            )

        # Clear any existing Django auth session so allauth callback won't flush session on user mismatch
        if request.user.is_authenticated:
            from django.contrib.auth import logout as django_logout
            django_logout(request)

        # Save the role in the server-side session before handing off to allauth.
        request.session[_SESSION_ROLE_KEY] = role
        request.session.modified = True

        # Redirect to allauth's standard Google login initiation URL with role in next param for state persistence.
        redirect_url = f"{reverse('google_login')}?role={role}&next=/accounts/google/token-handoff/?role={role}"
        response = HttpResponseRedirect(redirect_url)

        # Set backup cookie for resilient role recovery across any session reset
        response.set_cookie(
            'fittner_oauth_role',
            role,
            max_age=600,
            httponly=True,
            samesite='Lax',
        )
        return response


# ---------------------------------------------------------------------------
# 2. Callback handler — subclasses OAuth2CallbackView, issues JWTs
# ---------------------------------------------------------------------------

class FittnerCallbackHandler(OAuth2CallbackView):
    """
    Overrides allauth's standard OAuth2CallbackView.

    After allauth has authenticated (or created) the user, this handler
    intercepts control to:
      - Issue SimpleJWT access + refresh tokens.
      - Store them in a one-time session entry (not in the URL).
      - Redirect to the token-handoff page.

    If allauth raises ImmediateHttpResponse (e.g. adapter blocked the login),
    the response is passed through unchanged.

    This class is instantiated via `adapter_view()` and mounted in urls.py:

        path(
            'accounts/google/login/callback/',
            FittnerCallbackHandler.adapter_view(GoogleOAuth2Adapter),
            name='google_callback',
        )
    """

    def dispatch(self, request, *args, **kwargs):
        # Let allauth run its full callback logic (code exchange, user auth).
        try:
            response = super().dispatch(request, *args, **kwargs)
        except ImmediateHttpResponse as exc:
            if hasattr(exc.response, 'delete_cookie'):
                exc.response.delete_cookie('fittner_oauth_role')
            return exc.response
        except Exception as exc:
            logger.warning("Allauth Google callback error: %s", exc)
            err_resp = HttpResponseRedirect('/?google_error=callback_error')
            err_resp.delete_cookie('fittner_oauth_role')
            return err_resp

        # After allauth completes, check whether the user is authenticated.
        user = request.user
        if not user.is_authenticated:
            # Allauth may redirect to a signup/error page for new users or
            # when the adapter blocked the login.  Pass the response through.
            if hasattr(response, 'delete_cookie'):
                response.delete_cookie('fittner_oauth_role')
            return response

        # ── Issue SimpleJWT tokens ────────────────────────────────────────
        try:
            refresh = RefreshToken.for_user(user)
            access_str  = str(refresh.access_token)
            refresh_str = str(refresh)
        except Exception as exc:
            logger.error("JWT issuance failed for user %s: %s", user.email, exc)
            jwt_resp = HttpResponseRedirect('/?google_error=jwt_error')
            jwt_resp.delete_cookie('fittner_oauth_role')
            return jwt_resp

        # Determine the post-login destination.
        destination = _post_login_destination(user)

        from accounts.serializers import UserSerializer
        user_data = dict(UserSerializer(user).data)

        # Store tokens in the session — single use.
        request.session[_SESSION_TOKENS_KEY] = {
            'access':      access_str,
            'refresh':     refresh_str,
            'user':        user_data,
            'destination': destination,
        }
        request.session.modified = True
        # Consume the role key now that the callback is done.
        request.session.pop(_SESSION_ROLE_KEY, None)

        success_resp = HttpResponseRedirect(reverse('google-token-handoff'))
        success_resp.delete_cookie('fittner_oauth_role')
        return success_resp


# Public view callable for use in urls.py
# (adapter_view returns a plain function decorated with @login_not_required)
fittner_google_callback = FittnerCallbackHandler.adapter_view(GoogleOAuth2Adapter)


# ---------------------------------------------------------------------------
# 3. Token-handoff view — bridges server session → frontend localStorage
# ---------------------------------------------------------------------------

class FittnerTokenHandoffView(View):
    """
    Renders a minimal loading page that transfers JWT tokens from the
    server session to the browser's localStorage — without ever putting
    them in a URL query parameter.

    If the session entry is missing (replay attack / direct access) the
    user is redirected to the home page with an error flag.
    """

    template_name = 'auth/google_token_handoff.html'

    def get(self, request, *args, **kwargs):
        token_data = request.session.pop(_SESSION_TOKENS_KEY, None)
        if not token_data:
            logger.warning(
                "Token handoff: no session data for %s — possible replay.",
                request.META.get('REMOTE_ADDR', '?'),
            )
            return HttpResponseRedirect('/?google_error=no_token_data')

        request.session.modified = True
        return render(request, self.template_name, {'token_data': token_data})
