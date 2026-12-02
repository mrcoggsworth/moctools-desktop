"""
MockTools — Field-level Fernet encryption.

Generate a key:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

Set it in .env as FIELD_ENCRYPTION_KEY.
"""
from cryptography.fernet import Fernet
from django.conf import settings


def _get_fernet():
    key = settings.FIELD_ENCRYPTION_KEY
    if not key:
        raise ValueError("FIELD_ENCRYPTION_KEY is not set in settings.")
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt(value: str) -> str:
    """Encrypt a plaintext string. Returns a base64 Fernet token."""
    if value is None or value == '':
        return value
    f = _get_fernet()
    return f.encrypt(str(value).encode()).decode()


def decrypt(token: str) -> str:
    """Decrypt a Fernet token. Returns original plaintext."""
    if token is None or token == '':
        return token
    f = _get_fernet()
    return f.decrypt(token.encode()).decode()
