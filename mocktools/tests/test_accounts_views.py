"""
tests/test_accounts_views.py
Tests for auth views using Django test client and pytest-django.
Django's native auth (authenticate/login/logout) is fully exercised.
"""
import pytest
from django.test import Client
from unittest.mock import patch

from apps.accounts.models import User, AuditLog


@pytest.fixture
def client():
    return Client(enforce_csrf_checks=False)


@pytest.fixture
def existing_user(db):
    u = User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='TestPass1!secure',
        is_verified=True,
    )
    return u


# ══════════════════════════════════════════════════════════════════════════════
# Registration
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestRegisterView:

    def test_register_page_loads(self, client):
        resp = client.get('/accounts/register/')
        assert resp.status_code == 200
        assert b'Create your account' in resp.content

    @patch('apps.accounts.views.send_welcome_email')
    def test_successful_registration(self, mock_email, client):
        resp = client.post('/accounts/register/', {
            'username':         'newuser',
            'email':            'new@example.com',
            'first_name':       'New',
            'last_name':        'User',
            'password':         'Secure1!Password',
            'confirm_password': 'Secure1!Password',
        })
        assert resp.status_code == 200
        assert b'Check your inbox' in resp.content
        assert User.objects.filter(username='newuser').exists()
        mock_email.assert_called_once()

    @patch('apps.accounts.views.send_welcome_email')
    def test_registration_sends_verify_url(self, mock_email, client):
        client.post('/accounts/register/', {
            'username':         'verifyuser',
            'email':            'verify@example.com',
            'password':         'Secure1!Password',
            'confirm_password': 'Secure1!Password',
        })
        args = mock_email.call_args[0]
        assert 'verify' in args[1]  # second positional arg is verify_url

    @patch('apps.accounts.views.send_welcome_email')
    def test_phone_stored_encrypted(self, mock_email, client):
        client.post('/accounts/register/', {
            'username':         'phoneuser',
            'email':            'phone@example.com',
            'phone':            '+15551234567',
            'password':         'Secure1!Password',
            'confirm_password': 'Secure1!Password',
        })
        raw = User.objects.filter(username='phoneuser').values('phone').first()['phone']
        assert raw != '+15551234567'  # must be encrypted at rest

    def test_duplicate_username_rejected(self, client, existing_user):
        resp = client.post('/accounts/register/', {
            'username':         'testuser',
            'email':            'other@example.com',
            'password':         'Secure1!Password',
            'confirm_password': 'Secure1!Password',
        })
        assert b'already taken' in resp.content

    def test_duplicate_email_rejected(self, client, existing_user):
        resp = client.post('/accounts/register/', {
            'username':         'otheruser',
            'email':            'test@example.com',
            'password':         'Secure1!Password',
            'confirm_password': 'Secure1!Password',
        })
        assert b'already exists' in resp.content

    def test_password_mismatch_rejected(self, client):
        resp = client.post('/accounts/register/', {
            'username':         'mismatch',
            'email':            'mismatch@example.com',
            'password':         'Secure1!Password',
            'confirm_password': 'Different1!Password',
        })
        assert b'do not match' in resp.content
        assert not User.objects.filter(username='mismatch').exists()

    def test_weak_password_rejected(self, client):
        resp = client.post('/accounts/register/', {
            'username':         'weakpass',
            'email':            'weak@example.com',
            'password':         'password',
            'confirm_password': 'password',
        })
        assert resp.status_code == 200
        assert not User.objects.filter(username='weakpass').exists()

    def test_short_username_rejected(self, client):
        resp = client.post('/accounts/register/', {
            'username':         'ab',
            'email':            'short@example.com',
            'password':         'Secure1!Password',
            'confirm_password': 'Secure1!Password',
        })
        assert b'at least 3' in resp.content

    def test_invalid_username_chars_rejected(self, client):
        resp = client.post('/accounts/register/', {
            'username':         'bad user!',
            'email':            'bad@example.com',
            'password':         'Secure1!Password',
            'confirm_password': 'Secure1!Password',
        })
        assert b'letters, numbers' in resp.content or b'Username' in resp.content


# ══════════════════════════════════════════════════════════════════════════════
# Login
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestLoginView:

    def test_login_page_loads(self, client):
        resp = client.get('/accounts/login/')
        assert resp.status_code == 200
        assert b'Sign in' in resp.content

    def test_login_with_email(self, client, existing_user):
        resp = client.post('/accounts/login/', {
            'identifier': 'test@example.com',
            'password':   'TestPass1!secure',
            'next':       '/dashboard/',
        })
        assert resp.status_code == 302
        assert '/dashboard/' in resp['Location']

    def test_login_with_username(self, client, existing_user):
        resp = client.post('/accounts/login/', {
            'identifier': 'testuser',
            'password':   'TestPass1!secure',
            'next':       '/dashboard/',
        })
        assert resp.status_code == 302

    def test_login_sets_session(self, client, existing_user):
        client.post('/accounts/login/', {
            'identifier': 'testuser',
            'password':   'TestPass1!secure',
        })
        # Session should now contain auth info
        assert '_auth_user_id' in client.session

    def test_wrong_password_rejected(self, client, existing_user):
        resp = client.post('/accounts/login/', {
            'identifier': 'testuser',
            'password':   'WrongPass1!',
        })
        assert resp.status_code == 200
        assert b'Invalid credentials' in resp.content

    def test_nonexistent_user_rejected(self, client):
        resp = client.post('/accounts/login/', {
            'identifier': 'ghost@example.com',
            'password':   'SomePass1!',
        })
        assert b'Invalid credentials' in resp.content

    def test_inactive_user_rejected(self, client):
        User.objects.create_user(
            'inactive', 'inactive@example.com', 'InactivePass1!',
            is_active=False
        )
        resp = client.post('/accounts/login/', {
            'identifier': 'inactive',
            'password':   'InactivePass1!',
        })
        assert b'deactivated' in resp.content

    def test_authenticated_user_redirected_from_login(self, client, existing_user):
        client.force_login(existing_user)
        resp = client.get('/accounts/login/')
        assert resp.status_code == 302


# ══════════════════════════════════════════════════════════════════════════════
# Logout
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestLogoutView:

    def test_logout_clears_session(self, client, existing_user):
        client.force_login(existing_user)
        resp = client.get('/accounts/logout/')
        assert resp.status_code == 302
        assert '_auth_user_id' not in client.session

    def test_after_logout_dashboard_redirects(self, client, existing_user):
        client.force_login(existing_user)
        client.get('/accounts/logout/')
        resp = client.get('/dashboard/')
        assert '/accounts/login/' in resp['Location']

    def test_unauthenticated_logout_redirects_to_login(self, client):
        resp = client.get('/accounts/logout/')
        assert resp.status_code == 302
        assert 'login' in resp['Location']


# ══════════════════════════════════════════════════════════════════════════════
# Email verification
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestEmailVerification:

    def test_valid_token_verifies_user(self, client):
        u = User.objects.create_user('unverified', 'unverified@example.com', 'UnvPass1!')
        token = u.generate_verify_token()
        resp = client.get(f'/accounts/verify/{token}/')
        assert resp.status_code == 200
        assert b'verified' in resp.content.lower()
        u.refresh_from_db()
        assert u.is_verified is True
        assert u.verify_token == ''

    def test_invalid_token_shows_failure(self, client):
        resp = client.get('/accounts/verify/totally-fake-token/')
        assert resp.status_code == 200
        assert b'Invalid' in resp.content or b'invalid' in resp.content


# ══════════════════════════════════════════════════════════════════════════════
# Password reset
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestPasswordReset:

    @patch('apps.accounts.views.send_password_reset_email')
    def test_reset_request_sends_email(self, mock_email, client, existing_user):
        resp = client.post('/accounts/password-reset/', {'email': 'test@example.com'})
        assert resp.status_code == 200
        assert b'Check your email' in resp.content
        mock_email.assert_called_once()

    @patch('apps.accounts.views.send_password_reset_email')
    def test_reset_request_anti_enumeration(self, mock_email, client):
        """Always shows success — never leaks whether email exists."""
        resp = client.post('/accounts/password-reset/', {'email': 'ghost@example.com'})
        assert resp.status_code == 200
        assert b'Check your email' in resp.content
        mock_email.assert_not_called()

    def test_valid_reset_token_shows_form(self, client, existing_user):
        raw = existing_user.generate_reset_token()
        resp = client.get(f'/accounts/password-reset/{raw}/')
        assert resp.status_code == 200
        assert b'new password' in resp.content.lower()

    def test_password_reset_changes_password(self, client, existing_user):
        raw = existing_user.generate_reset_token()
        resp = client.post(f'/accounts/password-reset/{raw}/', {
            'password':         'NewSecure1!Pass',
            'confirm_password': 'NewSecure1!Pass',
        })
        assert resp.status_code == 302
        existing_user.refresh_from_db()
        assert existing_user.check_password('NewSecure1!Pass') is True

    def test_reset_token_cleared_after_use(self, client, existing_user):
        raw = existing_user.generate_reset_token()
        client.post(f'/accounts/password-reset/{raw}/', {
            'password':         'NewSecure1!Pass',
            'confirm_password': 'NewSecure1!Pass',
        })
        existing_user.refresh_from_db()
        assert existing_user.reset_token == ''

    def test_invalid_reset_token_rejected(self, client):
        resp = client.get('/accounts/password-reset/invalid-token/')
        assert resp.status_code == 200
        assert b'expired' in resp.content.lower() or b'invalid' in resp.content.lower()

    def test_reset_weak_password_rejected(self, client, existing_user):
        raw = existing_user.generate_reset_token()
        resp = client.post(f'/accounts/password-reset/{raw}/', {
            'password':         'weak',
            'confirm_password': 'weak',
        })
        assert resp.status_code == 200
        existing_user.refresh_from_db()
        assert existing_user.check_password('weak') is False
