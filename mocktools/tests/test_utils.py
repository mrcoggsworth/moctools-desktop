"""
tests/test_utils.py
Tests for encryption helpers, tool registry, and password validation.
No database required for these tests.
"""
import pytest

from apps.accounts.encryption import encrypt, decrypt
from apps.tools.registry import get_tools_for_user, get_tool, TOOLS


# ══════════════════════════════════════════════════════════════════════════════
# Encryption
# ══════════════════════════════════════════════════════════════════════════════

class TestEncryption:

    def test_encrypt_returns_different_value(self):
        assert encrypt('hello world') != 'hello world'

    def test_decrypt_restores_original(self):
        original = 'sensitive data 123'
        assert decrypt(encrypt(original)) == original

    def test_encrypt_empty_string_returns_empty(self):
        assert encrypt('') == ''

    def test_decrypt_empty_string_returns_empty(self):
        assert decrypt('') == ''

    def test_encrypt_produces_different_tokens_each_time(self):
        """Fernet uses random IVs — same plaintext produces different ciphertext."""
        a = encrypt('same value')
        b = encrypt('same value')
        assert a != b

    def test_both_tokens_decrypt_to_same_plaintext(self):
        a = encrypt('same value')
        b = encrypt('same value')
        assert decrypt(a) == decrypt(b) == 'same value'

    def test_unicode_roundtrip(self):
        value = 'héllo wörld 🔐'
        assert decrypt(encrypt(value)) == value

    def test_long_string_roundtrip(self):
        value = 'x' * 10_000
        assert decrypt(encrypt(value)) == value

    def test_invalid_token_raises(self):
        with pytest.raises(Exception):
            decrypt('not-a-valid-fernet-token')

    def test_encrypt_none_returns_none_or_empty(self):
        # Should handle None gracefully (returns empty, doesn't raise)
        result = encrypt(None)
        assert result is None or result == ''

    def test_decrypt_none_returns_none_or_empty(self):
        result = decrypt(None)
        assert result is None or result == ''


# ══════════════════════════════════════════════════════════════════════════════
# Tool Registry
# ══════════════════════════════════════════════════════════════════════════════

class TestToolRegistry:

    def test_all_tools_have_required_keys(self):
        required = {'slug', 'name', 'description', 'icon', 'category', 'roles', 'color'}
        for tool in TOOLS:
            missing = required - tool.keys()
            assert not missing, f"Tool '{tool.get('slug')}' missing keys: {missing}"

    def test_get_tool_by_slug(self):
        tool = get_tool('regex-tester')
        assert tool is not None
        assert tool['name'] == 'Regex Tester'

    def test_get_password_generator(self):
        tool = get_tool('password-generator')
        assert tool is not None
        assert tool['name'] == 'Password Generator'

    def test_get_nonexistent_tool_returns_none(self):
        assert get_tool('does-not-exist') is None

    def test_get_tool_empty_string_returns_none(self):
        assert get_tool('') is None

    def test_user_role_gets_user_tools(self):
        mock_user = type('U', (), {'role': 'user'})()
        tools = get_tools_for_user(mock_user)
        assert len(tools) > 0
        for t in tools:
            assert 'user' in t['roles']

    def test_admin_role_gets_admin_tools(self):
        mock_user = type('U', (), {'role': 'admin'})()
        tools = get_tools_for_user(mock_user)
        assert len(tools) > 0

    def test_unknown_role_gets_no_tools(self):
        mock_user = type('U', (), {'role': 'superrole'})()
        tools = get_tools_for_user(mock_user)
        # Should return tools only if 'superrole' is in roles list — it isn't
        for t in tools:
            assert 'superrole' in t['roles']

    def test_all_slugs_are_unique(self):
        slugs = [t['slug'] for t in TOOLS]
        assert len(slugs) == len(set(slugs))

    def test_all_slugs_are_url_safe(self):
        import re
        for tool in TOOLS:
            assert re.match(r'^[a-z0-9-]+$', tool['slug']), \
                f"Slug '{tool['slug']}' is not URL-safe (lowercase, digits, hyphens only)"

    def test_all_roles_are_valid(self):
        valid_roles = {'user', 'admin'}
        for tool in TOOLS:
            for role in tool['roles']:
                assert role in valid_roles, \
                    f"Tool '{tool['slug']}' has unknown role: '{role}'"


# ══════════════════════════════════════════════════════════════════════════════
# Password validation helper
# ══════════════════════════════════════════════════════════════════════════════

class TestPasswordValidation:
    """Tests for _validate_password from accounts.views."""

    def _validate(self, pw):
        from apps.accounts.views import _validate_password
        return _validate_password(pw)

    def test_strong_password_no_errors(self):
        assert self._validate('Secure1!Password') == []

    def test_minimum_length_boundary(self):
        assert self._validate('Secur1!Pa') != []   # 9 chars — fail
        assert self._validate('Secur1!Pas') == []  # 10 chars — pass

    def test_too_short_returns_error(self):
        errors = self._validate('Short1!')
        assert any('10 characters' in e for e in errors)

    def test_no_uppercase_returns_error(self):
        errors = self._validate('nouppercase1!')
        assert any('uppercase' in e for e in errors)

    def test_no_lowercase_returns_error(self):
        errors = self._validate('NOLOWERCASE1!')
        assert any('lowercase' in e for e in errors)

    def test_no_digit_returns_error(self):
        errors = self._validate('NoDigitHere!')
        assert any('number' in e for e in errors)

    def test_no_special_char_returns_error(self):
        errors = self._validate('NoSpecialChar1')
        assert any('special' in e for e in errors)

    def test_multiple_violations_all_reported(self):
        errors = self._validate('short')
        assert len(errors) >= 2

    def test_empty_string_fails_all_checks(self):
        errors = self._validate('')
        assert len(errors) >= 4
