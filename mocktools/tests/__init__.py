"""
MockTools — Test Suite
======================
Tests run against an in-memory MongoDB via mongomock — no live database needed.

Stack: pytest + pytest-django + mongomock + django-mongodb-backend

Run locally:
    pip install -r requirements-dev.txt
    pytest tests/ -v
"""
