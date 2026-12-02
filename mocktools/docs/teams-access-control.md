# Teams & Access Control

This document explains the team system data model and exactly how tool access is
resolved for a given user. Read this before touching `get_tools_for_user()`, team
views, or team-related migrations.

---

## The five models

```
Team
 │
 ├─ TeamToolGrant          (admin sets which tool slugs the team can access)
 │
 └─ TeamMembership         (links a user to a team; carries is_manager flag)
     │
     └─ TeamMemberRole     (many-to-many: which TeamRoles this membership holds)
         │
         └─► TeamRole      (manager-defined sub-role; carries allowed_tools list)
```

### Team

A named group. Created by admins. Has a `slug` used in all URLs.

### TeamToolGrant

One row per tool slug the team is allowed to offer its members. Set by admins in
**Admin Panel → Teams → [team] → Tool Access**.

```python
# Example: team "alpha" can offer regex-tester and hash-generator
TeamToolGrant(team=alpha, tool_slug='regex-tester')
TeamToolGrant(team=alpha, tool_slug='hash-generator')
```

### TeamMembership

Links a `User` to a `Team`. The `is_manager` flag controls whether the user can access
the team manager portal (`/teams/`) for that team.

### TeamRole

A sub-role defined by a team manager within their team. Has an `allowed_tools` list —
a subset of the team's `TeamToolGrant` slugs.

```python
# Example: "Analyst" role within team "alpha"
TeamRole(team=alpha, name='Analyst', allowed_tools=['regex-tester'])
```

Roles are scoped to the team — a role called "Analyst" in team "alpha" has no
relationship to an "Analyst" role in team "beta".

### TeamMemberRole

The junction table between a `TeamMembership` and a `TeamRole`. A member can hold
multiple roles simultaneously.

---

## How tool access is resolved

`get_tools_for_user(user)` in `apps/tools/registry.py` is called on every dashboard
load and every authenticated page (via the context processor). Here is the logic:

```
if user.role == 'admin':
    return ALL tools

for each TeamMembership the user has:
    find all TeamMemberRoles for this membership
    if no TeamMemberRoles → skip (no roles = no tools from this team)
    for each TeamMemberRole:
        get the TeamRole → read allowed_tools
        intersect with the TeamToolGrants for this team
        add to the granted set

return tools whose slug is in the granted set
```

In plain English: **a user sees a tool only if all three conditions are met:**

1. They are a member of a team that has a `TeamToolGrant` for that tool slug.
2. They have been assigned at least one `TeamRole` in that team.
3. That `TeamRole` lists the tool slug in its `allowed_tools`.

This means:
- A new user who has just registered sees **zero tools** until step 1–3 are complete.
- A member with no roles assigned sees **zero tools** from that team.
- A member assigned a role that doesn't include a tool cannot see that tool even if
  the team has it granted.

---

## Step-by-step: granting a tool to a user

As an **admin**:

1. Go to **Admin Panel → Teams → [team name]**
2. Under **Tool Access**, enable the tool (creates a `TeamToolGrant`)
3. Go to **Team Roles** for the team, open or create a role, check the tool under
   "Allowed Tools" (updates `TeamRole.allowed_tools`)

As a **team manager**:

1. Go to **Teams → [team name]**
2. Under the **Team Roles** tab, create or edit a role and enable the tool
3. Under the **Members** tab, click the pencil icon next to a member and assign them
   the role (creates a `TeamMemberRole`)

The user will see the tool on their dashboard at their next page load.

---

## Step-by-step: revoking tool access

To remove a tool from a specific member:
- Remove the `TeamRole` assignment (edit roles via the pencil icon on the member row)

To remove a tool from all members of a team:
- Remove the `TeamToolGrant` (Admin Panel → Teams → Tool Access, uncheck the tool)
- This also automatically prunes `TeamRole.allowed_tools` for all roles in that team
  (handled in `apps/admin_panel/views.team_grant_tools`)

To remove a member entirely:
- Remove them from the team — their `TeamMembership` and all `TeamMemberRole` rows
  cascade-delete automatically

---

## Manager portal vs admin panel

The same team data is manageable from two places:

| Action | Manager Portal `/teams/` | Admin Panel `/admin-panel/teams/` |
|--------|--------------------------|-----------------------------------|
| View team members | ✓ | ✓ |
| Add / remove members | ✓ | ✓ |
| Set manager flag | ✓ | ✓ |
| Assign member roles | ✓ | ✗ |
| Create / edit team roles | ✓ | ✗ |
| Grant / revoke tools | ✗ | ✓ |
| Delete team | ✗ | ✓ |
| Create team | ✗ | ✓ |

Managers control *who has which role* within the tool grants that admins define.
Admins control *which tools a team can access at all*.

---

## Admin access

Users with `role == 'admin'` (or `'admin' in effective_roles`) bypass the team
access check entirely — they see all tools regardless of team membership. This is
checked in `get_tools_for_user()` with:

```python
if getattr(user, 'role', None) == 'admin':
    return list(TOOLS)
```

The admin panel itself uses a separate `admin_required` decorator that checks
`'admin' in request.user.effective_roles`.

---

## TeamAuditLog

Every team management action (member added/removed, role assigned, tool grants
updated, etc.) writes a `TeamAuditLog` row via `TeamAuditLog.log(team, actor, action,
...)`. This is separate from `AuditLog` (which records tool *usage*).

Both logs are visible on the Team Activity Log page (`/teams/<slug>/activity/`),
displayed in separate tabs.

---

## Common pitfalls

**User has a role but sees no tools**
The `TeamRole.allowed_tools` list is empty or the tool slug in the list doesn't match
a `TeamToolGrant` for the team. Open the role in the team manager portal and verify
the allowed tools are checked.

**Removing a tool grant orphans role entries**
When an admin removes a `TeamToolGrant`, the code in `team_grant_tools` view
automatically prunes all `TeamRole.allowed_tools` lists for that team. If you write a
migration or management command that deletes `TeamToolGrant` rows directly, you must
replicate this pruning manually.

**Tool shows on dashboard but access is denied**
The tool view itself only checks `@login_required`, not team membership. If you need
to enforce team access at the view level (e.g. for a sensitive tool), add an explicit
check inside the view function.

**`get_tools_for_user` returns stale data**
The result is cached on `request._user_tools_cache` for the lifetime of a single
request. It is never cached across requests. If you see stale data, check that you're
not reusing a request object across calls.
