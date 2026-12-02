# Testing Guide

MockTools uses **pytest** + **pytest-django** + **mongomock**. No live MongoDB instance
is required — all tests run against an in-memory MongoDB emulator.

---

## Running tests

```bash
# Run the entire suite
pytest tests/ -v

# Run a single test file
pytest tests/test_accounts_models.py -v

# Run a single test class
pytest tests/test_accounts_views.py::TestLoginView -v

# Run a single test by name
pytest tests/test_accounts_views.py::TestLoginView::test_valid_login -v

# Run with stdout captured (useful for debugging print statements)
pytest tests/ -s

# Run only tests matching a keyword
pytest tests/ -k "password_reset" -v
```

---

## How mongomock works

`mongomock` is a pure-Python library that emulates a MongoDB server in memory. The test
settings (`mocktools/settings_test.py`) point the Django database at it:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django_mongodb_backend',
        'HOST': 'mongodb://localhost:27017/mocktools_test',
        'NAME': 'mocktools_test',
        'CLIENT': {
            'host': 'mongomock://localhost',   # ← in-memory, no real MongoDB
        },
    }
}
```

When `pytest-django` sees `@pytest.mark.django_db` (or `db` fixture), it wraps the
test in a transaction-like context that rolls back all writes between tests. Because
MongoDB has no real transactions, `pytest-django` achieves this by truncating the
collections after each test.

**What mongomock supports:**
- All basic CRUD operations the ORM uses
- `filter()`, `exclude()`, `order_by()`, `values()`, `values_list()`
- `annotate()` with `Count` (partially — complex aggregations may not match exactly)

**What mongomock does not support:**
- Full MongoDB aggregation pipeline operators
- Atlas Search / `$text` queries
- Index hints or explain plans

If a query works in tests but fails in production (or vice versa), the aggregation
backend is the most likely culprit. When in doubt, test against a real MongoDB.

---

## pytest configuration

`pytest.ini` (or `pyproject.toml`) sets the Django settings module:

```ini
[pytest]
DJANGO_SETTINGS_MODULE = mocktools.settings_test
```

This means every `pytest` run uses the test settings automatically. You never need to
set `DJANGO_SETTINGS_MODULE` manually when running tests.

---

## Test settings differences from production

| Setting | Production | Test |
|---------|-----------|------|
| Database | Real MongoDB | mongomock in-memory |
| Password hashing | PBKDF2 (slow, secure) | MD5 (fast, insecure) |
| Email backend | SendGrid SMTP | `locmem` (captured in `mail.outbox`) |
| `SECRET_KEY` | From env | Hardcoded test value |
| `FIELD_ENCRYPTION_KEY` | From env | Hardcoded test value |
| `DEBUG` | `False` (prod) | `True` |

---

## Writing a new test

### Basic model test

```python
import pytest
from apps.accounts.models import User

@pytest.mark.django_db
class TestMyModel:

    def test_something_is_created(self):
        user = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='Hunter2!Secret',
        )
        assert user.pk is not None
        assert user.is_active is True
```

### View test with the Django test client

```python
import pytest
from django.test import Client
from apps.accounts.models import User

@pytest.fixture
def client():
    return Client(enforce_csrf_checks=False)  # disable CSRF for tests

@pytest.fixture
def auth_client(db):
    """Returns a client already logged in as a regular user."""
    User.objects.create_user(
        username='tester', email='tester@example.com',
        password='TestPass1!secure', is_active=True,
    )
    c = Client(enforce_csrf_checks=False)
    c.login(username='tester', password='TestPass1!secure')
    return c

@pytest.mark.django_db
class TestMyView:

    def test_page_loads(self, auth_client):
        resp = auth_client.get('/dashboard/')
        assert resp.status_code == 200

    def test_unauthenticated_redirects(self, client):
        resp = client.get('/dashboard/')
        assert resp.status_code == 302
        assert '/accounts/login/' in resp['Location']
```

### Testing a tool view (POST + audit log)

```python
import pytest
from django.test import Client
from apps.accounts.models import User, AuditLog

@pytest.fixture
def auth_client(db):
    User.objects.create_user(
        username='tester', email='t@example.com',
        password='TestPass1!secure', is_active=True,
    )
    c = Client(enforce_csrf_checks=False)
    c.login(username='tester', password='TestPass1!secure')
    return c

@pytest.mark.django_db
class TestMyTool:

    def test_returns_result(self, auth_client):
        resp = auth_client.post('/tools/my-tool/', {'value': 'hello'})
        assert resp.status_code == 200
        data = resp.json()
        assert data['success'] is True
        assert data['result'] == 'HELLO'

    def test_empty_input_rejected(self, auth_client):
        resp = auth_client.post('/tools/my-tool/', {'value': ''})
        data = resp.json()
        assert data['success'] is False
        assert 'required' in data['error'].lower()

    def test_audit_log_written(self, auth_client):
        auth_client.post('/tools/my-tool/', {'value': 'hello'})
        log = AuditLog.objects.filter(tool_slug='my-tool').first()
        assert log is not None
        assert log.username == 'tester'
```

### Testing email sending

Emails sent during tests are captured in `django.core.mail.outbox`:

```python
import pytest
from django.core import mail
from django.test import Client
from apps.accounts.models import User

@pytest.mark.django_db
def test_password_reset_email_sent():
    User.objects.create_user('bob', 'bob@example.com', 'BobPass1!')
    client = Client(enforce_csrf_checks=False)
    client.post('/accounts/password-reset/', {'email': 'bob@example.com'})
    assert len(mail.outbox) == 1
    assert 'bob@example.com' in mail.outbox[0].to
    assert 'reset' in mail.outbox[0].subject.lower()
```

### Mocking external calls

Use `unittest.mock.patch` for anything that calls out to external services:

```python
from unittest.mock import patch

@pytest.mark.django_db
def test_email_failure_does_not_break_reset():
    # Even if the email send raises, the view should return success
    # (anti-enumeration: always show the success page)
    with patch('apps.accounts.views.send_password_reset_email', side_effect=Exception):
        resp = Client(enforce_csrf_checks=False).post(
            '/accounts/password-reset/', {'email': 'nobody@example.com'}
        )
    assert resp.status_code == 200
```

---

## Test file conventions

| File | What it tests |
|------|--------------|
| `tests/test_accounts_models.py` | `User`, `AuditLog` model logic, encryption, token helpers |
| `tests/test_accounts_views.py` | Register, login, logout, password reset, profile views |
| `tests/test_tools_views.py` | Tool view logic, input validation, audit log writes |
| `tests/test_utils.py` | Pure utility functions with no DB dependency |

New test files should follow the naming pattern `test_<app>_<layer>.py`.

Group related tests in a class. Classes need no inheritance — `pytest` discovers them
automatically. Use descriptive method names that read as sentences
(`test_duplicate_username_rejected`, not `test_dup`).

---

## Fixtures

Common fixtures are defined at the top of each test file. If a fixture is needed
across multiple files, add it to `tests/conftest.py` (create the file if it doesn't
exist):

```python
# tests/conftest.py
import pytest
from django.test import Client
from apps.accounts.models import User

@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        username='admin', email='admin@example.com', password='AdminPass1!'
    )

@pytest.fixture
def admin_client(admin_user):
    c = Client(enforce_csrf_checks=False)
    c.login(username='admin', password='AdminPass1!')
    return c
```

---

## Coverage

To measure test coverage:

```bash
pip install pytest-cov
pytest tests/ --cov=apps --cov-report=term-missing
```

Generate an HTML report:
```bash
pytest tests/ --cov=apps --cov-report=html
open htmlcov/index.html
```

---

## Known limitations

- **Aggregation queries** — complex `annotate()` + `values()` chains may behave
  differently under mongomock vs real MongoDB. If a test passes but the feature is
  broken in production, write an integration test against a real MongoDB instance.
- **Transactions** — MongoDB (and mongomock) does not support ACID transactions across
  collections. `TestCase` from Django uses `setUpTestData()` which relies on DB
  transactions; prefer `@pytest.mark.django_db` with the `db` fixture instead.
- **Index behaviour** — mongomock does not enforce unique indexes the same way a real
  MongoDB does in all edge cases. Uniqueness violations are generally caught, but
  timing-dependent race conditions cannot be tested this way.
