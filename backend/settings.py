"""
Django settings for backend project.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from datetime import timedelta


# Load environment variables
load_dotenv(override=True)


BASE_DIR = Path(__file__).resolve().parent.parent


# ============================================================
# SECURITY
# ============================================================

SECRET_KEY = os.getenv(
    'DJANGO_SECRET_KEY',
    'django-insecure-development-only-key'
)

DEBUG = os.getenv('DJANGO_DEBUG', 'True').lower() == 'true'
GOOGLE_OAUTH_CLIENT_ID     = os.getenv('GOOGLE_OAUTH_CLIENT_ID', '').strip()
GOOGLE_OAUTH_CLIENT_SECRET = os.getenv('GOOGLE_OAUTH_CLIENT_SECRET', '').strip()

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        'DJANGO_ALLOWED_HOSTS',
        '127.0.0.1,localhost'
    ).split(',')
    if host.strip()
]


# ============================================================
# APPLICATIONS
# ============================================================

INSTALLED_APPS = [
    # Django
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Required by django-allauth
    'django.contrib.sites',

    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'drf_spectacular',

    # django-allauth core + Google social provider
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',

    # Local apps
    'accounts',
    'trainers',
    'clients',
    'gyms',
    'bookings',
    'feed',
    'invoices',
    'memberships',
    'messaging',
    'notifications',
    'payments',
    'verification',
    'admin_portal',
]


# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',

    # CORS
    'corsheaders.middleware.CorsMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # Required by django-allauth (handles account stale sessions etc.)
    'allauth.account.middleware.AccountMiddleware',
]


# ============================================================
# URL CONFIG
# ============================================================

ROOT_URLCONF = 'backend.urls'


# ============================================================
# TEMPLATES
# ============================================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


# ============================================================
# WSGI / ASGI
# ============================================================

WSGI_APPLICATION = 'backend.wsgi.application'
ASGI_APPLICATION = 'backend.asgi.application'


# ============================================================
# DATABASE
# ============================================================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {
            'timeout': 20,
        },
    }
}



# ============================================================
# CUSTOM USER
# ============================================================

AUTH_USER_MODEL = 'accounts.User'


# ============================================================
# AUTHENTICATION BACKENDS
# ============================================================

AUTHENTICATION_BACKENDS = [
    # Fittner's own email/password backend (email as username).
    'django.contrib.auth.backends.ModelBackend',

    # Required by django-allauth for social authentication.
    'allauth.account.auth_backends.AuthenticationBackend',
]


# ============================================================
# DJANGO SITES FRAMEWORK  (required by allauth)
# ============================================================

SITE_ID = 1


# ============================================================
# PASSWORD VALIDATION
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'UserAttributeSimilarityValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'MinimumLengthValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'CommonPasswordValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'NumericPasswordValidator'
        ),
    },
]


# ============================================================
# INTERNATIONALIZATION
# ============================================================

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True


# ============================================================
# STATIC FILES
# ============================================================

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']


# ============================================================
# MEDIA FILES
# ============================================================

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# ============================================================
# EMAIL (Brevo SMTP Configuration)
# ============================================================

EMAIL_BACKEND = os.getenv(
    'EMAIL_BACKEND',
    'django.core.mail.backends.smtp.EmailBackend'
)
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp-relay.brevo.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True').strip().lower() in ('true', '1', 't', 'yes')
EMAIL_USE_SSL = os.getenv('EMAIL_USE_SSL', 'False').strip().lower() in ('true', '1', 't', 'yes')
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')

BREVO_SENDER_NAME = os.getenv('BREVO_SENDER_NAME', 'Fittnerr')
BREVO_SENDER_EMAIL = os.getenv('BREVO_SENDER_EMAIL', 'ashfaque3392@gmail.com')

DEFAULT_FROM_EMAIL = f"{BREVO_SENDER_NAME} <{BREVO_SENDER_EMAIL}>"
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_TIMEOUT = int(os.getenv('EMAIL_TIMEOUT', 10))
EMAIL_ASYNC = os.getenv('EMAIL_ASYNC', 'True').strip().lower() in ('true', '1', 't', 'yes')



# ============================================================
# DJANGO REST FRAMEWORK
# ============================================================

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),

    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),

    'DEFAULT_THROTTLE_CLASSES': (
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ),

    'DEFAULT_THROTTLE_RATES': {
        'anon': '20/minute',
        'user': '120/minute',
        'login': '5/minute',
        'register': '5/minute',
    },

    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}


# ============================================================
# SIMPLE JWT
# ============================================================

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),

    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,

    'AUTH_HEADER_TYPES': ('Bearer',),
}


# ============================================================
# CORS
# ============================================================

CORS_ALLOW_ALL_ORIGINS = True


# ============================================================
# DEFAULT PRIMARY KEY
# ============================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ============================================================
# DJANGO ALLAUTH — Account settings
# ============================================================

ACCOUNT_ADAPTER              = 'accounts.allauth_adapter.FittnerAccountAdapter'
ACCOUNT_LOGIN_METHODS        = {'email'}
ACCOUNT_SIGNUP_FIELDS        = ['email*']
ACCOUNT_EMAIL_VERIFICATION   = 'none'   # Fittner handles verification itself.
ACCOUNT_SIGNUP_REDIRECT_URL  = '/'
ACCOUNT_LOGIN_REDIRECT_URL   = '/'
ACCOUNT_LOGOUT_REDIRECT_URL  = '/'
ACCOUNT_USER_MODEL_USERNAME_FIELD = None  # Our User model has username optional.


# ============================================================
# DJANGO ALLAUTH — Social-account settings
# ============================================================

SOCIALACCOUNT_ADAPTER = 'accounts.allauth_adapter.FittnerSocialAccountAdapter'

# The custom adapter handles signup; let allauth complete it.
SOCIALACCOUNT_AUTO_SIGNUP = True

# We do not want allauth to ask for email confirmation of social email.
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'

# Email addresses from Google are always verified, so trust them.
SOCIALACCOUNT_EMAIL_REQUIRED = True

# Store the SocialAccount extra data in the DB (useful for debugging).
SOCIALACCOUNT_STORE_TOKENS = True

# Allow initiating allauth Google login from a plain GET request.
SOCIALACCOUNT_LOGIN_ON_GET = True


# ============================================================
# DJANGO ALLAUTH — Google provider settings
# ============================================================

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        # OAuth 2.0 application credentials (read from .env at runtime).
        'APP': {
            'client_id': GOOGLE_OAUTH_CLIENT_ID,
            'secret':    GOOGLE_OAUTH_CLIENT_SECRET,
            'key':       '',
        },
        # Request these scopes during the OAuth flow.
        'SCOPE': [
            'profile',
            'email',
        ],
        # Ask Google for user profile info via the userinfo endpoint.
        'AUTH_PARAMS': {
            'access_type': 'online',
            'prompt':      'select_account',
        },
        # Fetch full user info from Google's userinfo endpoint.
        'FETCH_USERINFO': True,
    }
}