from django.apps import AppConfig


class ApiConfig(AppConfig):
    name = 'apps.api'
    label = 'api'
    verbose_name = 'REST API'

    def ready(self):
        # Register drf-spectacular extension so the Swagger UI knows how to
        # describe our custom ApiTokenAuthentication scheme.
        import apps.api.openapi  # noqa: F401
