"""
MockTools — Tool Views
All endpoints return JSON, invoked via fetch() from the dashboard.
Uses Django's built-in @login_required decorator.
"""
import base64
import hashlib
import hmac as _hmac
import json
import math
import re
import secrets
import string
import time
from datetime import datetime, timezone

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect

from apps.accounts.models import AuditLog
from .registry import get_tool
from .specs import SPEC_REGISTRY


def _json_error(msg: str, status: int = 400) -> JsonResponse:
    return JsonResponse({'success': False, 'error': msg}, status=status)


# ── Generic spec dispatcher ───────────────────────────────────────────────────

@csrf_protect
@login_required
@require_http_methods(["POST"])
def run_spec_tool(request, slug: str) -> JsonResponse:
    spec = SPEC_REGISTRY.get(slug)
    if spec is None:
        return _json_error('Unknown tool.', 404)

    try:
        validated = spec.validate(request.POST)
    except ValueError as exc:
        return _json_error(str(exc))

    try:
        result = spec.run(**validated)
    except ValueError as exc:
        return _json_error(str(exc))
    except Exception as exc:
        return _json_error(f'Tool error: {exc}')

    AuditLog.record(
        user=request.user,
        tool_slug=slug,
        tool_name=spec.name,
        inputs=spec.audit_data(validated),
        request=request,
    )

    return JsonResponse({'success': True, **result})


# ── Regex Tester ──────────────────────────────────────────────────────────────

@csrf_protect
@login_required
@require_http_methods(["POST"])
def regex_tester(request):
    pattern     = request.POST.get('pattern', '')
    test_string = request.POST.get('test_string', '')
    flags_raw   = request.POST.getlist('flags')

    if not pattern:
        return _json_error('Pattern is required.')

    flag_map = {'i': re.IGNORECASE, 'm': re.MULTILINE, 's': re.DOTALL,
                'x': re.VERBOSE,   'a': re.ASCII}
    flag_bits = 0
    for f in flags_raw:
        flag_bits |= flag_map.get(f.lower(), 0)

    try:
        compiled = re.compile(pattern, flag_bits)
    except re.error as exc:
        return _json_error(f'Invalid regex: {exc}')

    matches = []
    for m in compiled.finditer(test_string):
        matches.append({
            'match':  m.group(0),
            'start':  m.start(),
            'end':    m.end(),
            'groups': list(m.groups()),
            'named':  m.groupdict(),
        })

    AuditLog.record(
        user=request.user,
        tool_slug='regex-tester',
        tool_name='Regex Tester',
        inputs={'pattern': pattern, 'flags': flags_raw,
                'test_string': test_string[:200]},
        request=request,
    )

    return JsonResponse({
        'success':       True,
        'match_count':   len(matches),
        'matches':       matches,
        'is_full_match': bool(compiled.fullmatch(test_string)),
    })


# ── Password Generator ────────────────────────────────────────────────────────

@csrf_protect
@login_required
@require_http_methods(["POST"])
def password_generator(request):
    try:
        length = int(request.POST.get('length', 16))
    except ValueError:
        return _json_error('Length must be an integer.')

    if not (8 <= length <= 256):
        return _json_error('Length must be between 8 and 256.')

    use_upper         = request.POST.get('use_upper',         'true') == 'true'
    use_lower         = request.POST.get('use_lower',         'true') == 'true'
    use_digits        = request.POST.get('use_digits',        'true') == 'true'
    use_symbols       = request.POST.get('use_symbols',       'true') == 'true'
    exclude_ambiguous = request.POST.get('exclude_ambiguous', 'false') == 'true'
    count = min(int(request.POST.get('count', 1)), 20)

    charset = ''
    required_chars = []

    if use_upper:
        pool = string.ascii_uppercase
        if exclude_ambiguous:
            pool = pool.translate(str.maketrans('', '', 'IO'))
        charset += pool
        required_chars.append(secrets.choice(pool))

    if use_lower:
        pool = string.ascii_lowercase
        if exclude_ambiguous:
            pool = pool.translate(str.maketrans('', '', 'ilo'))
        charset += pool
        required_chars.append(secrets.choice(pool))

    if use_digits:
        pool = string.digits
        if exclude_ambiguous:
            pool = pool.translate(str.maketrans('', '', '01'))
        charset += pool
        required_chars.append(secrets.choice(pool))

    if use_symbols:
        pool = '!@#$%^&*()-_=+[]{}|;:,.<>?'
        charset += pool
        required_chars.append(secrets.choice(pool))

    if not charset:
        return _json_error('Select at least one character set.')

    entropy_per_char = math.log2(len(charset))
    total_entropy    = entropy_per_char * length

    def _generate_one() -> str:
        remaining = length - len(required_chars)
        pwd_chars = required_chars[:] + [secrets.choice(charset) for _ in range(remaining)]
        for i in range(len(pwd_chars) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            pwd_chars[i], pwd_chars[j] = pwd_chars[j], pwd_chars[i]
        return ''.join(pwd_chars)

    passwords = [_generate_one() for _ in range(count)]

    AuditLog.record(
        user=request.user,
        tool_slug='password-generator',
        tool_name='Password Generator',
        inputs={'length': length, 'count': count,
                'use_upper': use_upper, 'use_lower': use_lower,
                'use_digits': use_digits, 'use_symbols': use_symbols,
                'exclude_ambiguous': exclude_ambiguous},
        request=request,
    )

    return JsonResponse({
        'success':      True,
        'passwords':    passwords,
        'entropy_bits': round(total_entropy, 1),
        'charset_size': len(charset),
    })


# ── Hash Generator ────────────────────────────────────────────────────────────

_HASH_ALGOS = {
    'MD5':     hashlib.md5,
    'SHA-1':   hashlib.sha1,
    'SHA-256': hashlib.sha256,
    'SHA-512': hashlib.sha512,
    'BLAKE2b': hashlib.blake2b,
}


@csrf_protect
@login_required
@require_http_methods(["POST"])
def hash_generator(request):
    text     = request.POST.get('text', '')
    hmac_key = request.POST.get('hmac_key', '').strip()

    if not text:
        return _json_error('Input text is required.')

    data    = text.encode('utf-8')
    results = {}

    if hmac_key:
        key = hmac_key.encode('utf-8')
        for name, algo in _HASH_ALGOS.items():
            if name == 'BLAKE2b':
                results[name] = hashlib.blake2b(data, key=key[:64]).hexdigest()
            else:
                results[name] = _hmac.new(key, data, algo).hexdigest()
    else:
        for name, algo in _HASH_ALGOS.items():
            results[name] = algo(data).hexdigest()

    AuditLog.record(
        user=request.user,
        tool_slug='hash-generator',
        tool_name='Hash Generator',
        inputs={'length': len(text), 'hmac_mode': bool(hmac_key)},
        request=request,
    )

    return JsonResponse({'success': True, 'hashes': results, 'hmac_mode': bool(hmac_key)})


# ── Base64 ─────────────────────────────────────────────────────────────────────

@csrf_protect
@login_required
@require_http_methods(["POST"])
def base64_tool(request):
    text    = request.POST.get('text', '')
    mode    = request.POST.get('mode', 'encode')     # encode | decode
    variant = request.POST.get('variant', 'standard') # standard | urlsafe

    if not text:
        return _json_error('Input is required.')

    try:
        if mode == 'encode':
            raw = text.encode('utf-8')
            result = (base64.urlsafe_b64encode(raw) if variant == 'urlsafe'
                      else base64.b64encode(raw)).decode('ascii')
        else:
            padded = text.strip() + '=' * (-len(text.strip()) % 4)
            raw = (base64.urlsafe_b64decode(padded) if variant == 'urlsafe'
                   else base64.b64decode(padded))
            result = raw.decode('utf-8')
    except Exception as exc:
        return _json_error(f'Error: {exc}')

    AuditLog.record(
        user=request.user,
        tool_slug='base64',
        tool_name='Base64',
        inputs={'mode': mode, 'variant': variant, 'length': len(text)},
        request=request,
    )

    return JsonResponse({'success': True, 'result': result, 'mode': mode})


# ── JWT Decoder ────────────────────────────────────────────────────────────────

def _decode_jwt_part(part: str):
    padded = part + '=' * (-len(part) % 4)
    return json.loads(base64.urlsafe_b64decode(padded).decode('utf-8'))


@csrf_protect
@login_required
@require_http_methods(["POST"])
def jwt_decoder(request):
    token = request.POST.get('token', '').strip()

    if not token:
        return _json_error('JWT token is required.')

    parts = token.split('.')
    if len(parts) != 3:
        return _json_error('Invalid JWT: expected header.payload.signature (3 parts).')

    try:
        header = _decode_jwt_part(parts[0])
    except Exception:
        return _json_error('Could not decode JWT header — is it valid Base64url JSON?')

    try:
        payload = _decode_jwt_part(parts[1])
    except Exception:
        return _json_error('Could not decode JWT payload — is it valid Base64url JSON?')

    time_claims = {}
    for claim in ('exp', 'iat', 'nbf'):
        val = payload.get(claim)
        if isinstance(val, (int, float)):
            try:
                dt = datetime.fromtimestamp(val, tz=timezone.utc)
                time_claims[claim] = dt.strftime('%Y-%m-%d %H:%M:%S UTC')
            except Exception:
                pass

    is_expired = isinstance(payload.get('exp'), (int, float)) and time.time() > payload['exp']

    AuditLog.record(
        user=request.user,
        tool_slug='jwt-decoder',
        tool_name='JWT Decoder',
        inputs={'alg': header.get('alg', ''), 'has_exp': 'exp' in payload},
        request=request,
    )

    return JsonResponse({
        'success':     True,
        'header':      header,
        'payload':     payload,
        'signature':   parts[2],
        'time_claims': time_claims,
        'is_expired':  is_expired,
    })


# ── CyberChef ─────────────────────────────────────────────────────────────────

@csrf_protect
@login_required
@require_http_methods(["GET", "POST"])
def cyberchef(request):
    if request.method == 'POST':
        AuditLog.record(
            user=request.user,
            tool_slug='cyberchef',
            tool_name='CyberChef',
            inputs={},
            request=request,
        )
        return JsonResponse({'success': True})
    return render(request, 'tools/cyberchef.html')


# ── Toggle Favorite ───────────────────────────────────────────────────────────

@csrf_protect
@login_required
@require_http_methods(["POST"])
def toggle_favorite(request):
    slug = request.POST.get('slug', '')
    if not get_tool(slug):
        return _json_error('Unknown tool.', 404)

    user = request.user
    favs = list(user.favorite_tools or [])
    if slug in favs:
        favs.remove(slug)
        is_favorite = False
    else:
        favs.append(slug)
        is_favorite = True

    user.favorite_tools = favs
    user.save(update_fields=['favorite_tools'])
    return JsonResponse({'success': True, 'is_favorite': is_favorite, 'slug': slug})
