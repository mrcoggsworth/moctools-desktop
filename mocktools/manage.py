#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mocktools.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    # django-mongodb-backend bug: get_or_create doesn't populate PK on new
    # instances, which breaks Django's create_permissions post_migrate signal
    # in two ways: (1) set() calls __hash__ on pk-less instances, and (2)
    # filter(content_type__in=ctypes) raises ValueError for pk-less instances.
    # Fix (1): patch Model.__hash__ to fall back to id() when pk is None.
    # Fix (2): replace the post_migrate signal handler with a version that
    #          silently ignores TypeError/ValueError from this bug.
    import django
    django.setup()

    import django.db.models.base as _models_base
    _orig_hash = _models_base.Model.__hash__

    def _safe_model_hash(self):
        if self.pk is None:
            return id(self)
        return _orig_hash(self)

    _models_base.Model.__hash__ = _safe_model_hash

    import functools
    from django.db.models.signals import post_migrate
    from django.contrib.auth import management as _auth_mgmt

    _orig_cp = _auth_mgmt.create_permissions

    @functools.wraps(_orig_cp)
    def _safe_create_permissions(*args, **kwargs):
        try:
            _orig_cp(*args, **kwargs)
        except (TypeError, ValueError):
            pass  # django-mongodb-backend: PK not populated after get_or_create

    _uid = 'django.contrib.auth.management.create_permissions'
    post_migrate.disconnect(dispatch_uid=_uid)
    post_migrate.connect(_safe_create_permissions, dispatch_uid=_uid)

    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
