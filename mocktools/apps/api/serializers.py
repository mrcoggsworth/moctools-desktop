"""
DRF Serializers for MockTools API.

What serializers do
────────────────────
A serializer is like a Django Form, but for JSON.  It:
  1. Parses and validates incoming request data
  2. Provides field-level and object-level validation
  3. Describes the schema to drf-spectacular, which generates the Swagger docs

Every API view has two serializers:
  • An *input* serializer  (e.g. RegexTesterInputSerializer)
  • An *output* serializer (e.g. RegexTesterOutputSerializer)

drf-spectacular reads these to build the "Request Body" and "Response" sections
of the Swagger UI automatically.
"""

from rest_framework import serializers


# ── Auth ──────────────────────────────────────────────────────────────────────

class TokenObtainSerializer(serializers.Serializer):
    """Credentials to exchange for an API token."""
    username = serializers.CharField(
        help_text='Your MockTools username.',
    )
    password = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'},
        help_text='Your account password.',
    )


class TokenResponseSerializer(serializers.Serializer):
    """Returned on successful authentication."""
    token = serializers.CharField(
        help_text='Bearer token — include as `Authorization: Token <token>` on every request.',
    )
    username = serializers.CharField()
    email    = serializers.EmailField()


class CurrentUserSerializer(serializers.Serializer):
    """Profile of the currently authenticated user."""
    id         = serializers.CharField()
    username   = serializers.CharField()
    email      = serializers.EmailField()
    first_name = serializers.CharField()
    last_name  = serializers.CharField()
    roles      = serializers.ListField(child=serializers.CharField())


# ── Tools List ────────────────────────────────────────────────────────────────

class ToolSerializer(serializers.Serializer):
    """Metadata about a single tool."""
    slug        = serializers.CharField()
    name        = serializers.CharField()
    description = serializers.CharField()
    category    = serializers.CharField()
    icon        = serializers.CharField()


# ── Regex Tester ──────────────────────────────────────────────────────────────

class RegexTesterInputSerializer(serializers.Serializer):
    pattern     = serializers.CharField(help_text='The regular expression pattern.')
    test_string = serializers.CharField(
        default='',
        allow_blank=True,
        help_text='The string to match the pattern against.',
    )
    flags = serializers.ListField(
        child=serializers.ChoiceField(choices=['i', 'm', 's', 'x', 'a']),
        default=list,
        help_text='Optional regex flags: i=ignorecase, m=multiline, s=dotall, x=verbose, a=ascii.',
    )


class RegexMatchSerializer(serializers.Serializer):
    match  = serializers.CharField()
    start  = serializers.IntegerField()
    end    = serializers.IntegerField()
    groups = serializers.ListField(child=serializers.CharField(allow_null=True))
    named  = serializers.DictField(child=serializers.CharField(allow_null=True))


class RegexTesterOutputSerializer(serializers.Serializer):
    match_count   = serializers.IntegerField()
    matches       = RegexMatchSerializer(many=True)
    is_full_match = serializers.BooleanField()


# ── Password Generator ────────────────────────────────────────────────────────

class PasswordGeneratorInputSerializer(serializers.Serializer):
    length = serializers.IntegerField(
        min_value=8, max_value=256, default=16,
        help_text='Password length (8–256).',
    )
    count = serializers.IntegerField(
        min_value=1, max_value=20, default=1,
        help_text='Number of passwords to generate (max 20).',
    )
    use_upper         = serializers.BooleanField(default=True,  help_text='Include uppercase letters.')
    use_lower         = serializers.BooleanField(default=True,  help_text='Include lowercase letters.')
    use_digits        = serializers.BooleanField(default=True,  help_text='Include digits.')
    use_symbols       = serializers.BooleanField(default=False, help_text='Include symbols.')
    exclude_ambiguous = serializers.BooleanField(default=False, help_text='Exclude ambiguous chars (0, O, l, I).')


class PasswordGeneratorOutputSerializer(serializers.Serializer):
    passwords    = serializers.ListField(child=serializers.CharField())
    entropy_bits = serializers.FloatField(help_text='Estimated password entropy in bits.')
    charset_size = serializers.IntegerField(help_text='Number of unique characters in the pool.')


# ── Hash Generator ────────────────────────────────────────────────────────────

class HashGeneratorInputSerializer(serializers.Serializer):
    ALGO_CHOICES = ['MD5', 'SHA-1', 'SHA-256', 'SHA-512', 'BLAKE2b']

    text     = serializers.CharField(help_text='The text to hash.')
    hmac_key = serializers.CharField(
        required=False, default='', allow_blank=True,
        help_text='Optional HMAC key. When provided, all hashes are computed as HMAC.',
    )


class HashGeneratorOutputSerializer(serializers.Serializer):
    hashes    = serializers.DictField(
        child=serializers.CharField(),
        help_text='Map of algorithm name → hex digest.',
    )
    hmac_mode = serializers.BooleanField(help_text='True when an HMAC key was supplied.')


# ── Base64 ────────────────────────────────────────────────────────────────────

class Base64InputSerializer(serializers.Serializer):
    text = serializers.CharField(help_text='The text to encode or decode.')
    mode = serializers.ChoiceField(
        choices=['encode', 'decode'], default='encode',
        help_text='`encode` converts plain text → Base64; `decode` reverses it.',
    )
    variant = serializers.ChoiceField(
        choices=['standard', 'urlsafe'], default='standard',
        help_text='`standard` uses +/ padding; `urlsafe` uses -_ (safe in URLs).',
    )


class Base64OutputSerializer(serializers.Serializer):
    result = serializers.CharField(help_text='The encoded or decoded result.')
    mode   = serializers.CharField()


# ── JWT Decoder ───────────────────────────────────────────────────────────────

class JwtDecoderInputSerializer(serializers.Serializer):
    token = serializers.CharField(
        help_text='A JWT in the standard header.payload.signature format.',
    )


class JwtDecoderOutputSerializer(serializers.Serializer):
    header      = serializers.DictField(help_text='Decoded JWT header (algorithm, type, etc.).')
    payload     = serializers.DictField(help_text='Decoded JWT payload (claims).')
    signature   = serializers.CharField(help_text='Raw Base64url-encoded signature (not verified).')
    time_claims = serializers.DictField(
        child=serializers.CharField(),
        help_text='Human-readable timestamps for exp, iat, nbf claims (if present).',
    )
    is_expired  = serializers.BooleanField(help_text='True if the `exp` claim is in the past.')


# ── Generic error response (used by drf-spectacular @extend_schema) ───────────

class ErrorSerializer(serializers.Serializer):
    detail = serializers.CharField(help_text='Human-readable error message.')
