from django.contrib.sessions.middleware import SessionMiddleware
from django.core.cache import cache
from django.urls import reverse
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch
import time

from clients.models import ClientProfile
from gyms.models import GymProfile
from trainers.models import TrainerProfile

from .models import GoogleIdentity, User


class AuthenticationTests(APITestCase):

    def setUp(self):
        cache.clear()

    @staticmethod
    def google_claims(email='google-client@example.com', subject='google-subject-123'):
        return {
            'aud': 'google-client-id',
            'iss': 'https://accounts.google.com',
            'exp': time.time() + 3600,
            'email': email,
            'email_verified': True,
            'given_name': 'Google',
            'family_name': 'Account',
            'sub': subject,
        }

    def test_register_client(self):
        url = reverse('register')

        data = {
            'email': 'client@test.com',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
            'first_name': 'Test',
            'last_name': 'Client',
            'role': User.Role.CLIENT,
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            User.objects.filter(email='client@test.com').exists()
        )

    def test_login(self):
        User.objects.create_user(
            email='client@test.com',
            password='StrongPassword123!',
            first_name='Test',
            last_name='Client',
            role=User.Role.CLIENT,
        )

        url = reverse('login')

        data = {
            'email': 'client@test.com',
            'password': 'StrongPassword123!',
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_me_requires_authentication(self):
        url = reverse('me')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    @override_settings(GOOGLE_OAUTH_CLIENT_ID='google-client-id')
    @patch('accounts.views.id_token.verify_oauth2_token')
    def test_google_signup_creates_role_profiles_and_returns_jwts(self, verify_token):
        role_profiles = (
            (User.Role.CLIENT, ClientProfile, 'google-client@example.com'),
            (User.Role.TRAINER, TrainerProfile, 'google-trainer@example.com'),
            (User.Role.GYM, GymProfile, 'google-gym@example.com'),
        )

        for index, (role, profile_model, email) in enumerate(role_profiles):
            verify_token.return_value = self.google_claims(
                email=email,
                subject=f'google-subject-{index}',
            )
            response = self.client.post(
                reverse('google-login'),
                {'credential': 'signed-google-id-token', 'role': role},
                format='json',
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertIn('access', response.data)
            self.assertIn('refresh', response.data)
            user = User.objects.get(email=email)
            self.assertEqual(user.role, role)
            self.assertTrue(user.is_email_verified)
            self.assertFalse(user.has_usable_password())
            self.assertTrue(GoogleIdentity.objects.filter(
                user=user,
                subject=f'google-subject-{index}',
            ).exists())
            profile_filter = {'owner': user} if role == User.Role.GYM else {'user': user}
            self.assertTrue(profile_model.objects.filter(**profile_filter).exists())

        verify_token.assert_called()
        self.assertEqual(verify_token.call_args.args[0], 'signed-google-id-token')
        self.assertEqual(verify_token.call_args.args[2], 'google-client-id')

    @override_settings(GOOGLE_OAUTH_CLIENT_ID='google-client-id')
    @patch('accounts.views.id_token.verify_oauth2_token')
    def test_existing_google_subject_signs_in_to_same_account(self, verify_token):
        user = User.objects.create_user(
            email='google-client@example.com',
            password=None,
            role=User.Role.CLIENT,
        )
        GoogleIdentity.objects.create(user=user, subject='google-subject-123')
        ClientProfile.objects.create(user=user)
        verify_token.return_value = self.google_claims()

        response = self.client.post(
            reverse('google-login'),
            {'credential': 'signed-google-id-token', 'role': User.Role.CLIENT},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['id'], user.id)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    @override_settings(GOOGLE_OAUTH_CLIENT_ID='google-client-id')
    @patch('accounts.views.id_token.verify_oauth2_token')
    def test_google_login_does_not_link_by_matching_email(self, verify_token):
        User.objects.create_user(
            email='existing@example.com',
            password='StrongPassword123!',
            role=User.Role.CLIENT,
        )
        verify_token.return_value = self.google_claims(
            email='existing@example.com',
            subject='unlinked-google-subject',
        )

        response = self.client.post(
            reverse('google-login'),
            {'credential': 'signed-google-id-token', 'role': User.Role.CLIENT},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(GoogleIdentity.objects.filter(
            subject='unlinked-google-subject'
        ).exists())

    @override_settings(GOOGLE_OAUTH_CLIENT_ID='google-client-id')
    @patch('accounts.views.id_token.verify_oauth2_token')
    def test_google_login_rejects_subject_with_wrong_role(self, verify_token):
        user = User.objects.create_user(
            email='google-trainer@example.com',
            password=None,
            role=User.Role.TRAINER,
        )
        GoogleIdentity.objects.create(user=user, subject='google-subject-123')
        TrainerProfile.objects.create(user=user)
        verify_token.return_value = self.google_claims(
            email=user.email,
            subject='google-subject-123',
        )

        response = self.client.post(
            reverse('google-login'),
            {'credential': 'signed-google-id-token', 'role': User.Role.CLIENT},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(GOOGLE_OAUTH_CLIENT_ID='google-client-id')
    @patch('accounts.views.id_token.verify_oauth2_token')
    def test_google_login_requires_verified_email(self, verify_token):
        verify_token.return_value = self.google_claims(
            email='unverified@example.com'
        )
        verify_token.return_value['email_verified'] = False

        response = self.client.post(
            reverse('google-login'),
            {'credential': 'signed-google-id-token', 'role': User.Role.CLIENT},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(email='unverified@example.com').exists())

    @override_settings(GOOGLE_OAUTH_CLIENT_ID='google-client-id')
    @patch('accounts.views.id_token.verify_oauth2_token')
    def test_google_login_rejects_bad_audience_issuer_and_expiry(self, verify_token):
        invalid_claims = (
            {'aud': 'another-client-id'},
            {'iss': 'https://attacker.example'},
            {'exp': time.time() - 1},
        )
        for changes in invalid_claims:
            claims = self.google_claims(
                email=f'invalid-{len(changes)}-{list(changes)[0]}@example.com',
                subject=f'invalid-subject-{list(changes)[0]}',
            )
            claims.update(changes)
            verify_token.return_value = claims
            response = self.client.post(
                reverse('google-login'),
                {'credential': 'signed-google-id-token', 'role': User.Role.CLIENT},
                format='json',
            )
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @override_settings(GOOGLE_OAUTH_CLIENT_ID='google-client-id')
    @patch('accounts.views.id_token.verify_oauth2_token')
    def test_google_login_rejects_invalid_signature_or_expired_token(self, verify_token):
        verify_token.side_effect = ValueError('invalid token')

        response = self.client.post(
            reverse('google-login'),
            {'credential': 'invalid-or-expired-token', 'role': User.Role.CLIENT},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_google_client_id_is_rendered_on_all_login_and_register_pages(self):
        for role in ('client', 'trainer', 'gym'):
            for action in ('login', 'register'):
                response = self.client.get(f'/{role}/{action}/')
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertContains(response, 'id="google-login"')
                self.assertContains(response, f'data-role="{role.upper()}"')
                self.assertContains(response, 'data-google-client-id=')


class AllauthIntegrationTests(APITestCase):
    """
    Tests for Django Allauth Google OAuth integration:
      - Role-aware initiation view (/accounts/google/login/fittner/)
      - Token handoff view (/accounts/google/token-handoff/)
      - Custom FittnerSocialAccountAdapter security invariants
    """

    def setUp(self):
        cache.clear()

    def test_initiation_view_stores_valid_role_and_redirects(self):
        for role in ('CLIENT', 'TRAINER', 'GYM'):
            session = self.client.session
            session.clear()
            session.save()

            url = f"/accounts/google/login/fittner/?role={role}"
            response = self.client.get(url)

            self.assertEqual(response.status_code, status.HTTP_302_FOUND)
            self.assertIn('/accounts/google/login/', response.url)
            self.assertEqual(self.client.session.get('google_oauth_role'), role)

    def test_initiation_view_blocks_admin_and_invalid_roles(self):
        for bad_role in ('ADMIN', 'SUPERUSER', 'ROOT', '', 'unknown'):
            url = f"/accounts/google/login/fittner/?role={bad_role}"
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
            self.assertNotIn('google_oauth_role', self.client.session)

    def test_token_handoff_page_transfers_tokens_safely(self):
        session = self.client.session
        session['google_oauth_jwt_tokens'] = {
            'access': 'test-access-token-12345',
            'refresh': 'test-refresh-token-67890',
            'user': {'email': 'handoff@example.com', 'role': 'CLIENT'},
            'destination': '/client/dashboard/',
        }
        session.save()

        response = self.client.get('/accounts/google/token-handoff/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, 'id="fittner-token-data"')
        self.assertContains(response, 'test-access-token-12345')
        self.assertContains(response, 'test-refresh-token-67890')
        self.assertContains(response, '/client/dashboard/')

        # Verify tokens are consumed from session immediately (one-time use)
        self.assertNotIn('google_oauth_jwt_tokens', self.client.session)

    def test_token_handoff_replay_redirects_with_error(self):
        # Direct visit without tokens in session (e.g. replay attempt)
        response = self.client.get('/accounts/google/token-handoff/')
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        self.assertIn('google_error=no_token_data', response.url)

    def test_allauth_adapter_blocks_silent_email_linking(self):
        from allauth.core.exceptions import ImmediateHttpResponse
        from allauth.socialaccount.adapter import get_adapter
        from django.test import RequestFactory
        from types import SimpleNamespace

        # Existing email-password user in the database
        User.objects.create_user(
            email='existing-email@example.com',
            password='Password123!',
            role=User.Role.CLIENT,
        )

        adapter = get_adapter()
        factory = RequestFactory()
        request = factory.get('/')
        middleware = SessionMiddleware(lambda req: None)
        middleware.process_request(request)
        request.session['google_oauth_role'] = 'CLIENT'
        request.session.save()

        # Mock incoming allauth sociallogin with matching email but no existing link
        fake_email = SimpleNamespace(email='existing-email@example.com')
        fake_sociallogin = SimpleNamespace(
            is_existing=False,
            account=SimpleNamespace(uid='new-google-sub-999'),
            email_addresses=[fake_email],
        )

        with self.assertRaises(ImmediateHttpResponse) as ctx:
            adapter.pre_social_login(request, fake_sociallogin)

        # Confirm the user is redirected away, preventing account hijacking
        self.assertIn('google_error=email_exists', ctx.exception.response.url)

    def test_allauth_adapter_blocks_role_mismatch_for_returning_users(self):
        from allauth.core.exceptions import ImmediateHttpResponse
        from allauth.socialaccount.adapter import get_adapter
        from django.test import RequestFactory
        from types import SimpleNamespace

        trainer_user = User.objects.create_user(
            email='trainer-google@example.com',
            password='Password123!',
            role=User.Role.TRAINER,
        )

        adapter = get_adapter()
        factory = RequestFactory()
        request = factory.get('/')
        middleware = SessionMiddleware(lambda req: None)
        middleware.process_request(request)
        # Attempt to sign in as CLIENT with an account registered as TRAINER
        request.session['google_oauth_role'] = 'CLIENT'
        request.session.save()

        fake_sociallogin = SimpleNamespace(
            is_existing=True,
            account=SimpleNamespace(uid='trainer-sub-123', user=trainer_user),
        )

        with self.assertRaises(ImmediateHttpResponse) as ctx:
            adapter.pre_social_login(request, fake_sociallogin)

        self.assertIn('google_error=wrong_role', ctx.exception.response.url)

    def test_client_google_auth_lifecycle(self):
        from allauth.socialaccount.adapter import get_adapter
        from allauth.socialaccount.models import SocialLogin, SocialAccount
        from clients.models import ClientProfile
        from accounts.allauth_views import _post_login_destination

        adapter = get_adapter()
        request = self.client.request().wsgi_request
        request.session['google_oauth_role'] = 'CLIENT'
        request.session.save()

        user = User(email='new_client_oauth@example.com')
        account = SocialAccount(uid='google-client-uid-1', provider='google')
        sociallogin = SocialLogin(user=user, account=account)

        user = adapter.populate_user(request, sociallogin, {'given_name': 'Alice', 'family_name': 'Smith'})
        self.assertEqual(user.role, User.Role.CLIENT)
        self.assertTrue(user.is_email_verified)

        saved_user = adapter.save_user(request, sociallogin)
        self.assertTrue(ClientProfile.objects.filter(user=saved_user).exists())
        self.assertEqual(_post_login_destination(saved_user), '/clients/profile/#complete-profile')

    def test_trainer_google_auth_lifecycle(self):
        from allauth.socialaccount.adapter import get_adapter
        from allauth.socialaccount.models import SocialLogin, SocialAccount
        from trainers.models import TrainerProfile
        from accounts.allauth_views import _post_login_destination

        adapter = get_adapter()
        request = self.client.request().wsgi_request
        request.session['google_oauth_role'] = 'TRAINER'
        request.session.save()

        user = User(email='new_trainer_oauth@example.com')
        account = SocialAccount(uid='google-trainer-uid-2', provider='google')
        sociallogin = SocialLogin(user=user, account=account)

        user = adapter.populate_user(request, sociallogin, {'given_name': 'Bob', 'family_name': 'Trainer'})
        self.assertEqual(user.role, User.Role.TRAINER)
        self.assertTrue(user.is_email_verified)

        saved_user = adapter.save_user(request, sociallogin)
        self.assertTrue(TrainerProfile.objects.filter(user=saved_user).exists())
        self.assertEqual(_post_login_destination(saved_user), '/trainer/profile-setup/')

    def test_gym_google_auth_lifecycle(self):
        from allauth.socialaccount.adapter import get_adapter
        from allauth.socialaccount.models import SocialLogin, SocialAccount
        from gyms.models import GymProfile
        from accounts.allauth_views import _post_login_destination

        adapter = get_adapter()
        request = self.client.request().wsgi_request
        request.session['google_oauth_role'] = 'GYM'
        request.session.save()

        user = User(email='new_gym_oauth@example.com')
        account = SocialAccount(uid='google-gym-uid-3', provider='google')
        sociallogin = SocialLogin(user=user, account=account)

        user = adapter.populate_user(request, sociallogin, {'given_name': 'Iron', 'family_name': 'Gym'})
        self.assertEqual(user.role, User.Role.GYM)
        self.assertTrue(user.is_email_verified)

        saved_user = adapter.save_user(request, sociallogin)
        self.assertTrue(GymProfile.objects.filter(owner=saved_user).exists())
        self.assertEqual(_post_login_destination(saved_user), '/gym/dashboard/')

    def test_role_from_request_fallback_to_sociallogin_state(self):
        from accounts.allauth_adapter import _role_from_request
        from allauth.socialaccount.models import SocialLogin, SocialAccount

        request = self.client.request().wsgi_request
        # Session has NO role (as if flushed)
        self.assertNotIn('google_oauth_role', request.session)

        user = User(email='fallback_state@example.com')
        account = SocialAccount(uid='fallback-state-uid', provider='google')
        sociallogin = SocialLogin(user=user, account=account)
        sociallogin.state = {'next': '/accounts/google/token-handoff/?role=TRAINER'}

        role = _role_from_request(request, sociallogin)
        self.assertEqual(role, 'TRAINER')
        # Check it re-persists to session
        self.assertEqual(request.session.get('google_oauth_role'), 'TRAINER')

    def test_role_from_request_fallback_to_cookie(self):
        from accounts.allauth_adapter import _role_from_request

        request = self.client.request().wsgi_request
        self.assertNotIn('google_oauth_role', request.session)
        request.COOKIES['fittner_oauth_role'] = 'GYM'

        role = _role_from_request(request)
        self.assertEqual(role, 'GYM')
        self.assertEqual(request.session.get('google_oauth_role'), 'GYM')

    def test_account_adapter_logout_preserves_role(self):
        from allauth.account.adapter import get_adapter

        account_adapter = get_adapter()
        request = self.client.request().wsgi_request
        request.session['google_oauth_role'] = 'TRAINER'
        request.session.save()

        # Simulate logout being called by allauth during callback
        account_adapter.logout(request)

        # Ensure role was restored into the new session
        self.assertEqual(request.session.get('google_oauth_role'), 'TRAINER')

    def test_init_view_sets_backup_cookie_and_next_param(self):
        url = "/accounts/google/login/fittner/?role=TRAINER"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        self.assertIn('next=', response.url)
        self.assertIn('role=TRAINER', response.url)
        self.assertIn('fittner_oauth_role', response.cookies)
        self.assertEqual(response.cookies['fittner_oauth_role'].value, 'TRAINER')

    def test_logout_view_clears_django_session(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        user = User.objects.create_user(
            email='logout_session_test@example.com',
            password='Password123!',
            role=User.Role.CLIENT,
        )
        refresh = RefreshToken.for_user(user)

        # Log into django session
        self.client.force_login(user)
        self.assertIn('_auth_user_id', self.client.session)

        # Call LogoutView
        resp = self.client.post('/api/v1/auth/logout/', {'refresh': str(refresh)}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        # Verify Django session was cleared
        self.assertNotIn('_auth_user_id', self.client.session)
