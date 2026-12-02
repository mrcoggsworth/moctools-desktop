"""
tests/test_accounts_models.py
Tests for User and AuditLog Django ORM models.
Uses pytest-django with the mongomock-backed test database.
"""
import pytest
from datetime import timedelta
from django.utils import timezone
from django.test import TestCase

from apps.accounts.models import User, AuditLog


# ══════════════════════════════════════════════════════════════════════════════
# User — creation & basic fields
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestUserCreation:

    def test_create_user_minimal(self):
        u = User.objects.create_user(
            username='alice', email='alice@example.com', password='Hunter2!Secret'
        )
        assert u.pk is not None
        assert u.username == 'alice'
        assert u.email == 'alice@example.com'
        assert u.role == 'user'
        assert u.is_active is True
        assert u.is_verified is False
        assert u.is_staff is False

    def test_username_must_be_unique(self):
        from django.db import IntegrityError
        User.objects.create_user('bob', 'bob@example.com', 'BobPass1!')
        with pytest.raises(Exception):  # IntegrityError or ValidationError
            User.objects.create_user('bob', 'bob2@example.com', 'BobPass1!')

    def test_email_must_be_unique(self):
        User.objects.create_user('carol', 'carol@example.com', 'CarolPass1!')
        with pytest.raises(Exception):
            User.objects.create_user('carol2', 'carol@example.com', 'CarolPass1!')

    def test_default_role_is_user(self):
        u = User.objects.create_user('dave', 'dave@example.com', 'DavePass1!')
        assert u.role == 'user'

    def test_create_superuser(self):
        u = User.objects.create_superuser('admin', 'admin@example.com', 'AdminPass1!')
        assert u.role == 'admin'
        assert u.is_staff is True
        assert u.is_superuser is True
        assert u.is_verified is True

    def test_str_representation(self):
        u = User.objects.create_user('eve', 'eve@example.com', 'EvePass1!')
        assert 'eve' in str(u)

    def test_extra_fields_saved(self):
        u = User.objects.create_user(
            'frank', 'frank@example.com', 'FrankPass1!',
            first_name='Frank', last_name='Smith'
        )
        reloaded = User.objects.get(username='frank')
        assert reloaded.first_name == 'Frank'
        assert reloaded.last_name == 'Smith'


# ══════════════════════════════════════════════════════════════════════════════
# User — password hashing
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestUserPassword:

    def test_password_is_hashed(self):
        u = User.objects.create_user('grace', 'grace@example.com', 'GracePass1!')
        assert u.password != 'GracePass1!'
        assert u.password != ''

    def test_correct_password_accepted(self):
        u = User.objects.create_user('heidi', 'heidi@example.com', 'HeidiPass1!')
        assert u.check_password('HeidiPass1!') is True

    def test_wrong_password_rejected(self):
        u = User.objects.create_user('ivan', 'ivan@example.com', 'IvanPass1!')
        assert u.check_password('WrongPass1!') is False

    def test_password_change(self):
        u = User.objects.create_user('judy', 'judy@example.com', 'FirstPass1!')
        u.set_password('SecondPass1!')
        u.save()
        assert u.check_password('SecondPass1!') is True
        assert u.check_password('FirstPass1!') is False


# ══════════════════════════════════════════════════════════════════════════════
# User — phone encryption via EncryptedCharField
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestUserEncryption:

    def test_phone_encrypted_at_rest(self):
        u = User.objects.create_user('karl', 'karl@example.com', 'KarlPass1!')
        u.phone = '+15550001234'
        u.save()
        # Fetch raw value directly from DB — should NOT be plaintext
        from django.db import connection
        raw = User.objects.filter(username='karl').values('phone').first()['phone']
        assert raw != '+15550001234'
        assert len(raw) > 20  # Fernet tokens are longer

    def test_phone_decrypted_via_orm(self):
        u = User.objects.create_user('lena', 'lena@example.com', 'LenaPass1!')
        u.phone = '+15559998888'
        u.save()
        reloaded = User.objects.get(username='lena')
        assert reloaded.phone == '+15559998888'

    def test_empty_phone_stored_as_empty(self):
        u = User.objects.create_user('mike', 'mike@example.com', 'MikePass1!')
        u.phone = ''
        u.save()
        assert User.objects.get(username='mike').phone == ''

    def test_phone_update_persists(self):
        u = User.objects.create_user('nina', 'nina@example.com', 'NinaPass1!')
        u.phone = '+15550000001'
        u.save()
        u.phone = '+15550000002'
        u.save()
        assert User.objects.get(username='nina').phone == '+15550000002'


# ══════════════════════════════════════════════════════════════════════════════
# User — password reset tokens
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestPasswordResetToken:

    def _make_user(self):
        return User.objects.create_user('oscar', 'oscar@example.com', 'OscarPass1!')

    def test_generate_reset_token_returns_raw_token(self):
        u = self._make_user()
        raw = u.generate_reset_token()
        assert raw and len(raw) > 20

    def test_stored_token_is_hashed(self):
        u = self._make_user()
        raw = u.generate_reset_token()
        assert u.reset_token != raw
        assert len(u.reset_token) == 64  # sha256 hex digest

    def test_valid_token_verifies(self):
        u = self._make_user()
        raw = u.generate_reset_token()
        assert u.verify_reset_token(raw) is True

    def test_wrong_token_rejected(self):
        u = self._make_user()
        u.generate_reset_token()
        assert u.verify_reset_token('totally-wrong-token') is False

    def test_expired_token_rejected(self):
        u = self._make_user()
        raw = u.generate_reset_token()
        u.reset_token_exp = timezone.now() - timedelta(seconds=1)
        u.save()
        assert u.verify_reset_token(raw) is False

    def test_clear_reset_token(self):
        u = self._make_user()
        u.generate_reset_token()
        u.clear_reset_token()
        reloaded = User.objects.get(pk=u.pk)
        assert reloaded.reset_token == ''
        assert reloaded.reset_token_exp is None


# ══════════════════════════════════════════════════════════════════════════════
# User — email verification tokens
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestEmailVerificationToken:

    def test_generate_verify_token(self):
        u = User.objects.create_user('petra', 'petra@example.com', 'PetraPass1!')
        token = u.generate_verify_token()
        assert token and len(token) > 20
        assert u.verify_token == token

    def test_verify_token_persisted(self):
        u = User.objects.create_user('quinn', 'quinn@example.com', 'QuinnPass1!')
        token = u.generate_verify_token()
        reloaded = User.objects.get(pk=u.pk)
        assert reloaded.verify_token == token


# ══════════════════════════════════════════════════════════════════════════════
# User — favorites (ArrayField)
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestUserFavorites:

    def test_default_favorites_empty(self):
        u = User.objects.create_user('rob', 'rob@example.com', 'RobPass1!')
        assert u.favorite_tools == []

    def test_add_and_retrieve_favorites(self):
        u = User.objects.create_user('sue', 'sue@example.com', 'SuePass1!')
        u.favorite_tools = ['regex-tester', 'password-generator']
        u.save()
        reloaded = User.objects.get(pk=u.pk)
        assert 'regex-tester' in reloaded.favorite_tools
        assert 'password-generator' in reloaded.favorite_tools

    def test_partial_update_favorites(self):
        u = User.objects.create_user('tom', 'tom@example.com', 'TomPass1!')
        u.favorite_tools = ['regex-tester']
        u.save(update_fields=['favorite_tools'])
        assert User.objects.get(pk=u.pk).favorite_tools == ['regex-tester']


# ══════════════════════════════════════════════════════════════════════════════
# AuditLog
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestAuditLog:

    def _make_user(self):
        return User.objects.create_user('una', 'una@example.com', 'UnaPass1!')

    def test_record_creates_log(self):
        u = self._make_user()
        AuditLog.record(u, 'regex-tester', 'Regex Tester', {'pattern': r'\d+'})
        log = AuditLog.objects.get(user=u)
        assert log.tool_slug == 'regex-tester'
        assert log.tool_name == 'Regex Tester'
        assert log.inputs == {'pattern': r'\d+'}
        assert log.username == 'una'

    def test_record_captures_ip(self):
        u = self._make_user()
        mock_request = type('R', (), {
            'META': {'REMOTE_ADDR': '10.0.0.1', 'HTTP_USER_AGENT': 'TestBrowser/1.0'}
        })()
        AuditLog.record(u, 'password-generator', 'Password Generator',
                        {'length': 16}, request=mock_request)
        log = AuditLog.objects.filter(user=u).first()
        assert log.ip_address == '10.0.0.1'
        assert 'TestBrowser' in log.user_agent

    def test_multiple_logs_per_user(self):
        u = self._make_user()
        AuditLog.record(u, 'regex-tester', 'Regex Tester', {})
        AuditLog.record(u, 'regex-tester', 'Regex Tester', {})
        AuditLog.record(u, 'password-generator', 'Password Generator', {})
        assert AuditLog.objects.filter(user=u).count() == 3

    def test_log_without_request(self):
        u = self._make_user()
        AuditLog.record(u, 'regex-tester', 'Regex Tester', {}, request=None)
        log = AuditLog.objects.filter(user=u).first()
        assert log.ip_address is None
        assert log.user_agent == ''

    def test_user_fk_set_null_on_delete(self):
        u = self._make_user()
        AuditLog.record(u, 'regex-tester', 'Regex Tester', {})
        uid = u.pk
        u.delete()
        log = AuditLog.objects.filter(username='una').first()
        assert log is not None
        assert log.user is None  # SET_NULL preserved the log
