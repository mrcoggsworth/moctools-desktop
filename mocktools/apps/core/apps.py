from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = 'apps.core'
    default_auto_field = 'django_mongodb_backend.fields.ObjectIdAutoField'

