"""
conftest.py — pytest configuration for MockTools.
Sets up the Django test environment with django-mongodb-backend + mongomock.
"""
import django
import pytest


@pytest.fixture(scope='session')
def django_db_setup():
    """
    Override the default DB setup.
    django-mongodb-backend with mongomock handles this transparently
    via the CLIENT config in settings_test.py.
    """
    pass


@pytest.fixture(autouse=True)
def reset_db(db):
    """
    Ensure each test starts with a clean slate.
    The `db` fixture from pytest-django handles transaction rollback;
    this fixture just ensures it's always requested.
    """
    pass
