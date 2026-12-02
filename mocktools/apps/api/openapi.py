"""
OpenAPI / drf-spectacular extensions for MockTools API.

Why this file exists
─────────────────────
drf-spectacular auto-generates the OpenAPI spec from DRF views, but it only
knows how to describe DRF's BUILT-IN authentication classes (like
TokenAuthentication and SessionAuthentication).  When we use a custom class
(ApiTokenAuthentication) it warns:

    "could not resolve authenticator — no OpenApiAuthenticationExtension registered"

The fix: subclass OpenApiAuthenticationExtension and tell spectacular:
  • which authentication class this extension describes
  • what OpenAPI security scheme it maps to

OpenAPI 3.0 security schemes
──────────────────────────────
OpenAPI has several built-in security scheme types:
  • http → basic / bearer (token in Authorization header)
  • apiKey → token in a header, cookie, or query param
  • oauth2, openIdConnect → OAuth flows

Our scheme is `http` with `bearerFormat: Token`, which matches DRF's
standard `Authorization: Token <key>` header pattern.

Once this is registered, Swagger UI will:
  1. Show a padlock icon on every protected endpoint
  2. Add an "Authorize" button at the top of the page
  3. Remember the entered token for the session and send it automatically
"""

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class ApiTokenAuthenticationExtension(OpenApiAuthenticationExtension):
    """
    Register ApiTokenAuthentication with drf-spectacular.

    `target_class` can be a dotted import path string (preferred, avoids
    circular imports) or the class itself.
    """

    target_class = 'apps.api.authentication.ApiTokenAuthentication'
    name = 'ApiTokenAuth'   # referenced in the OpenAPI spec's securitySchemes

    def get_security_definition(self, auto_schema):
        """
        Return the OpenAPI security scheme definition.

        This is what gets added to `components.securitySchemes` in the
        generated OpenAPI spec.  Swagger UI reads this and renders the
        appropriate input UI in the "Authorize" dialog.
        """
        return {
            'type': 'http',
            'scheme': 'bearer',
            'bearerFormat': 'Token',
            'description': (
                'API token authentication. '
                'Obtain a token by posting credentials to `/api/v1/auth/token/`, '
                'then include it in every request:\n\n'
                '```\nAuthorization: Token <your-token>\n```'
            ),
        }
