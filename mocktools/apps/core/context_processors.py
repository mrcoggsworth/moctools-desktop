from apps.tools.registry import get_tools_for_user
from apps.tools.specs import SPEC_REGISTRY


def tools_context(request):
    if not request.user.is_authenticated:
        return {}

    ctx = {
        'user_tools': getattr(request, '_user_tools_cache', None) or get_tools_for_user(request.user),
        'all_specs':  list(SPEC_REGISTRY.values()),
    }

    # Determine if the user is a team manager (or admin) — used by base.html nav
    is_team_manager = False
    try:
        user_roles = getattr(request.user, 'effective_roles', [])
        if 'admin' in user_roles:
            is_team_manager = True
        else:
            from apps.teams.models import TeamMembership
            is_team_manager = TeamMembership.objects.filter(
                user=request.user, is_manager=True
            ).exists()
    except Exception:
        pass

    ctx['is_team_manager'] = is_team_manager
    return ctx
