# Architecture Overview

MockTools is a Django 6.0 application backed by MongoDB. This document explains how the
five Django apps relate to each other, how a typical request flows through the system,
and where the key cross-cutting concerns (auth, access control, audit logging) are
enforced.

---

## App map

```
mocktools/               ← project root (settings, urls, wsgi)
apps/
  accounts/              ← users, roles, sessions, encryption, audit log
  core/                  ← landing page, dashboard, context processor
  tools/                 ← tool registry, tool views, favorites
  teams/                 ← team management, roles, tool grants, activity log
  admin_panel/           ← admin-only user/role/team management UI
templates/               ← all HTML (one sub-directory per app)
static/                  ← JS, CSS
tests/                   ← pytest suite (mongomock, no live DB)
```

### apps/accounts

The foundation. Owns the custom `User` model (extends `AbstractBaseUser`), the `Role`
model, and the `AuditLog` model.

Key points:
- `User.role` is the legacy single-role field. `User.roles` (an `ArrayField`) is the
  canonical multi-role list. `User.effective_roles` property merges both for backward
  compatibility.
- `EncryptedCharField` transparently Fernet-encrypts values on write and decrypts on
  read. The key comes from the `FIELD_ENCRYPTION_KEY` env var.
- `AuditLog.record()` is the single call-site for writing tool usage events. Every tool
  view must call it.
- Password reset uses a SHA-256 hash stored in the DB; the raw token is only ever in the
  email link. It expires in 1 hour.

### apps/core

Minimal. Contains:
- The index redirect (`/` → dashboard or login).
- The `dashboard` view — the main tool grid.
- `context_processors.tools_context` — injected into every template response. It calls
  `get_tools_for_user()` and resolves the `is_team_manager` flag. On dashboard requests
  the result is cached on `request._user_tools_cache` to avoid a double DB round-trip.

### apps/tools

- **`registry.py`** — the single source of truth for tool metadata (slug, name, icon,
  category, color). Import `TOOLS` to iterate all tools, `get_tool(slug)` to look one up.
- **`views.py`** (or `views/` sub-package as it grows) — one function per tool. All
  POST-only, all decorated with `@csrf_protect @login_required @require_http_methods`.
- **`models.py`** — contains `ToolRoleConfig` for per-tool role overrides (admin panel
  feature). Not used in the main access-control path.

### apps/teams

The team system has five models (see `apps/teams/models.py`):

```
Team
 └─ TeamMembership (user ↔ team, is_manager flag)
     └─ TeamMemberRole (membership ↔ TeamRole)  ← many-to-many
 └─ TeamRole (name, allowed_tools list)
 └─ TeamToolGrant (team ↔ tool_slug)
 └─ TeamAuditLog (management event log)
```

See [teams-access-control.md](teams-access-control.md) for a full walkthrough of how
tool access is resolved.

The views are split into two access levels:
- **Manager portal** (`/teams/`) — accessible to anyone with `is_manager=True` in any
  `TeamMembership`, or admins.
- **Admin-side team management** (`/admin-panel/teams/`) — admin only, same data but
  with broader mutation powers.

### apps/admin_panel

Admin-only views behind the `admin_required` decorator (checks `effective_roles`
contains `'admin'`). Provides:
- User list, user detail, role/status mutation
- Global audit log viewer
- Tool access matrix (per-tool role overrides via `ToolRoleConfig`)
- Team list + detail management

---

## Request lifecycle

A typical authenticated tool request (`POST /tools/hash-generator/`) goes through:

```
Browser
  │
  ▼
Django MIDDLEWARE stack
  ├─ SecurityMiddleware        (HTTPS redirect, HSTS in prod)
  ├─ SessionMiddleware         (loads session from MongoDB)
  ├─ CsrfViewMiddleware        (validates CSRF token)
  ├─ AuthenticationMiddleware  (attaches request.user from session)
  └─ XFrameOptionsMiddleware   (adds X-Frame-Options: SAMEORIGIN)
  │
  ▼
URL router  (mocktools/urls.py → apps/tools/urls.py)
  │
  ▼
View decorators (innermost → outermost evaluation order)
  ├─ @require_http_methods(["POST"])   → 405 if not POST
  ├─ @login_required                  → 302 to /accounts/login/ if anonymous
  └─ @csrf_protect                    → 403 if CSRF token missing/wrong
  │
  ▼
View function
  ├─ Reads + validates POST data
  ├─ Performs the tool logic
  ├─ Calls AuditLog.record(...)
  └─ Returns JsonResponse
  │
  ▼
Django response → Browser
```

For page views (GET) the flow is similar; `render()` triggers the template engine
which calls `tools_context` (the context processor) to populate `user_tools` and
`is_team_manager` for the nav/sidebar.

---

## Authentication & session

- Sessions stored in MongoDB via `SESSION_ENGINE = 'django.contrib.sessions.backends.db'`.
- `AUTH_USER_MODEL = 'accounts.User'` — Django's built-in `authenticate()`, `login()`,
  `logout()` all work natively.
- Login supports both username and email as identifiers (email lookup happens before
  `authenticate()` is called).
- `@login_required` redirects to `LOGIN_URL = '/accounts/login/'`.
- Logout requires a POST request (CSRF-protected form in the sidebar) to prevent
  logout CSRF attacks.

---

## Access control layers

There are three levels of access control, enforced independently:

| Level | Enforced by | Protects |
|-------|------------|---------|
| Authentication | `@login_required` decorator | All tool and dashboard views |
| Role (admin) | `admin_required` decorator in `apps/admin_panel/views.py` | Admin panel |
| Team + role (tool access) | `get_tools_for_user()` in `registry.py` | Which tools appear on the dashboard |

`get_tools_for_user()` does **not** enforce access on the view level — it only controls
visibility on the dashboard. Tool views themselves only check `@login_required`. This is
intentional: tool URLs are not secret, and the tools themselves contain no sensitive
data. If you add a tool that handles sensitive operations, add an explicit team-membership
check inside the view.

---

## Audit logging

Every tool execution must write an `AuditLog` entry:

```python
AuditLog.record(
    user=request.user,
    tool_slug='my-tool',   # must match registry slug exactly
    tool_name='My Tool',   # must match registry name exactly
    inputs={...},          # metadata only — never raw sensitive values
    request=request,       # used to extract IP + User-Agent
)
```

Logs are visible in:
- **User profile** (`/accounts/profile/`) — the user's own history
- **Team activity log** (`/teams/<slug>/activity/`) — all members of the team
- **Admin audit log** (`/admin-panel/audit/`) — global, all users

---

## Template structure

All templates extend `templates/base.html`. Key blocks:

| Block | Purpose |
|-------|---------|
| `title` | `<title>` tag |
| `extra_css` | Per-page `<style>` blocks |
| `content` | Main page body |
| `extra_js` | Per-page `<script>` blocks at end of body |
| `nav_dashboard` / `nav_teams` / `nav_admin` | Sets `active` class on nav links |
| `auth_content` | Used by login/register pages (unauthenticated layout) |

Tool modals are `{% include %}`d directly in `base.html` so they are available on every
authenticated page (dashboard, profile, command palette). Stub tools use the shared
`templates/tools/modal_stub.html` with context variables.

---

## Static files

```
static/
  css/
    style.css          ← all application styles (CSS custom properties for theming)
  js/
    tools.js           ← dashboard pagination, search, filter, favorites
    command_palette.js ← Ctrl+K / Cmd+K command palette
    toast.js           ← TFToast notification system
```

JavaScript is vanilla (no build step, no bundler). New tool logic lives in the modal's
own `<script>` tag — see [adding-a-tool.md](adding-a-tool.md).

---

## Database

MongoDB collections map 1:1 to Django models via `db_table` in each model's `Meta`:

| Collection | Model |
|-----------|-------|
| `users` | `accounts.User` |
| `roles` | `accounts.Role` |
| `audit_logs` | `accounts.AuditLog` |
| `teams` | `teams.Team` |
| `team_memberships` | `teams.TeamMembership` |
| `team_member_roles` | `teams.TeamMemberRole` |
| `team_roles` | `teams.TeamRole` |
| `team_tool_grants` | `teams.TeamToolGrant` |
| `team_audit_logs` | `teams.TeamAuditLog` |

All primary keys are MongoDB `ObjectId` via `ObjectIdAutoField`. Foreign keys store
ObjectId references. The `django_mongodb_backend` package handles the ORM translation.

Migrations live in each app's `migrations/` directory. `SeparateDatabaseAndState` is
used where MongoDB collections already exist and the migration only needs to update
Django's internal state.
