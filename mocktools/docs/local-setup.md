# Local Development Setup

This guide gets a new developer from a fresh clone to a running local instance.

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.11+ | 3.12 recommended |
| MongoDB | 6.0+ | Only needed for non-test runs; tests use mongomock |
| pip | latest | `pip install --upgrade pip` |

---

## 1. Clone and create a virtual environment

```bash
git clone <repo-url>
cd mocktools
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

---

## 2. Install dependencies

```bash
pip install -r requirements.txt
```

---

## 3. Create the `.env` file

Copy the template below and save it as `.env` in the project root (next to `manage.py`).
The `.env` file is gitignored and must never be committed.

```env
# ── Django core ───────────────────────────────────────────────────────────────
SECRET_KEY=change-me-to-a-long-random-string
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# ── MongoDB ───────────────────────────────────────────────────────────────────
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_DB=mocktools
MONGO_APP_USER=
MONGO_APP_PASSWORD=

# ── Encryption ────────────────────────────────────────────────────────────────
# Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
FIELD_ENCRYPTION_KEY=<paste-generated-key-here>

# ── Email (leave blank to suppress email sending in dev) ─────────────────────
SENDGRID_API_KEY=
DEFAULT_FROM_EMAIL=dev@localhost
SITE_URL=http://localhost:8000

# ── Security (False is fine for local HTTP development) ──────────────────────
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
```

**Generating a `FIELD_ENCRYPTION_KEY`:**
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
This is a base64-encoded 32-byte key. Keep it secret — losing it means encrypted fields
in the DB become unreadable.

---

## 4. Start MongoDB

If MongoDB is installed locally:
```bash
mongod --dbpath /data/db
```

If you prefer a containerised MongoDB (without the removed Docker config):
```bash
# using a manually run container
docker run -d -p 27017:27017 --name mongo mongo:6
```

---

## 5. Run migrations

```bash
python manage.py migrate
```

---

## 6. Create a superuser

```bash
python manage.py createsuperuser
```

When prompted, provide a username, email, and a password that meets the strength rules
(10+ chars, uppercase, lowercase, digit, special character).

The superuser has `role='admin'` and appears in the Admin Panel at `/admin-panel/`.

---

## 7. Run the development server

```bash
python manage.py runserver
```

Navigate to `http://localhost:8000`. Login with the superuser you just created.

---

## 8. Collect static files (if needed)

The dev server serves static files automatically when `DEBUG=True`. If you see missing
styles, run:

```bash
python manage.py collectstatic --noinput --clear
```

---

## Seeding test data

There is no automated seed script. The fastest way to get a useful local state:

1. **Log in** as the superuser.
2. Go to **Admin Panel → Teams** and create a team.
3. Go to **Admin Panel → Teams → [your team]** and grant some tools to it.
4. Go to **Admin Panel → Teams → [your team]** and create a Team Role with those tools.
5. Register a second user at `/accounts/register/`, then add them to your team via the
   admin panel or the team manager portal.
6. Assign the role to the member — they will now see those tools on their dashboard.

---

## Running without a live MongoDB (test settings)

The test suite uses `mongomock` (an in-memory MongoDB emulator). You can also use the
test settings for interactive development to avoid needing a running MongoDB instance:

```bash
DJANGO_SETTINGS_MODULE=mocktools.settings_test python manage.py runserver
```

**Limitations of test settings in dev mode:**
- Data does not persist between restarts (in-memory).
- Email is captured in memory (`django.core.mail.outbox`) rather than sent.
- `FIELD_ENCRYPTION_KEY` is set to a hardcoded test value — do not use real data.
- Password hashing uses MD5 (fast but insecure) — test accounts only.

---

## Environment variable reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | Yes | — | Django secret key. Use a long random string in production. |
| `DEBUG` | No | `False` | Enables debug pages and auto-serves static files. |
| `ALLOWED_HOSTS` | No | `localhost` | Comma-separated list of allowed hostnames. |
| `MONGO_HOST` | No | `localhost` | MongoDB host. |
| `MONGO_PORT` | No | `27017` | MongoDB port. |
| `MONGO_DB` | No | `mocktools` | MongoDB database name. |
| `MONGO_APP_USER` | No | `` | MongoDB username (blank = no auth). |
| `MONGO_APP_PASSWORD` | No | `` | MongoDB password. |
| `FIELD_ENCRYPTION_KEY` | Yes | `` | Fernet key for field-level encryption. |
| `SENDGRID_API_KEY` | No | `` | SendGrid API key. Blank = email sending silently skipped. |
| `DEFAULT_FROM_EMAIL` | No | `noreply@mocktools.dev` | Sender address for transactional email. |
| `SITE_URL` | No | `http://localhost:8000` | Base URL used in password reset emails. |
| `SESSION_COOKIE_SECURE` | No | `False` | Set `True` in any HTTPS environment. |
| `CSRF_COOKIE_SECURE` | No | `False` | Set `True` in any HTTPS environment. |

---

## Common issues

**`KeyError: FIELD_ENCRYPTION_KEY`**
The `.env` file is missing or the key is blank. Generate one and add it.

**`MongoClient connection refused`**
MongoDB is not running. Start `mongod` or a Docker container on port 27017.

**`django.db.utils.OperationalError: authentication failed`**
`MONGO_APP_USER` / `MONGO_APP_PASSWORD` are set but wrong. Clear them if your local
MongoDB has no authentication enabled.

**Static files returning 404 in development**
Make sure `DEBUG=True` and `STATICFILES_DIRS` includes the `static/` directory
(it does by default). If still broken, run `collectstatic`.

**Password reset emails not arriving in dev**
Set `SENDGRID_API_KEY` to a real key, or check `django.core.mail.outbox` in the shell
(only works with `settings_test.py`).
