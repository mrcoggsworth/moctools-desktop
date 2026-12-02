# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Running Tests
```bash
pytest tests/ -v
pytest tests/test_accounts_models.py -v        # single test file
pytest tests/test_accounts_views.py::TestClass::test_name -v  # single test
```
Tests use `mongomock` — no live MongoDB required.

### Django Management
```bash
python manage.py migrate
python manage.py collectstatic --noinput --clear
python manage.py runserver
```
Use `mocktools/settings_test.py` for local testing (in-memory MongoDB via mongomock).

## Architecture

### Tech Stack
- **Django 6.0** with **MongoDB** via `django-mongodb-backend` (ObjectId PKs everywhere)
- **pytest-django** + **mongomock** for tests (no live DB needed)
- **Fernet** (cryptography lib) for field-level encryption of sensitive data
- **SendGrid** SMTP for transactional email
- **`django-ratelimit`** installed (in `requirements.txt`) — not yet applied to views; see Security Notes

### App Structure
- **apps/accounts/** — Custom `AbstractBaseUser`, role-based access, `EncryptedCharField` (custom descriptor using Fernet), audit logging, password reset, profile management. Activity log lives on the profile page (`/accounts/profile/`).
- **apps/tools/** — Tool registry (`registry.py`), tool views (regex tester, password generator, hash generator, base64, JWT decoder, CyberChef, color picker), per-user favorites. No Docker-based scan models or VPN config storage in the current codebase.
- **apps/core/** — Dashboard and landing views, context processor that injects tool list and team-manager flag into all templates.
- **apps/admin_panel/** — Admin-only user management, role CRUD, per-tool role override UI, team management.
- **apps/teams/** — Team models, manager portal (add/remove members, assign roles, grant tools, activity log, CSV export).

### Tool Registry Pattern
Tools are defined as metadata entries in `apps/tools/registry.py` (slug, name, icon, category, role restrictions). The registry drives navigation rendering (via context processor in `apps/core/context_processors.py`) and access control. Adding a new tool means adding an entry here and creating a matching view/template. Some tools are marked `stub: True` (coming soon) and show as greyed out on the dashboard.

### Encryption
Sensitive model fields use `EncryptedCharField` defined in `apps/accounts/encryption.py`. Values are transparently encrypted on save and decrypted on access via a Python descriptor. The key comes from `FIELD_ENCRYPTION_KEY` env var (Fernet key). Tests use a fixed test key defined in `settings_test.py`.

### Settings
- `mocktools/settings.py` — production settings, reads all secrets from env via `python-decouple`
- `mocktools/settings_test.py` — inherits from main, overrides DB to `mongomock://localhost`, uses MD5 password hashing for speed, captures email in memory
- `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE` are read from env (default `False`); set to `True` in any HTTPS environment via the `.env` file

### Security Notes
- `X_FRAME_OPTIONS = "SAMEORIGIN"` (intentional — allows CyberChef embedding in iframes)
- Session cookies: `SESSION_COOKIE_HTTPONLY = True`, 1-week TTL; `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE` are env-configurable (must be `True` in production)
- `django-ratelimit` is installed but not yet wired up to any view — apply `@ratelimit` to `login_view`, `register`, and `password_reset_request` before going to production
- Login `next` parameter is validated with `url_has_allowed_host_and_scheme` to prevent open redirects
- Logout is GET-accessible (no POST enforcement) — acceptable for internal tools but worth noting
- Audit log is written for every tool action; sensitive inputs (e.g. HMAC keys, plaintext) are intentionally omitted or truncated before logging
