"""
Custom DRF permission classes for MockTools API.

How DRF permissions work
─────────────────────────
When a request hits a DRF view, DRF calls has_permission() on every class
listed in the view's permission_classes.  ALL must return True for the request
to proceed.  If any returns False, DRF sends a 403 (or 401 if the user is
not yet authenticated).

We layer two classes together on every tool endpoint:

    permission_classes = [IsAuthenticated, ToolAccessPermission]

1. IsAuthenticated  — DRF built-in. Rejects anyone without a valid token.
2. ToolAccessPermission (below) — checks the authenticated user's roles
   against the tool registry, the same logic the browser UI uses.
"""

from rest_framework.permissions import BasePermission
from apps.tools.registry import get_tools_for_user


class ToolAccessPermission(BasePermission):
    """
    Grants access only if the authenticated user has the requested tool in
    their effective tool list.

    Views that use this permission must either:
      • set a class-level `tool_slug` attribute, OR
      • pass the slug via a URL keyword argument named `tool_slug`.

    If neither is present the check is skipped (view is responsible for its
    own tool-level gating in that case).
    """

    message = 'You do not have access to this tool.'

    def has_permission(self, request, view) -> bool:
        # Resolve which tool slug this request is for
        tool_slug = getattr(view, 'tool_slug', None) or view.kwargs.get('tool_slug')

        if not tool_slug:
            # No specific tool → permission is not tool-gated at this level
            return True

        # get_tools_for_user respects role overrides from the DB
        accessible_slugs = {t['slug'] for t in get_tools_for_user(request.user)}
        return tool_slug in accessible_slugs
