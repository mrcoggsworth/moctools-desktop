"""
Custom token authentication for MockTools API.

How DRF authentication works
──────────────────────────────
When a request arrives, DRF calls authenticate() on each class in
DEFAULT_AUTHENTICATION_CLASSES.  The first one to return a (user, token)
tuple wins.  If none match, the request is treated as anonymous.

We implement the same interface as DRF's built-in TokenAuthentication
but look up tokens in our own ApiToken model rather than authtoken.Token.

The Authorization header format is identical to DRF's standard:
    Authorization: Token abc123...
"""

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import ApiToken


class ApiTokenAuthentication(BaseAuthentication):
    """
    Authenticate using the `Authorization: Token <key>` header.

    Looks up the key in the api_tokens collection and returns the
    associated user if found and active.
    """

    # Accept both "Token <key>" (standard DRF convention used by curl/scripts)
    # and "Bearer <key>" (sent automatically by Swagger UI's http/bearer scheme).
    _PREFIXES = ('Token ', 'Bearer ')

    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        raw_key = None
        for prefix in self._PREFIXES:
            if auth_header.startswith(prefix):
                raw_key = auth_header[len(prefix):].strip()
                break

        if not raw_key:
            # No recognised Authorization header → not our business.
            # Returning None tells DRF to try the next authentication class.
            return None
        if not raw_key:
            return None

        try:
            token = ApiToken.objects.select_related('user').get(key=raw_key)
        except ApiToken.DoesNotExist:
            raise AuthenticationFailed('Invalid or expired token.')

        if not token.user.is_active:
            raise AuthenticationFailed('User account is disabled.')

        # DRF expects a (user, token) tuple. The token object is stored
        # on request.auth so views can reference it if needed (e.g. for revoke).
        return (token.user, token)

    def authenticate_header(self, request):
        """
        Returned in the WWW-Authenticate header on 401 responses.
        Tells API clients what authentication scheme is expected.
        """
        return 'Bearer'
