"""
tests/test_tools_views.py
Tests for tool API endpoints: regex_tester, password_generator, toggle_favorite.
All endpoints return JSON and require Django authentication.
"""
import json
import pytest
from django.test import Client

from apps.accounts.models import User, AuditLog


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username='tooluser',
        email='tooluser@example.com',
        password='ToolUser1!Pass',
        is_active=True,
    )


@pytest.fixture
def auth_client(user):
    c = Client(enforce_csrf_checks=False)
    c.force_login(user)
    return c, user


@pytest.fixture
def anon_client():
    return Client(enforce_csrf_checks=False)


def json_post(client, url, data):
    resp = client.post(url, data)
    return resp, json.loads(resp.content)


# ══════════════════════════════════════════════════════════════════════════════
# Auth guard — unauthenticated requests redirect to login
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestToolAuthGuard:

    def test_regex_requires_auth(self, anon_client):
        resp = anon_client.post('/tools/regex-tester/', {'pattern': r'\d+'})
        assert resp.status_code == 302
        assert 'login' in resp['Location']

    def test_password_gen_requires_auth(self, anon_client):
        resp = anon_client.post('/tools/password-generator/', {'length': '16'})
        assert resp.status_code == 302

    def test_favorite_requires_auth(self, anon_client):
        resp = anon_client.post('/tools/favorite/', {'slug': 'regex-tester'})
        assert resp.status_code == 302

    def test_get_method_not_allowed_on_tool_endpoints(self, auth_client):
        client, _ = auth_client
        assert client.get('/tools/regex-tester/').status_code == 405
        assert client.get('/tools/password-generator/').status_code == 405
        assert client.get('/tools/favorite/').status_code == 405


# ══════════════════════════════════════════════════════════════════════════════
# Regex Tester
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestRegexTesterView:

    def test_basic_digit_match(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     r'\d+',
            'test_string': 'abc 123 def 456',
        })
        assert resp.status_code == 200
        assert data['success'] is True
        assert data['match_count'] == 2
        matches = [m['match'] for m in data['matches']]
        assert '123' in matches
        assert '456' in matches

    def test_no_matches_returns_empty_list(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     r'\d+',
            'test_string': 'no digits here',
        })
        assert data['success'] is True
        assert data['match_count'] == 0
        assert data['matches'] == []

    def test_invalid_pattern_returns_error(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     '[invalid',
            'test_string': 'test',
        })
        assert data['success'] is False
        assert 'error' in data
        assert 'regex' in data['error'].lower() or 'invalid' in data['error'].lower()

    def test_missing_pattern_returns_error(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'test_string': 'some text',
        })
        assert data['success'] is False

    def test_case_insensitive_flag(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     'hello',
            'test_string': 'HELLO world Hello',
            'flags':       'i',
        })
        assert data['success'] is True
        assert data['match_count'] == 2

    def test_multiline_flag(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     r'^\d+',
            'test_string': '123\n456\nabc',
            'flags':       'm',
        })
        assert data['success'] is True
        assert data['match_count'] == 2

    def test_named_groups_returned(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     r'(?P<year>\d{4})-(?P<month>\d{2})',
            'test_string': '2024-03',
        })
        assert data['success'] is True
        assert data['matches'][0]['named'] == {'year': '2024', 'month': '03'}

    def test_full_match_detection(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     r'\d+',
            'test_string': '12345',
        })
        assert data['is_full_match'] is True

    def test_partial_match_not_full(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     r'\d+',
            'test_string': 'abc 123',
        })
        assert data['is_full_match'] is False

    def test_match_positions_correct(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     'world',
            'test_string': 'hello world',
        })
        m = data['matches'][0]
        assert m['start'] == 6
        assert m['end'] == 11

    def test_action_logged_to_audit(self, auth_client):
        client, user = auth_client
        json_post(client, '/tools/regex-tester/', {
            'pattern':     r'\w+',
            'test_string': 'hello',
        })
        assert AuditLog.objects.filter(
            user=user, tool_slug='regex-tester'
        ).count() == 1

    def test_empty_test_string_allowed(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/regex-tester/', {
            'pattern':     r'\d+',
            'test_string': '',
        })
        assert data['success'] is True
        assert data['match_count'] == 0


# ══════════════════════════════════════════════════════════════════════════════
# Password Generator
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestPasswordGeneratorView:

    def test_generates_password_correct_length(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':      '24',
            'count':       '1',
            'use_upper':   'true',
            'use_lower':   'true',
            'use_digits':  'true',
            'use_symbols': 'true',
        })
        assert data['success'] is True
        assert len(data['passwords']) == 1
        assert len(data['passwords'][0]) == 24

    def test_generates_multiple_passwords(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':    '16',
            'count':     '5',
            'use_lower': 'true',
        })
        assert data['success'] is True
        assert len(data['passwords']) == 5

    def test_count_capped_at_20(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':    '16',
            'count':     '99',
            'use_lower': 'true',
        })
        assert data['success'] is True
        assert len(data['passwords']) <= 20

    def test_uppercase_only_contains_only_uppercase(self, auth_client):
        import string
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':      '30',
            'count':       '5',
            'use_upper':   'true',
            'use_lower':   'false',
            'use_digits':  'false',
            'use_symbols': 'false',
        })
        assert data['success'] is True
        for pwd in data['passwords']:
            assert all(c in string.ascii_uppercase for c in pwd)

    def test_no_charset_returns_error(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':      '16',
            'use_upper':   'false',
            'use_lower':   'false',
            'use_digits':  'false',
            'use_symbols': 'false',
        })
        assert data['success'] is False

    def test_length_below_minimum_rejected(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':    '4',
            'use_lower': 'true',
        })
        assert data['success'] is False

    def test_length_above_maximum_rejected(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':    '512',
            'use_lower': 'true',
        })
        assert data['success'] is False

    def test_entropy_bits_returned_and_positive(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':      '20',
            'use_upper':   'true',
            'use_lower':   'true',
            'use_digits':  'true',
            'use_symbols': 'true',
        })
        assert 'entropy_bits' in data
        assert data['entropy_bits'] > 0

    def test_charset_size_returned(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':    '16',
            'use_lower': 'true',
        })
        assert 'charset_size' in data
        assert data['charset_size'] > 0

    def test_passwords_are_unique(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':      '32',
            'count':       '10',
            'use_upper':   'true',
            'use_lower':   'true',
            'use_digits':  'true',
            'use_symbols': 'true',
        })
        passwords = data['passwords']
        assert len(set(passwords)) == len(passwords)

    def test_exclude_ambiguous_removes_chars(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/password-generator/', {
            'length':             '100',
            'count':              '5',
            'use_upper':          'true',
            'use_lower':          'true',
            'use_digits':         'true',
            'exclude_ambiguous':  'true',
            'use_symbols':        'false',
        })
        for pwd in data['passwords']:
            for ambig in ('0', 'O', 'l', '1', 'I'):
                assert ambig not in pwd

    def test_action_logged_to_audit(self, auth_client):
        client, user = auth_client
        json_post(client, '/tools/password-generator/', {
            'length':    '16',
            'use_lower': 'true',
        })
        assert AuditLog.objects.filter(
            user=user, tool_slug='password-generator'
        ).count() == 1


# ══════════════════════════════════════════════════════════════════════════════
# Toggle Favorite
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestToggleFavoriteView:

    def test_add_favorite(self, auth_client):
        client, user = auth_client
        resp, data = json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        assert data['success'] is True
        assert data['is_favorite'] is True
        user.refresh_from_db()
        assert 'regex-tester' in user.favorite_tools

    def test_remove_favorite(self, auth_client):
        client, user = auth_client
        json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        resp, data = json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        assert data['is_favorite'] is False
        user.refresh_from_db()
        assert 'regex-tester' not in user.favorite_tools

    def test_toggle_is_idempotent_add_remove_add(self, auth_client):
        client, user = auth_client
        json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        resp, data = json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        assert data['is_favorite'] is True

    def test_unknown_slug_returns_error(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/favorite/', {'slug': 'nonexistent-tool'})
        assert data['success'] is False

    def test_multiple_different_favorites(self, auth_client):
        client, user = auth_client
        json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        json_post(client, '/tools/favorite/', {'slug': 'password-generator'})
        user.refresh_from_db()
        assert len(user.favorite_tools) == 2

    def test_response_contains_slug(self, auth_client):
        client, _ = auth_client
        resp, data = json_post(client, '/tools/favorite/', {'slug': 'regex-tester'})
        assert data['slug'] == 'regex-tester'
