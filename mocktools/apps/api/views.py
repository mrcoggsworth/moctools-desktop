"""
MockTools REST API Views

How DRF views differ from Django's regular views
──────────────────────────────────────────────────
In Django's web views you use @login_required and read request.POST.
In DRF views you subclass APIView and DRF handles:
  • Parsing the request body (JSON, form data, multipart) into request.data
  • Running authentication (TokenAuthentication checks the Authorization header)
  • Running permission checks (IsAuthenticated, ToolAccessPermission)
  • Throttling (rate limiting)
  • Serializing the response to JSON

The @extend_schema decorator is from drf-spectacular.  It annotates the view
so Swagger UI shows the correct request/response schema, descriptions, and
example values.  Without it, spectacular tries to infer everything from the
serializer classes, which usually works but @extend_schema gives us full control.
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
from datetime import datetime, timezone as dt_timezone

from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.accounts.models import AuditLog
from apps.tools.registry import get_tools_for_user
from .models import ApiToken
from .permissions import ToolAccessPermission
from .serializers import (
    Base64InputSerializer,
    Base64OutputSerializer,
    CurrentUserSerializer,
    ErrorSerializer,
    HashGeneratorInputSerializer,
    HashGeneratorOutputSerializer,
    JwtDecoderInputSerializer,
    JwtDecoderOutputSerializer,
    PasswordGeneratorInputSerializer,
    PasswordGeneratorOutputSerializer,
    RegexTesterInputSerializer,
    RegexTesterOutputSerializer,
    TokenObtainSerializer,
    TokenResponseSerializer,
    ToolSerializer,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _err(msg: str, code: int = 400) -> Response:
    """Shorthand for a consistent error response."""
    return Response({'detail': msg}, status=code)


# ── Auth Endpoints ────────────────────────────────────────────────────────────

class TokenObtainView(APIView):
    """
    Exchange username + password for an API token.

    This is the only endpoint that does NOT require an existing token —
    it's how you get one in the first place.

    Security note: tokens are stored as SHA-256 hashes in the database,
    not in plain text. The raw token is only returned once (here). If you
    lose it, delete and regenerate it.
    """

    # Override the default IsAuthenticated requirement for this endpoint only.
    # AllowAny lets unauthenticated callers reach this view.
    permission_classes = [AllowAny]
    # Unauthenticated callers still count against the 'anon' throttle bucket
    # (10 req/min) which limits brute-force attempts.

    @extend_schema(
        tags=['auth'],
        summary='Obtain API token',
        description=(
            'Exchange your username and password for a long-lived API token.\n\n'
            'Include the token in every subsequent request header:\n'
            '```\nAuthorization: Token <your-token>\n```'
        ),
        request=TokenObtainSerializer,
        responses={
            200: TokenResponseSerializer,
            401: OpenApiResponse(description='Invalid credentials.'),
        },
    )
    def post(self, request):
        serializer = TokenObtainSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(
            request,
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )
        if user is None:
            return _err('Invalid username or password.', status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return _err('This account is inactive.', status.HTTP_401_UNAUTHORIZED)

        # get_or_create_for_user returns the existing token or creates a new one.
        # Use DELETE /api/v1/auth/token/revoke/ to revoke and force re-auth.
        token = ApiToken.get_or_create_for_user(user)

        return Response(
            TokenResponseSerializer({
                'token':    token.key,
                'username': user.username,
                'email':    user.email,
            }).data,
            status=status.HTTP_200_OK,
        )


class TokenRevokeView(APIView):
    """
    Revoke (delete) the current API token.

    After this call your existing token is invalid. Call POST /api/v1/auth/token/
    again to get a fresh one. This is the API equivalent of logging out.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['auth'],
        summary='Revoke API token',
        description='Invalidates your current token. You will need to re-authenticate to get a new one.',
        responses={
            204: OpenApiResponse(description='Token revoked successfully.'),
            401: OpenApiResponse(description='Not authenticated.'),
        },
    )
    def delete(self, request):
        # request.user is populated by ApiTokenAuthentication
        ApiToken.revoke_for_user(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    """Return profile information about the currently authenticated user."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['auth'],
        summary='Current user profile',
        responses={
            200: CurrentUserSerializer,
            401: OpenApiResponse(description='Not authenticated.'),
        },
    )
    def get(self, request):
        user = request.user
        return Response(
            CurrentUserSerializer({
                'id':         str(user.pk),
                'username':   user.username,
                'email':      user.email,
                'first_name': user.first_name,
                'last_name':  user.last_name,
                'roles':      list(user.effective_roles),
            }).data
        )


# ── Tools List ────────────────────────────────────────────────────────────────

class ToolListView(APIView):
    """
    List all tools the authenticated user has access to.

    Access is determined by the user's roles and any team-based grants —
    the same logic that controls visibility in the browser dashboard.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['tools'],
        summary='List accessible tools',
        responses={200: ToolSerializer(many=True)},
    )
    def get(self, request):
        tools = get_tools_for_user(request.user)
        return Response(ToolSerializer(tools, many=True).data)


# ── Tool Endpoints ────────────────────────────────────────────────────────────
# Each tool view:
#  1. Declares `tool_slug` so ToolAccessPermission can check it automatically
#  2. Validates input with a serializer (no raw request.POST access)
#  3. Runs the tool logic (imported inline to avoid circular imports)
#  4. Records an AuditLog entry (same as the web view does)
#  5. Returns the output serializer's data

class RegexTesterView(APIView):
    """Test a regular expression pattern against an input string."""

    permission_classes = [IsAuthenticated, ToolAccessPermission]
    tool_slug = 'regex-tester'

    @extend_schema(
        tags=['tools'],
        summary='Regex Tester',
        request=RegexTesterInputSerializer,
        responses={
            200: RegexTesterOutputSerializer,
            400: OpenApiResponse(response=ErrorSerializer, description='Invalid pattern or input.'),
            403: OpenApiResponse(description='No access to this tool.'),
        },
    )
    def post(self, request):
        s = RegexTesterInputSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)

        d           = s.validated_data
        pattern     = d['pattern']
        test_string = d['test_string']
        flags_raw   = d['flags']

        flag_map  = {'i': re.IGNORECASE, 'm': re.MULTILINE, 's': re.DOTALL,
                     'x': re.VERBOSE,   'a': re.ASCII}
        flag_bits = 0
        for f in flags_raw:
            flag_bits |= flag_map.get(f.lower(), 0)

        try:
            compiled = re.compile(pattern, flag_bits)
        except re.error as exc:
            return _err(f'Invalid regex: {exc}')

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
            tool_slug=self.tool_slug,
            tool_name='Regex Tester',
            inputs={'pattern': pattern, 'flags': flags_raw,
                    'test_string': test_string[:200]},
            request=request,
        )

        return Response(RegexTesterOutputSerializer({
            'match_count':   len(matches),
            'matches':       matches,
            'is_full_match': bool(compiled.fullmatch(test_string)),
        }).data)


class PasswordGeneratorView(APIView):
    """Generate one or more cryptographically secure passwords."""

    permission_classes = [IsAuthenticated, ToolAccessPermission]
    tool_slug = 'password-generator'

    @extend_schema(
        tags=['tools'],
        summary='Password Generator',
        request=PasswordGeneratorInputSerializer,
        responses={
            200: PasswordGeneratorOutputSerializer,
            400: OpenApiResponse(response=ErrorSerializer, description='Invalid parameters.'),
            403: OpenApiResponse(description='No access to this tool.'),
        },
    )
    def post(self, request):
        s = PasswordGeneratorInputSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)

        d                 = s.validated_data
        length            = d['length']
        count             = d['count']
        use_upper         = d['use_upper']
        use_lower         = d['use_lower']
        use_digits        = d['use_digits']
        use_symbols       = d['use_symbols']
        exclude_ambiguous = d['exclude_ambiguous']

        charset        = ''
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
            return _err('Select at least one character set.')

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
            tool_slug=self.tool_slug,
            tool_name='Password Generator',
            inputs={'length': length, 'count': count,
                    'use_upper': use_upper, 'use_lower': use_lower,
                    'use_digits': use_digits, 'use_symbols': use_symbols,
                    'exclude_ambiguous': exclude_ambiguous},
            request=request,
        )

        return Response(PasswordGeneratorOutputSerializer({
            'passwords':    passwords,
            'entropy_bits': round(total_entropy, 1),
            'charset_size': len(charset),
        }).data)


class HashGeneratorView(APIView):
    """
    Compute cryptographic hashes of a text string.

    Returns MD5, SHA-1, SHA-256, SHA-512, and BLAKE2b simultaneously.
    Optionally computes all as HMAC when an `hmac_key` is provided.
    """

    permission_classes = [IsAuthenticated, ToolAccessPermission]
    tool_slug = 'hash-generator'

    _ALGOS = {
        'MD5':     hashlib.md5,
        'SHA-1':   hashlib.sha1,
        'SHA-256': hashlib.sha256,
        'SHA-512': hashlib.sha512,
        'BLAKE2b': hashlib.blake2b,
    }

    @extend_schema(
        tags=['tools'],
        summary='Hash Generator',
        description='Returns all hashes at once. Supply `hmac_key` to switch to HMAC mode.',
        request=HashGeneratorInputSerializer,
        responses={
            200: HashGeneratorOutputSerializer,
            400: OpenApiResponse(response=ErrorSerializer, description='Missing text input.'),
            403: OpenApiResponse(description='No access to this tool.'),
        },
    )
    def post(self, request):
        s = HashGeneratorInputSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)

        text     = s.validated_data['text']
        hmac_key = s.validated_data.get('hmac_key', '')

        data    = text.encode('utf-8')
        results = {}

        if hmac_key:
            key = hmac_key.encode('utf-8')
            for name, algo in self._ALGOS.items():
                if name == 'BLAKE2b':
                    results[name] = hashlib.blake2b(data, key=key[:64]).hexdigest()
                else:
                    results[name] = _hmac.new(key, data, algo).hexdigest()
        else:
            for name, algo in self._ALGOS.items():
                results[name] = algo(data).hexdigest()

        AuditLog.record(
            user=request.user,
            tool_slug=self.tool_slug,
            tool_name='Hash Generator',
            inputs={'length': len(text), 'hmac_mode': bool(hmac_key)},
            request=request,
        )

        return Response(HashGeneratorOutputSerializer({
            'hashes':    results,
            'hmac_mode': bool(hmac_key),
        }).data)


class Base64View(APIView):
    """Encode or decode a string using standard or URL-safe Base64."""

    permission_classes = [IsAuthenticated, ToolAccessPermission]
    tool_slug = 'base64'

    @extend_schema(
        tags=['tools'],
        summary='Base64 Encode / Decode',
        request=Base64InputSerializer,
        responses={
            200: Base64OutputSerializer,
            400: OpenApiResponse(response=ErrorSerializer, description='Invalid input or encoding error.'),
            403: OpenApiResponse(description='No access to this tool.'),
        },
    )
    def post(self, request):
        s = Base64InputSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)

        text    = s.validated_data['text']
        mode    = s.validated_data['mode']
        variant = s.validated_data['variant']

        try:
            if mode == 'encode':
                raw    = text.encode('utf-8')
                result = (base64.urlsafe_b64encode(raw) if variant == 'urlsafe'
                          else base64.b64encode(raw)).decode('ascii')
            else:
                padded = text.strip() + '=' * (-len(text.strip()) % 4)
                raw    = (base64.urlsafe_b64decode(padded) if variant == 'urlsafe'
                          else base64.b64decode(padded))
                result = raw.decode('utf-8')
        except Exception as exc:
            return _err(f'Encoding error: {exc}')

        AuditLog.record(
            user=request.user,
            tool_slug=self.tool_slug,
            tool_name='Base64',
            inputs={'mode': mode, 'variant': variant, 'length': len(text)},
            request=request,
        )

        return Response(Base64OutputSerializer({'result': result, 'mode': mode}).data)


class JwtDecoderView(APIView):
    """
    Decode a JWT token and inspect its header, payload, and timing claims.

    Note: this endpoint does NOT verify the JWT signature — it only decodes
    the Base64url-encoded parts. To verify a signature you need the issuer's
    public key, which MockTools does not have.
    """

    permission_classes = [IsAuthenticated, ToolAccessPermission]
    tool_slug = 'jwt-decoder'

    @extend_schema(
        tags=['tools'],
        summary='JWT Decoder',
        request=JwtDecoderInputSerializer,
        responses={
            200: JwtDecoderOutputSerializer,
            400: OpenApiResponse(response=ErrorSerializer, description='Invalid JWT format.'),
            403: OpenApiResponse(description='No access to this tool.'),
        },
    )
    def post(self, request):
        s = JwtDecoderInputSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)

        token = s.validated_data['token'].strip()
        parts = token.split('.')

        if len(parts) != 3:
            return _err('Invalid JWT: expected header.payload.signature (3 parts).')

        def _decode_part(part: str):
            padded = part + '=' * (-len(part) % 4)
            return json.loads(base64.urlsafe_b64decode(padded).decode('utf-8'))

        try:
            header = _decode_part(parts[0])
        except Exception:
            return _err('Could not decode JWT header — is it valid Base64url JSON?')

        try:
            payload = _decode_part(parts[1])
        except Exception:
            return _err('Could not decode JWT payload — is it valid Base64url JSON?')

        time_claims = {}
        for claim in ('exp', 'iat', 'nbf'):
            val = payload.get(claim)
            if isinstance(val, (int, float)):
                try:
                    dt = datetime.fromtimestamp(val, tz=dt_timezone.utc)
                    time_claims[claim] = dt.strftime('%Y-%m-%d %H:%M:%S UTC')
                except Exception:
                    pass

        is_expired = (
            isinstance(payload.get('exp'), (int, float)) and
            time.time() > payload['exp']
        )

        AuditLog.record(
            user=request.user,
            tool_slug=self.tool_slug,
            tool_name='JWT Decoder',
            inputs={'alg': header.get('alg', ''), 'has_exp': 'exp' in payload},
            request=request,
        )

        return Response(JwtDecoderOutputSerializer({
            'header':      header,
            'payload':     payload,
            'signature':   parts[2],
            'time_claims': time_claims,
            'is_expired':  is_expired,
        }).data)


# ── Generic spec-based tool endpoint ─────────────────────────────────────────

class SpecToolView(APIView):
    """
    Single REST endpoint for all spec-backed tools.
    URL kwarg `tool_slug` drives ToolAccessPermission automatically.
    """

    permission_classes = [IsAuthenticated, ToolAccessPermission]

    @extend_schema(
        tags=['tools'],
        summary='Run a spec-backed tool',
        description=(
            'Generic endpoint for tools implemented via ToolSpec.  '
            'Send field values as JSON matching the tool\'s declared inputs.  '
            'The response shape depends on the tool\'s `output_type`.'
        ),
        responses={
            200: OpenApiResponse(description='Tool result (shape varies by tool).'),
            400: OpenApiResponse(response=ErrorSerializer, description='Validation error.'),
            403: OpenApiResponse(description='No access to this tool.'),
            404: OpenApiResponse(description='Unknown tool slug.'),
        },
    )
    def post(self, request, tool_slug: str):
        from apps.tools.specs import SPEC_REGISTRY
        spec = SPEC_REGISTRY.get(tool_slug)
        if spec is None:
            return _err('Unknown tool.', status.HTTP_404_NOT_FOUND)

        try:
            validated = spec.validate(request.data)
        except ValueError as exc:
            return _err(str(exc))

        try:
            result = spec.run(**validated)
        except ValueError as exc:
            return _err(str(exc))
        except Exception as exc:
            return _err(f'Tool error: {exc}')

        AuditLog.record(
            user=request.user,
            tool_slug=tool_slug,
            tool_name=spec.name,
            inputs=spec.audit_data(validated),
            request=request,
        )

        return Response({'success': True, **result})
