"""
Tool registry.
Access model:
  - Admins see all tools.
  - Everyone else sees only tools granted via team membership + a team role.
Add new tools here and create a matching view + template.
"""

TOOLS = [
    {
        'slug':        'regex-tester',
        'name':        'Regex Tester',
        'description': 'Test regular expressions against sample text with live match highlighting, group extraction, and flag controls.',
        'icon':        'bi-braces',
        'category':    'Developer',
        'color':       'indigo',
    },
    {
        'slug':        'password-generator',
        'name':        'Password Generator',
        'description': 'Generate cryptographically strong passwords with full control over length, character sets, and entropy score.',
        'icon':        'bi-key-fill',
        'category':    'Security',
        'color':       'emerald',
    },
    {
        'slug':        'hash-generator',
        'name':        'Hash Generator',
        'description': 'Compute MD5, SHA-1, SHA-256, SHA-512, and BLAKE2b hashes. Supports HMAC mode with a secret key.',
        'icon':        'bi-fingerprint',
        'category':    'Security',
        'color':       'indigo',
    },
    {
        'slug':        'base64',
        'name':        'Base64',
        'description': 'Encode or decode text using standard or URL-safe Base64. Handles padding automatically.',
        'icon':        'bi-file-binary-fill',
        'category':    'Security',
        'color':       'emerald',
    },
    {
        'slug':        'jwt-decoder',
        'name':        'JWT Decoder',
        'description': 'Decode and inspect JWT tokens — header, payload, and signature. Highlights expiry and time claims.',
        'icon':        'bi-shield-lock-fill',
        'category':    'Security',
        'color':       'indigo',
    },
    {
        'slug':        'cyberchef',
        'name':        'CyberChef',
        'description': 'The Cyber Swiss Army Knife — encode, decode, encrypt, decrypt, and analyse data with 300+ operations.',
        'icon':        'bi-cpu-fill',
        'category':    'Developer',
        'color':       'emerald',
    },
    # ── Stub tools (coming soon) ───────────────────────────────────────────────
    {
        'slug':        'json-formatter',
        'name':        'JSON Formatter',
        'description': 'Validate, format, and minify JSON. Highlights syntax errors and supports deep path inspection.',
        'icon':        'bi-braces-asterisk',
        'category':    'Developer',
        'color':       'indigo',
        'stub':        True,
    },
    {
        'slug':        'url-encoder',
        'name':        'URL Encoder',
        'description': 'Encode or decode URL components and query strings. Handles percent-encoding and special characters.',
        'icon':        'bi-link-45deg',
        'category':    'Developer',
        'color':       'emerald',
        'stub':        True,
    },
    {
        'slug':        'uuid-generator',
        'name':        'UUID Generator',
        'description': 'Generate UUIDs in v1, v4, and v5 formats. Bulk generation with copy-all support.',
        'icon':        'bi-upc-scan',
        'category':    'Developer',
        'color':       'indigo',
        'stub':        True,
    },
    {
        'slug':        'timestamp-converter',
        'name':        'Timestamp Converter',
        'description': 'Convert between Unix timestamps, ISO 8601, and human-readable dates across timezones.',
        'icon':        'bi-clock-fill',
        'category':    'Developer',
        'color':       'emerald',
        'stub':        True,
    },
    {
        'slug':        'diff-viewer',
        'name':        'Diff Viewer',
        'description': 'Compare two blocks of text or code side-by-side with line-level diff highlighting.',
        'icon':        'bi-file-diff-fill',
        'category':    'Developer',
        'color':       'indigo',
        'stub':        True,
    },
    {
        'slug':        'yaml-validator',
        'name':        'YAML Validator',
        'description': 'Parse and validate YAML documents. Convert to JSON and inspect nested structure.',
        'icon':        'bi-file-code-fill',
        'category':    'Developer',
        'color':       'emerald',
        'stub':        True,
    },
    {
        'slug':        'color-picker',
        'name':        'Color Picker',
        'description': 'Convert between HEX, RGB, HSL, and OKLCH. Generate palettes and check contrast ratios.',
        'icon':        'bi-palette-fill',
        'category':    'Design',
        'color':       'indigo',
    },
    {
        'slug':        'lorem-ipsum',
        'name':        'Lorem Ipsum',
        'description': 'Generate placeholder text by word, sentence, or paragraph count. Includes a Lorem Ipsum classic mode.',
        'icon':        'bi-textarea-t',
        'category':    'Design',
        'color':       'emerald',
        'stub':        True,
    },
    {
        'slug':        'qr-generator',
        'name':        'QR Code Generator',
        'description': 'Generate QR codes for URLs, text, or contact cards. Download as PNG or SVG.',
        'icon':        'bi-qr-code',
        'category':    'Utility',
        'color':       'indigo',
        'stub':        True,
    },
    {
        'slug':        'ip-lookup',
        'name':        'IP Lookup',
        'description': 'Look up geolocation, ASN, and WHOIS data for any public IP address or hostname.',
        'icon':        'bi-globe2',
        'category':    'Utility',
        'color':       'emerald',
        'stub':        True,
    },
]


def get_tools_for_user(user):
    """Return tools the given user has access to.

    Admins see all tools.
    All other users see only tools granted through team membership + a team role.
    """
    if getattr(user, 'role', None) == 'admin':
        return list(TOOLS)

    # Non-admins: build the set of slugs granted via team roles
    team_granted_slugs = set()
    try:
        from collections import defaultdict
        from apps.teams.models import TeamMembership, TeamMemberRole, TeamToolGrant
        memberships = list(TeamMembership.objects.filter(user=user))
        if memberships:
            membership_ids = [m.id for m in memberships]
            member_roles_qs = list(
                TeamMemberRole.objects.filter(membership_id__in=membership_ids)
                .select_related('team_role')
            )
            roles_by_membership = defaultdict(list)
            for mr in member_roles_qs:
                roles_by_membership[mr.membership_id].append(mr.team_role)
            for m in memberships:
                roles = roles_by_membership.get(m.id, [])
                if not roles:
                    continue  # no role assigned → no tools for this membership
                grants = set(
                    TeamToolGrant.objects.filter(team_id=m.team_id)
                    .values_list('tool_slug', flat=True)
                )
                for role in roles:
                    team_granted_slugs.update(grants & set(role.allowed_tools))
    except Exception:
        pass

    return [t for t in TOOLS if t['slug'] in team_granted_slugs]


def get_tool(slug: str) -> dict | None:
    return next((t for t in TOOLS if t['slug'] == slug), None)
