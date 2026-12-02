"""
MongoDB-compatible app config overrides for Django's built-in apps.

Why this file exists
─────────────────────
Django's built-in apps (admin, auth, contenttypes) declare:

    default_auto_field = 'django.db.models.AutoField'

at the AppConfig class level.  This OVERRIDES the project-wide
DEFAULT_AUTO_FIELD setting, which means their models end up with
AutoField primary keys even when we set DEFAULT_AUTO_FIELD to
ObjectIdAutoField.

django_mongodb_backend refuses to run migrations when any model uses
AutoField (it emits check mongodb.E001).

Fix: subclass each built-in AppConfig and set default_auto_field to
ObjectIdAutoField, then register these subclasses in INSTALLED_APPS
instead of the plain app-name strings.
"""

from django.contrib.admin.apps import AdminConfig
from django.contrib.auth.apps import AuthConfig
from django.contrib.contenttypes.apps import ContentTypesConfig


class MongoAdminConfig(AdminConfig):
    default_auto_field = 'django_mongodb_backend.fields.ObjectIdAutoField'


class MongoAuthConfig(AuthConfig):
    default_auto_field = 'django_mongodb_backend.fields.ObjectIdAutoField'


class MongoContentTypesConfig(ContentTypesConfig):
    default_auto_field = 'django_mongodb_backend.fields.ObjectIdAutoField'
