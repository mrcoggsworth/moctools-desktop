#!/usr/bin/env python
"""
Utility scripts for MockTools setup.
Run these once during initial configuration.
"""

def generate_fernet_key():
    """Generate a Fernet encryption key for FIELD_ENCRYPTION_KEY."""
    from cryptography.fernet import Fernet
    key = Fernet.generate_key().decode()
    print(f"\nFERNET KEY (add to .env as FIELD_ENCRYPTION_KEY):\n{key}\n")
    return key


def generate_django_secret():
    """Generate a Django SECRET_KEY."""
    import secrets
    import string
    alphabet = string.ascii_letters + string.digits + '!@#$%^&*(-_=+)'
    key = ''.join(secrets.choice(alphabet) for _ in range(60))
    print(f"\nDJANGO SECRET_KEY (add to .env):\n{key}\n")
    return key


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: python utils.py [fernet|secret]")
        print("  fernet  — generate FIELD_ENCRYPTION_KEY")
        print("  secret  — generate Django SECRET_KEY")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == 'fernet':
        generate_fernet_key()
    elif cmd == 'secret':
        generate_django_secret()
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
