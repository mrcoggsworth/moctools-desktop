"""
Admin Panel — Views
Only accessible to users with role='admin'.
"""
import re
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import render, get_object_or_404
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

from apps.accounts.models import User, AuditLog, Role
from apps.tools.registry import TOOLS, get_tool
from apps.tools.models import ToolRoleConfig
from apps.teams.models import Team, TeamMembership, TeamRole, TeamToolGrant


# ── Access guard ──────────────────────────────────────────────────────────────

def admin_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if 'admin' not in request.user.effective_roles:
            return HttpResponseForbidden(
                '<h2 style="font-family:sans-serif;padding:40px">403 — Admin access required.</h2>'
            )
        return view_func(request, *args, **kwargs)
    return _wrapped


def _json_error(msg, status=400):
    return JsonResponse({'success': False, 'error': msg}, status=status)


def _all_roles():
    """Return all Role objects ordered by name."""
    return list(Role.objects.order_by('name'))


def _role_user_counts():
    """Count users per role slug across all users' roles lists."""
    all_users = list(User.objects.values('roles', 'role'))
    counts = {}
    for u in all_users:
        user_roles = u.get('roles') or ([u['role']] if u.get('role') else [])
        for r in user_roles:
            counts[r] = counts.get(r, 0) + 1
    return counts


# ── Dashboard ─────────────────────────────────────────────────────────────────

@admin_required
def dashboard(request):
    all_users = list(User.objects.values('roles', 'role', 'is_active', 'is_verified'))

    role_counts    = _role_user_counts()
    active_count   = sum(1 for u in all_users if u['is_active'])
    inactive_count = len(all_users) - active_count

    recent_logs = list(AuditLog.objects.order_by('-timestamp')[:15])
    all_roles   = _all_roles()

    teams = list(Team.objects.order_by('name'))
    if teams:
        counts_qs = (
            TeamMembership.objects
            .filter(team_id__in=[t.id for t in teams])
            .values('team_id')
            .annotate(n=Count('id'))
        )
        counts_map = {row['team_id']: row['n'] for row in counts_qs}
    else:
        counts_map = {}
    team_member_counts = [
        {'name': t.name, 'slug': t.slug, 'count': counts_map.get(t.id, 0)}
        for t in teams
    ]

    return render(request, 'admin_panel/dashboard.html', {
        'total_users':        len(all_users),
        'role_counts':        role_counts,
        'role_choices':       [(r.slug, r.name) for r in all_roles],
        'active_count':       active_count,
        'inactive_count':     inactive_count,
        'recent_logs':        recent_logs,
        'team_member_counts': team_member_counts,
    })


# ── User list ─────────────────────────────────────────────────────────────────

@admin_required
def user_list(request):
    q      = request.GET.get('q', '').strip()
    role   = request.GET.get('role', '').strip()
    status = request.GET.get('status', '').strip()

    users = User.objects.order_by('-created_at')

    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q))
    if role:
        users = users.filter(roles__contains=[role])
    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)

    return render(request, 'admin_panel/users.html', {
        'users':         users[:200],
        'q':             q,
        'role_filter':   role,
        'status_filter': status,
        'all_roles':     _all_roles(),
    })


# ── User detail ───────────────────────────────────────────────────────────────

@admin_required
def user_detail(request, username):
    target      = get_object_or_404(User, username=username)
    recent_logs = AuditLog.objects.filter(user=target).order_by('-timestamp')[:30]

    return render(request, 'admin_panel/user_detail.html', {
        'target':      target,
        'recent_logs': recent_logs,
        'all_roles':   _all_roles(),
    })


# ── Set roles (AJAX POST) ─────────────────────────────────────────────────────

@csrf_protect
@admin_required
@require_http_methods(["POST"])
def set_roles(request, username):
    target = get_object_or_404(User, username=username)

    if target.pk == request.user.pk:
        return _json_error('You cannot change your own roles.')

    valid_slugs = set(Role.objects.values_list('slug', flat=True))
    new_roles   = [r for r in request.POST.getlist('roles') if r in valid_slugs]

    target.roles = new_roles
    target.save(update_fields=['roles'])
    return JsonResponse({'success': True, 'roles': new_roles})


# ── Set role (legacy single-role — kept for backward compat) ─────────────────

@csrf_protect
@admin_required
@require_http_methods(["POST"])
def set_role(request, username):
    target   = get_object_or_404(User, username=username)
    new_role = request.POST.get('role', '').strip()

    valid_slugs = set(Role.objects.values_list('slug', flat=True))
    if new_role not in valid_slugs:
        return _json_error(f'Invalid role: {new_role}')
    if target.pk == request.user.pk:
        return _json_error('You cannot change your own role.')

    target.role  = new_role
    target.roles = [new_role]
    target.save(update_fields=['role', 'roles'])
    return JsonResponse({'success': True, 'role': new_role})


# ── Toggle active (AJAX POST) ─────────────────────────────────────────────────

@csrf_protect
@admin_required
@require_http_methods(["POST"])
def toggle_active(request, username):
    target = get_object_or_404(User, username=username)

    if target.pk == request.user.pk:
        return _json_error('You cannot deactivate your own account.')

    target.is_active = not target.is_active
    target.save(update_fields=['is_active'])
    return JsonResponse({'success': True, 'is_active': target.is_active})


# ── Toggle verified (AJAX POST) ───────────────────────────────────────────────

@csrf_protect
@admin_required
@require_http_methods(["POST"])
def toggle_verified(request, username):
    target = get_object_or_404(User, username=username)
    target.is_verified = not target.is_verified
    target.save(update_fields=['is_verified'])
    return JsonResponse({'success': True, 'is_verified': target.is_verified})


# ── Audit log viewer ──────────────────────────────────────────────────────────

@admin_required
def audit_log(request):
    q            = request.GET.get('q', '').strip()
    tool_filters = [t for t in request.GET.getlist('tool') if t]

    logs = AuditLog.objects.order_by('-timestamp')

    if q:
        logs = logs.filter(username__icontains=q)
    if tool_filters:
        logs = logs.filter(tool_slug__in=tool_filters)

    all_slugs = sorted(set(
        AuditLog.objects.values_list('tool_slug', flat=True)
    ))

    return render(request, 'admin_panel/audit_log.html', {
        'logs':         logs[:500],
        'q':            q,
        'tool_filters': tool_filters,
        'tool_slugs':   all_slugs,
    })


# ── Tool access matrix ────────────────────────────────────────────────────────

@admin_required
def tool_access(request):
    all_roles = _all_roles()
    overrides = {c.slug: c.roles for c in ToolRoleConfig.objects.all()}
    tools_data = []
    for t in TOOLS:
        override = overrides.get(t['slug'])
        tools_data.append({
            'slug':            t['slug'],
            'name':            t['name'],
            'icon':            t['icon'],
            'color':           t['color'],
            'category':        t['category'],
            'stub':            t.get('stub', False),
            'default_roles':   t.get('roles', []),
            'effective_roles': override if override is not None else t.get('roles', []),
            'is_override':     override is not None,
        })

    return render(request, 'admin_panel/tool_access.html', {
        'tools':     tools_data,
        'all_roles': all_roles,
    })


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def set_tool_roles(request, slug):
    tool = get_tool(slug)
    if not tool:
        return _json_error('Unknown tool.')

    action = request.POST.get('action', 'save')

    if action == 'reset':
        ToolRoleConfig.objects.filter(slug=slug).delete()
        return JsonResponse({'success': True, 'roles': tool.get('roles', []), 'is_override': False})

    valid_roles = set(Role.objects.values_list('slug', flat=True))
    roles = [r for r in request.POST.getlist('roles') if r in valid_roles]
    ToolRoleConfig.objects.update_or_create(slug=slug, defaults={'roles': roles})
    return JsonResponse({'success': True, 'roles': roles, 'is_override': True})


# ── Role management CRUD ──────────────────────────────────────────────────────

@admin_required
def role_list(request):
    all_roles   = _all_roles()
    user_counts = _role_user_counts()
    for role in all_roles:
        role.user_count = user_counts.get(role.slug, 0)
    return render(request, 'admin_panel/roles.html', {'all_roles': all_roles})


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def role_save(request):
    action = request.POST.get('action', 'create')
    slug   = request.POST.get('slug', '').strip().lower()
    name   = request.POST.get('name', '').strip()

    if not name:
        return _json_error('Name is required.')

    if action == 'create':
        if not slug:
            return _json_error('Slug is required.')
        if not re.match(r'^[a-z0-9][a-z0-9-]*$', slug):
            return _json_error('Slug must be lowercase letters, numbers, and hyphens only.')
        if Role.objects.filter(slug=slug).exists():
            return _json_error(f'A role with slug "{slug}" already exists.')
        Role.objects.create(slug=slug, name=name)
        return JsonResponse({'success': True, 'slug': slug, 'name': name, 'is_system': False})

    elif action == 'update':
        if not slug:
            return _json_error('Slug is required.')
        role = get_object_or_404(Role, slug=slug)
        role.name = name
        role.save(update_fields=['name'])
        return JsonResponse({'success': True, 'slug': slug, 'name': name})

    return _json_error('Unknown action.')


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def role_delete(request, slug):
    role = get_object_or_404(Role, slug=slug)
    if role.is_system:
        return _json_error('System roles cannot be deleted.')
    role.delete()
    return JsonResponse({'success': True})


# ── Team management ────────────────────────────────────────────────────────────

@admin_required
def team_list(request):
    if request.method == 'POST':
        # AJAX create
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        if not name:
            return _json_error('Team name is required.')
        base_slug = slugify(name)
        if not base_slug:
            return _json_error('Could not generate a valid slug from that name.')
        # Ensure slug uniqueness
        candidate = base_slug
        counter = 1
        while Team.objects.filter(slug=candidate).exists():
            candidate = f'{base_slug}-{counter}'
            counter += 1
        if Team.objects.filter(name=name).exists():
            return _json_error(f'A team named "{name}" already exists.')
        team = Team.objects.create(
            name=name, slug=candidate, description=description,
            created_by=request.user
        )
        return JsonResponse({
            'success': True,
            'id': str(team.pk),
            'name': team.name,
            'slug': team.slug,
            'description': team.description,
            'member_count': 0,
        })

    teams = list(Team.objects.all())
    if teams:
        counts_qs = (
            TeamMembership.objects
            .filter(team_id__in=[t.id for t in teams])
            .values('team_id')
            .annotate(n=Count('id'))
        )
        counts_map = {row['team_id']: row['n'] for row in counts_qs}
        for team in teams:
            team.member_count = counts_map.get(team.id, 0)
    else:
        for team in teams:
            team.member_count = 0
    return render(request, 'admin_panel/teams.html', {'teams': teams})


@admin_required
def team_detail(request, slug):
    team = get_object_or_404(Team, slug=slug)
    memberships = list(
        TeamMembership.objects.filter(team=team).select_related('user')
    )
    tool_grants = list(TeamToolGrant.objects.filter(team=team))
    granted_slugs = {g.tool_slug for g in tool_grants}
    team_roles = list(TeamRole.objects.filter(team=team))
    return render(request, 'admin_panel/team_detail.html', {
        'team':          team,
        'memberships':   memberships,
        'tool_grants':   tool_grants,
        'granted_slugs': granted_slugs,
        'team_roles':    team_roles,
        'all_tools':     TOOLS,
    })


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def team_member_add(request, slug):
    team = get_object_or_404(Team, slug=slug)
    username = request.POST.get('username', '').strip()
    is_manager = request.POST.get('is_manager', 'false').strip().lower() in ('true', '1', 'yes')

    if not username:
        return _json_error('Username is required.')

    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return _json_error(f'User "{username}" not found.')

    if TeamMembership.objects.filter(team=team, user=user).exists():
        return _json_error(f'"{username}" is already a member of this team.')

    TeamMembership.objects.create(team=team, user=user, is_manager=is_manager)
    return JsonResponse({
        'success': True,
        'username': user.username,
        'email': user.email,
        'is_manager': is_manager,
    })


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def team_member_remove(request, slug):
    team = get_object_or_404(Team, slug=slug)
    username = request.POST.get('username', '').strip()
    if not username:
        return _json_error('Username is required.')

    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return _json_error(f'User "{username}" not found.')

    try:
        membership = TeamMembership.objects.get(team=team, user=user)
    except TeamMembership.DoesNotExist:
        return _json_error(f'"{username}" is not a member of this team.')

    membership.delete()
    return JsonResponse({'success': True, 'username': username})


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def team_member_set_manager(request, slug):
    team = get_object_or_404(Team, slug=slug)
    username = request.POST.get('username', '').strip()
    is_manager = request.POST.get('is_manager', 'false').strip().lower() in ('true', '1', 'yes')

    if not username:
        return _json_error('Username is required.')

    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return _json_error(f'User "{username}" not found.')

    try:
        membership = TeamMembership.objects.get(team=team, user=user)
    except TeamMembership.DoesNotExist:
        return _json_error(f'"{username}" is not a member of this team.')

    membership.is_manager = is_manager
    membership.save(update_fields=['is_manager'])
    return JsonResponse({'success': True, 'username': username, 'is_manager': is_manager})


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def team_grant_tools(request, slug):
    team = get_object_or_404(Team, slug=slug)
    tool_slugs = request.POST.getlist('tool_slugs')

    # Validate slugs against registry
    valid_slugs = {t['slug'] for t in TOOLS}
    tool_slugs = [s for s in tool_slugs if s in valid_slugs]

    # Replace all existing grants
    TeamToolGrant.objects.filter(team=team).delete()
    for ts in tool_slugs:
        TeamToolGrant.objects.create(team=team, tool_slug=ts)

    # Prune TeamRole.allowed_tools entries that are no longer granted
    new_granted = set(tool_slugs)
    for team_role in TeamRole.objects.filter(team=team):
        pruned = [t for t in team_role.allowed_tools if t in new_granted]
        if pruned != list(team_role.allowed_tools):
            team_role.allowed_tools = pruned
            team_role.save(update_fields=['allowed_tools'])

    return JsonResponse({'success': True, 'tool_slugs': tool_slugs})


@csrf_protect
@admin_required
@require_http_methods(["POST"])
def team_delete(request, slug):
    team = get_object_or_404(Team, slug=slug)
    team.delete()
    return JsonResponse({'success': True})
