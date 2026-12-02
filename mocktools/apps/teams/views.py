"""
Teams — Manager Portal Views
Accessible to users who are team managers (is_manager=True in a TeamMembership)
or admins.
"""
import csv
import json
from collections import defaultdict
from datetime import timedelta
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

from apps.accounts.models import AuditLog, User
from apps.tools.registry import TOOLS
from .models import Team, TeamAuditLog, TeamMembership, TeamMemberRole, TeamRole, TeamToolGrant


# ── Access guards ──────────────────────────────────────────────────────────────

def _is_admin(user):
    return 'admin' in user.effective_roles


def _is_any_manager(user):
    """True if the user manages at least one team, or is an admin."""
    if _is_admin(user):
        return True
    return TeamMembership.objects.filter(user=user, is_manager=True).exists()


def _is_team_manager(user, team):
    """True if the user manages the given team, or is an admin."""
    if _is_admin(user):
        return True
    return TeamMembership.objects.filter(user=user, team=team, is_manager=True).exists()


def manager_required(view_func):
    """Decorator: requires the user to manage at least one team (or be admin)."""
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not _is_any_manager(request.user):
            return HttpResponseForbidden(
                '<h2 style="font-family:sans-serif;padding:40px">403 — Team manager access required.</h2>'
            )
        return view_func(request, *args, **kwargs)
    return _wrapped


def team_manager_required(view_func):
    """Decorator: requires the user to manage the specific team identified by slug kwarg."""
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        slug = kwargs.get('slug')
        team = get_object_or_404(Team, slug=slug)
        if not _is_team_manager(request.user, team):
            return HttpResponseForbidden(
                '<h2 style="font-family:sans-serif;padding:40px">403 — You do not manage this team.</h2>'
            )
        request._team = team
        return view_func(request, *args, **kwargs)
    return _wrapped


def _json_error(msg, status=400):
    return JsonResponse({'success': False, 'error': msg}, status=status)


# ── My Teams ───────────────────────────────────────────────────────────────────

@manager_required
def my_teams(request):
    if _is_admin(request.user):
        teams = list(Team.objects.all())
    else:
        managed_ids = TeamMembership.objects.filter(
            user=request.user, is_manager=True
        ).values_list('team_id', flat=True)
        teams = list(Team.objects.filter(id__in=list(managed_ids)))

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

    return render(request, 'teams/my_teams.html', {'teams': teams})


# ── Manage Team ────────────────────────────────────────────────────────────────

@team_manager_required
def manage_team(request, slug):
    team = request._team
    memberships = list(
        TeamMembership.objects.filter(team=team).select_related('user')
    )
    team_roles  = list(TeamRole.objects.filter(team=team))
    granted_slugs = set(
        TeamToolGrant.objects.filter(team=team).values_list('tool_slug', flat=True)
    )
    all_users = list(User.objects.order_by('username').values('username', 'email'))

    # Attach per-membership roles (for multi-role display)
    if memberships:
        membership_ids = [m.id for m in memberships]
        member_role_qs = (
            TeamMemberRole.objects.filter(membership_id__in=membership_ids)
            .select_related('team_role')
        )
        roles_by_mid = defaultdict(list)
        for mr in member_role_qs:
            roles_by_mid[mr.membership_id].append(mr.team_role)
        for m in memberships:
            m.assigned_roles = roles_by_mid.get(m.id, [])
    else:
        for m in memberships:
            m.assigned_roles = []

    # JSON map of username -> [{id, name}, ...] for JS
    member_roles_map = {
        m.user.username: [{'id': str(r.pk), 'name': r.name} for r in m.assigned_roles]
        for m in memberships
    }

    # Members-by-role breakdown for display
    role_member_counts = []
    for tr in team_roles:
        count = sum(1 for m in memberships if any(r.pk == tr.pk for r in m.assigned_roles))
        role_member_counts.append({'name': tr.name, 'count': count})
    no_role_count = sum(1 for m in memberships if not m.assigned_roles)

    # ── Metrics ──────────────────────────────────────────────────────────────
    member_user_ids = [m.user_id for m in memberships]
    manager_count   = sum(1 for m in memberships if m.is_manager)
    seven_days_ago  = timezone.now() - timedelta(days=7)

    # Top tools used by team members in last 7 days
    try:
        recent_usage = list(
            AuditLog.objects
            .filter(user_id__in=member_user_ids, timestamp__gte=seven_days_ago)
            .values('tool_slug', 'tool_name')
            .annotate(use_count=Count('tool_slug'))
            .order_by('-use_count')[:5]
        )
    except Exception:
        recent_usage = []

    # Distinct active members in last 7 days
    try:
        active_member_count = (
            AuditLog.objects
            .filter(user_id__in=member_user_ids, timestamp__gte=seven_days_ago)
            .values('user_id')
            .distinct()
            .count()
        )
    except Exception:
        active_member_count = 0

    # Last 5 management actions
    recent_logs = list(TeamAuditLog.objects.filter(team=team)[:5])

    return render(request, 'teams/team_detail.html', {
        'team':                  team,
        'memberships':           memberships,
        'team_roles':            team_roles,
        'granted_slugs':         granted_slugs,
        'all_tools':             TOOLS,
        'all_users':             all_users,
        'member_roles_map_json': json.dumps(member_roles_map),
        'role_member_counts':    role_member_counts,
        'no_role_count':         no_role_count,
        # metrics
        'member_count':          len(memberships),
        'manager_count':         manager_count,
        'granted_tool_count':    len(granted_slugs),
        'role_count':            len(team_roles),
        'recent_usage':          recent_usage,
        'active_member_count':   active_member_count,
        'recent_logs':           recent_logs,
    })


# ── Activity Log ───────────────────────────────────────────────────────────────

@team_manager_required
def activity_log(request, slug):
    team  = request._team
    query          = request.GET.get('q', '').strip()
    action_filters = [a for a in request.GET.getlist('action') if a]

    mgmt_qs = TeamAuditLog.objects.filter(team=team)
    if query:
        from django.db.models import Q
        mgmt_qs = mgmt_qs.filter(
            Q(actor_username__icontains=query) | Q(target_username__icontains=query)
        )
    if action_filters:
        mgmt_qs = mgmt_qs.filter(action__in=action_filters)
    mgmt_logs = list(mgmt_qs[:500])

    member_user_ids = list(
        TeamMembership.objects.filter(team=team).values_list('user_id', flat=True)
    )
    tool_qs = AuditLog.objects.filter(user_id__in=member_user_ids)
    if query:
        tool_qs = tool_qs.filter(username__icontains=query)
    tool_logs = list(tool_qs[:500])

    return render(request, 'teams/team_activity_log.html', {
        'team':           team,
        'mgmt_logs':      mgmt_logs,
        'tool_logs':      tool_logs,
        'query':          query,
        'action_filters': action_filters,
        'action_choices': TeamAuditLog.ACTION_CHOICES,
    })


# ── Export Activity Log ────────────────────────────────────────────────────────

@team_manager_required
def export_activity_log(request, slug):
    team        = request._team
    export_type = request.GET.get('type', 'management')

    response = HttpResponse(content_type='text/csv')

    if export_type == 'tool_usage':
        response['Content-Disposition'] = (
            f'attachment; filename="{team.slug}_tool_usage.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(['Timestamp (UTC)', 'Member', 'Tool', 'IP Address'])
        member_user_ids = list(
            TeamMembership.objects.filter(team=team).values_list('user_id', flat=True)
        )
        for entry in AuditLog.objects.filter(user_id__in=member_user_ids)[:2000]:
            writer.writerow([
                entry.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                entry.username,
                entry.tool_name,
                entry.ip_address or '',
            ])
    else:
        response['Content-Disposition'] = (
            f'attachment; filename="{team.slug}_management_log.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(['Timestamp (UTC)', 'Actor', 'Action', 'Target', 'Detail'])
        for entry in TeamAuditLog.objects.filter(team=team)[:2000]:
            writer.writerow([
                entry.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                entry.actor_username,
                entry.get_action_display(),
                entry.target_username,
                entry.detail,
            ])

    return response


# ── Add Member ─────────────────────────────────────────────────────────────────

@csrf_protect
@team_manager_required
@require_http_methods(["POST"])
def portal_add_member(request, slug):
    team     = request._team
    username = request.POST.get('username', '').strip()
    if not username:
        return _json_error('Username is required.')

    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return _json_error(f'User "{username}" not found.')

    if TeamMembership.objects.filter(team=team, user=user).exists():
        return _json_error(f'"{username}" is already a member of this team.')

    TeamMembership.objects.create(team=team, user=user, is_manager=False)
    TeamAuditLog.log(team, request.user, 'member_added', target_username=username)
    return JsonResponse({
        'success':    True,
        'username':   user.username,
        'email':      user.email,
        'is_manager': False,
    })


# ── Remove Member ──────────────────────────────────────────────────────────────

@csrf_protect
@team_manager_required
@require_http_methods(["POST"])
def portal_remove_member(request, slug):
    team     = request._team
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

    if membership.is_manager:
        if TeamMembership.objects.filter(team=team, is_manager=True).count() <= 1:
            return _json_error('Cannot remove the last manager of this team.')

    membership.delete()
    TeamAuditLog.log(team, request.user, 'member_removed', target_username=username)
    return JsonResponse({'success': True, 'username': username})


# ── Set Manager Status ─────────────────────────────────────────────────────────

@csrf_protect
@team_manager_required
@require_http_methods(["POST"])
def portal_set_manager(request, slug):
    team            = request._team
    username        = request.POST.get('username', '').strip()
    is_manager_str  = request.POST.get('is_manager', 'false').strip().lower()
    is_manager      = is_manager_str in ('true', '1', 'yes')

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

    if not is_manager and membership.is_manager:
        if TeamMembership.objects.filter(team=team, is_manager=True).count() <= 1:
            return _json_error('Cannot demote the last manager of this team.')

    membership.is_manager = is_manager
    membership.save(update_fields=['is_manager'])
    action = 'manager_granted' if is_manager else 'manager_revoked'
    TeamAuditLog.log(team, request.user, action, target_username=username)
    return JsonResponse({'success': True, 'username': username, 'is_manager': is_manager})


# ── Set Member Roles (multi-role) ──────────────────────────────────────────────

@csrf_protect
@team_manager_required
@require_http_methods(["POST"])
def portal_set_member_roles(request, slug):
    team     = request._team
    username = request.POST.get('username', '').strip()
    role_ids = request.POST.getlist('role_ids')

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

    # Validate role IDs belong to this team
    valid_roles = list(TeamRole.objects.filter(id__in=role_ids, team=team)) if role_ids else []

    # Replace all existing role assignments for this membership
    TeamMemberRole.objects.filter(membership=membership).delete()
    for role in valid_roles:
        TeamMemberRole.objects.create(membership=membership, team_role=role)

    if valid_roles:
        TeamAuditLog.log(team, request.user, 'role_assigned',
                         target_username=username,
                         detail='Roles: ' + ', '.join(r.name for r in valid_roles))
    else:
        TeamAuditLog.log(team, request.user, 'role_cleared', target_username=username)

    return JsonResponse({
        'success':  True,
        'username': username,
        'roles':    [{'id': str(r.pk), 'name': r.name} for r in valid_roles],
    })


# ── Role Save (create or update) ───────────────────────────────────────────────

@csrf_protect
@team_manager_required
@require_http_methods(["POST"])
def portal_role_save(request, slug):
    team          = request._team
    role_id       = request.POST.get('role_id', '').strip()
    name          = request.POST.get('name', '').strip()
    allowed_tools = request.POST.getlist('allowed_tools')

    if not name:
        return _json_error('Role name is required.')

    granted_slugs = set(
        TeamToolGrant.objects.filter(team=team).values_list('tool_slug', flat=True)
    )
    allowed_tools = [s for s in allowed_tools if s in granted_slugs]

    if role_id:
        try:
            team_role = TeamRole.objects.get(id=role_id, team=team)
        except TeamRole.DoesNotExist:
            return _json_error('Team role not found.')
        team_role.name          = name
        team_role.allowed_tools = allowed_tools
        team_role.save(update_fields=['name', 'allowed_tools'])
        TeamAuditLog.log(team, request.user, 'role_updated', detail=f'Role: {name}')
    else:
        team_role = TeamRole.objects.create(
            team=team, name=name, allowed_tools=allowed_tools
        )
        TeamAuditLog.log(team, request.user, 'role_created', detail=f'Role: {name}')

    return JsonResponse({
        'success':       True,
        'role_id':       str(team_role.pk),
        'name':          team_role.name,
        'allowed_tools': team_role.allowed_tools,
    })


# ── Role Delete ────────────────────────────────────────────────────────────────

@csrf_protect
@team_manager_required
@require_http_methods(["POST"])
def portal_role_delete(request, slug, role_id):
    team = request._team
    try:
        team_role = TeamRole.objects.get(id=role_id, team=team)
    except TeamRole.DoesNotExist:
        return _json_error('Team role not found.')

    role_name = team_role.name
    team_role.delete()  # cascades to TeamMemberRole via FK
    TeamAuditLog.log(team, request.user, 'role_deleted', detail=f'Role: {role_name}')
    return JsonResponse({'success': True, 'role_id': role_id})
