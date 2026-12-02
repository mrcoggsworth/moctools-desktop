from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = 'apps.accounts'
    verbose_name = 'Accounts'
    # Required by django-mongodb-backend for ObjectIdAutoField
    default_auto_field = 'django_mongodb_backend.fields.ObjectIdAutoField'
