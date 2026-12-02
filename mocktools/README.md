# MockTools

A full-featured internal tooling platform built with **Django 6**, **MongoDB**, and **Bootstrap 5**.

---

## Quick Start

```bash
git clone https://github.com/your-org/mocktools.git && cd mocktools
python -m venv .environ && source .environ/bin/activate  # Windows: .environ\Scripts\activate
pip install -r requirements.txt
python utils.py secret   # generates SECRET_KEY
python utils.py fernet   # generates FIELD_ENCRYPTION_KEY
cp envs/.env.dev .env    # fill in your generated keys
python manage.py migrate
python manage.py runserver 8100
# App: http://localhost:8100
```

### Create first admin user

```bash
python manage.py shell -c "
from apps.accounts.models import User
u = User(username='admin', email='admin@example.com', role='admin', roles=['admin'])
u.set_password('Admin1!StrongPass')
u.is_verified = True
u.save()
print('Created:', u.username)
"
```

---

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Tests use **mongomock** — no live MongoDB needed. All tests run in CI without external services.

| File | Coverage |
|---|---|
| test_accounts_models.py | User, AuditLog, encryption, tokens |
| test_accounts_views.py  | Register, login, logout, verify, reset |
| test_tools_views.py     | Regex tester, password gen, favorites |
| test_utils.py           | Encryption, registry, password validation |

---

## Environment Variables

Copy `envs/.env.dev` to `.env` and fill in values. Required variables:

| Variable               | Description                                      |
|------------------------|--------------------------------------------------|
| `SECRET_KEY`           | Django secret key (`python utils.py secret`)     |
| `FIELD_ENCRYPTION_KEY` | Fernet key for encrypted fields (`python utils.py fernet`) |
| `MONGO_HOST`           | MongoDB hostname (default: `localhost`)           |
| `MONGO_PORT`           | MongoDB port (default: `27017`)                  |
| `MONGO_DB`             | Database name (default: `mocktools`)             |
| `MONGO_APP_USER`       | MongoDB username (optional)                      |
| `MONGO_APP_PASSWORD`   | MongoDB password (optional)                      |
| `SENDGRID_API_KEY`     | SendGrid API key for transactional email         |
| `DEFAULT_FROM_EMAIL`   | Sender address for emails                        |
| `SITE_URL`             | Full base URL used in email links                |
| `DEBUG`                | `True` for dev, `False` for prod                 |
| `ALLOWED_HOSTS`        | Comma-separated list of allowed hostnames        |
| `SESSION_COOKIE_SECURE`| Set to `True` when behind HTTPS                  |
| `CSRF_COOKIE_SECURE`   | Set to `True` when behind HTTPS                  |

---

## CI/CD Pipeline (GitHub Actions)

```
Any branch push  →  Tests
main push        →  Tests → Build image → Deploy DEV (auto) → Deploy UAT (auto)
workflow_dispatch →  Deploy PROD (manual trigger + reviewer approval gate)
```

### GitHub Secrets to configure

Create three **Environments** in Settings → Environments: `dev`, `uat`, `production`.

Add these secrets to each environment:

| Secret                 | dev | uat | production |
|------------------------|-----|-----|------------|
| SECRET_KEY             |  ✓  |  ✓  |     ✓      |
| MONGO_ROOT_PASSWORD    |  ✓  |  ✓  |     ✓      |
| MONGO_APP_PASSWORD     |  ✓  |  ✓  |     ✓      |
| FIELD_ENCRYPTION_KEY   |  ✓  |  ✓  |     ✓      |
| SENDGRID_API_KEY       |  ✓  |  ✓  |     ✓      |
| ALLOWED_HOSTS          |     |     |     ✓      |
| DEFAULT_FROM_EMAIL     |     |     |     ✓      |
| SITE_URL               |     |     |     ✓      |
| SESSION_COOKIE_SECURE  |     |     |     ✓      |
| CSRF_COOKIE_SECURE     |     |     |     ✓      |

### Enable production approval gate
Settings → Environments → production → Required reviewers → add your GitHub username(s).

### Trigger production deploy
Actions → MockTools CI/CD → Run workflow → deploy_env: production → Run workflow

---

## Production Checklist

- [ ] All GitHub Secrets configured per environment
- [ ] `DEBUG=False` in prod
- [ ] `ALLOWED_HOSTS` set to real domain
- [ ] Unique `SECRET_KEY` and `FIELD_ENCRYPTION_KEY` per environment
- [ ] `FIELD_ENCRYPTION_KEY` backed up securely (loss = unrecoverable encrypted data)
- [ ] GitHub "production" environment has required reviewers set
- [ ] HTTPS configured (nginx or other reverse proxy)
- [ ] `SESSION_COOKIE_SECURE=True` and `CSRF_COOKIE_SECURE=True`
- [ ] MongoDB backups scheduled
- [ ] `django-ratelimit` decorators applied to `login_view`, `register`, `password_reset_request`
