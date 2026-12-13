from django.conf import settings
from django.db import IntegrityError, transaction
from django.shortcuts import render
from types import SimpleNamespace
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request as UrlRequest, urlopen

# Create your views here.
from django.contrib.auth import get_user_model

from .throttles import LoginRateThrottle
from .throttles import RegisterRateThrottle

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from google.auth.exceptions import GoogleAuthError
from google.oauth2 import id_token

from rest_framework_simplejwt.tokens import RefreshToken

from .models import GoogleIdentity
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
)
from notifications.email_service import send_welcome_email

User = get_user_model()


class GoogleUrllibRequest:

    def __call__(self, url, method='GET', body=None, headers=None, timeout=10):
        request = UrlRequest(
            url,
            data=body,
            headers=headers or {},
            method=method,
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                return SimpleNamespace(
                    status=response.status,
                    data=response.read(),
                    headers=response.headers,
                )
        except HTTPError as error:
            return SimpleNamespace(
                status=error.code,
                data=error.read(),
                headers=error.headers,
            )
        except URLError as error:
            raise GoogleAuthError('Unable to contact Google for token verification.') from error


class RegisterView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]


    def post(self, request):

        serializer = RegisterSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save()
        send_welcome_email(user)

        return Response(
            {
                'message': 'Registration successful.',
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )

def client_dashboard_page(request):
    return render(
        request,
        "client/dashboard.html"
    )


def client_login_page(request):
    return render(
        request,
        "auth/client/login.html",
        {'google_oauth_client_id': settings.GOOGLE_OAUTH_CLIENT_ID},
    )


def client_register_page(request):
    return render(
        request,
        "auth/client/register.html",
        {'google_oauth_client_id': settings.GOOGLE_OAUTH_CLIENT_ID},
    )


def trainer_dashboard_page(request):
    return render(
        request,
        "trainer/dashboard.html"
    )


def trainer_login_page(request):
    return render(
        request,
        "auth/trainer/login.html",
        {'google_oauth_client_id': settings.GOOGLE_OAUTH_CLIENT_ID},
    )


def trainer_register_page(request):
    return render(
        request,
        "auth/trainer/register.html",
        {'google_oauth_client_id': settings.GOOGLE_OAUTH_CLIENT_ID},
    )


class LoginView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):

        serializer = LoginSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        user = serializer.validated_data['user']

        refresh = RefreshToken.for_user(user)
        refresh['role'] = user.role
        refresh['email'] = user.email
        refresh['is_superuser'] = user.is_superuser
        refresh['is_staff'] = user.is_staff
        refresh['first_name'] = user.first_name
        refresh['last_name'] = user.last_name

        return Response(
            {
                'message': 'Login successful.',
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
            }
        )


class GoogleLoginView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        credential = request.data.get('credential')
        requested_role = request.data.get('role')
        allowed_roles = {
            User.Role.CLIENT,
            User.Role.TRAINER,
            User.Role.GYM,
        }

        if requested_role not in allowed_roles:
            return Response(
                {'detail': 'A valid account role is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not settings.GOOGLE_OAUTH_CLIENT_ID:
            return Response(
                {'detail': 'Google sign-in is not configured on this server.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        if not credential:
            return Response(
                {'detail': 'Google credential is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            claims = id_token.verify_oauth2_token(
                credential,
                GoogleUrllibRequest(),
                settings.GOOGLE_OAUTH_CLIENT_ID,
            )
        except (ValueError, GoogleAuthError):
            return Response(
                {'detail': 'Google credential is invalid or expired.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not isinstance(claims, dict):
            return Response(
                {'detail': 'Google credential is invalid or expired.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        audience = claims.get('aud')
        issuer = claims.get('iss')
        expires_at = claims.get('exp')
        if (
            not isinstance(audience, str)
            or audience != settings.GOOGLE_OAUTH_CLIENT_ID
            or not isinstance(issuer, str)
            or issuer not in ('accounts.google.com', 'https://accounts.google.com')
            or not isinstance(expires_at, (int, float))
            or isinstance(expires_at, bool)
            or expires_at <= time.time()
        ):
            return Response(
                {'detail': 'Google credential is invalid or expired.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        subject_claim = claims.get('sub')
        email_claim = claims.get('email')
        subject = subject_claim.strip() if isinstance(subject_claim, str) else ''
        email = email_claim.strip().lower() if isinstance(email_claim, str) else ''
        if not subject or not email or claims.get('email_verified') is not True:
            return Response(
                {'detail': 'A verified Google email address is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        is_new_user = False
        try:
            with transaction.atomic():
                google_identity = GoogleIdentity.objects.select_related(
                    'user'
                ).filter(subject=subject).first()
                if google_identity:
                    user = google_identity.user
                else:
                    if User.objects.filter(email__iexact=email).exists():
                        return Response(
                            {
                                'detail': (
                                    'This email already has an account. '
                                    "Sign in using that account's existing method."
                                )
                            },
                            status=status.HTTP_409_CONFLICT,
                        )
                    user = User(
                        email=email,
                        first_name=(claims.get('given_name') or '')[:150],
                        last_name=(claims.get('family_name') or '')[:150],
                        role=requested_role,
                        is_email_verified=True,
                    )
                    user.set_unusable_password()
                    user.save()
                    GoogleIdentity.objects.create(user=user, subject=subject)
                    is_new_user = True
                try:
                    from allauth.socialaccount.models import SocialAccount
                    SocialAccount.objects.get_or_create(
                        user=user,
                        provider='google',
                        uid=subject,
                        defaults={'extra_data': claims}
                    )
                except Exception:
                    pass
                _ensure_google_role_profile(user)
        except IntegrityError:
            google_identity = GoogleIdentity.objects.select_related(
                'user'
            ).filter(subject=subject).first()
            if google_identity is None:
                return Response(
                    {'detail': 'Unable to create your account. Please try again.'},
                    status=status.HTTP_409_CONFLICT,
                )
            user = google_identity.user

        if not user.is_active:
            return Response(
                {'detail': 'This account is inactive.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if user.role != requested_role:
            return Response(
                {'detail': f'This Google account is already registered as {user.get_role_display()}.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=['is_email_verified', 'updated_at'])

        if is_new_user:
            send_welcome_email(user)

        refresh = RefreshToken.for_user(user)
        return Response({
            'message': 'Google sign-in successful.',
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data,
        })


def _ensure_google_role_profile(user):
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


class MeView(APIView):

    def get(self, request):

        serializer = UserSerializer(
            request.user
        )

        return Response(
            serializer.data
        )


from rest_framework_simplejwt.tokens import RefreshToken


from rest_framework.permissions import AllowAny


class LogoutView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return Response(
                {
                    'detail': 'Refresh token is required.'
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()

            http_request = getattr(request, '_request', request)
            if hasattr(http_request, 'session'):
                from django.contrib.auth import logout as django_logout
                django_logout(http_request)

            return Response(
                {
                    'message': 'Logout successful.'
                },
                status=status.HTTP_200_OK,
            )

        except Exception:
            return Response(
                {
                    'detail': 'Invalid or expired refresh token.'
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


def admin_login_page(request):
    return render(request, "auth/admin/login.html")

def admin_register_page(request):
    return render(request, "auth/admin/register.html")

def admin_dashboard_page(request):
    return render(request, "admin_portal/dashboard.html")

def admin_gyms_page(request):
    return render(request, "admin_portal/gyms.html")

def admin_trainers_page(request):
    return render(request, "admin_portal/trainers.html")

def admin_reports_page(request):
    return render(request, "admin_portal/reports.html")

def admin_memberships_page(request):
    return render(request, "admin_portal/memberships.html")

# ── New Super Admin Management System pages ───────────────────────────────

def admin_users_page(request):
    return render(request, "admin_portal/users.html")

def admin_verifications_page(request):
    return render(request, "admin_portal/verifications.html")

def admin_bookings_page(request):
    return render(request, "admin_portal/bookings.html")

def admin_payments_page(request):
    return render(request, "admin_portal/payments.html")

def admin_tickets_page(request):
    return render(request, "admin_portal/tickets.html")

def admin_settings_page(request):
    return render(request, "admin_portal/settings.html")

def admin_audit_log_page(request):
    return render(request, "admin_portal/audit_log.html")
