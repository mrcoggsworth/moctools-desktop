"""
MockTools — Test Settings
Uses an in-memory MongoDB via mongomock. No real DB required.
"""
from mocktools.settings import *  # noqa: F401, F403

DATABASES = {
    'default': {
        'ENGINE': 'django_mongodb_backend',
        'HOST': 'mongodb://localhost:27017/mocktools_test',
        'NAME': 'mocktools_test',
        'CLIENT': {
            'host': 'mongomock://localhost',
        },
    }
}

# Fast password hashing in tests
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

# Capture emails locally
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

SECRET_KEY = 'test-secret-key-not-for-production'
FIELD_ENCRYPTION_KEY = 'YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE='
SENDGRID_API_KEY = 'test'
DEBUG = True
