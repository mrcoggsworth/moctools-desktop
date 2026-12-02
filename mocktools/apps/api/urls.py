"""
API URL routing — all paths are prefixed /api/v1/ by the root urlconf.

URL versioning strategy
────────────────────────
We use a URL prefix (/api/v1/) rather than an Accept header version
because URL versioning is the most visible and easiest to understand.
When we need to make a breaking change in the future, we add /api/v2/
alongside v1 and deprecate v1 gradually.
"""

from django.urls import path
from . import views

urlpatterns = [
    # ── Authentication ────────────────────────────────────────────────────
    # POST   → obtain a new token
    # DELETE → revoke the current token
    path('auth/token/',   views.TokenObtainView.as_view(), name='api-token-obtain'),
    path('auth/token/revoke/', views.TokenRevokeView.as_view(), name='api-token-revoke'),
    path('auth/me/',      views.CurrentUserView.as_view(),  name='api-current-user'),

    # ── Tools ─────────────────────────────────────────────────────────────
    path('tools/',                    views.ToolListView.as_view(),         name='api-tools-list'),
    path('tools/regex-tester/',       views.RegexTesterView.as_view(),      name='api-regex-tester'),
    path('tools/password-generator/', views.PasswordGeneratorView.as_view(),name='api-password-generator'),
    path('tools/hash-generator/',     views.HashGeneratorView.as_view(),    name='api-hash-generator'),
    path('tools/base64/',             views.Base64View.as_view(),           name='api-base64'),
    path('tools/jwt-decoder/',        views.JwtDecoderView.as_view(),       name='api-jwt-decoder'),
    # Generic spec endpoint — URL kwarg `tool_slug` drives access control
    path('tools/<str:tool_slug>/run/', views.SpecToolView.as_view(),        name='api-spec-tool'),
]
