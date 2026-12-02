"""
MockTools — Account Models
Django 6 ORM models backed by django-mongodb-backend.

Uses Django's built-in AbstractBaseUser + PermissionsMixin so that
django.contrib.auth, sessions, admin, and @login_required all work natively.
Sensitive fields are encrypted at rest using Fernet via a custom
EncryptedCharField descriptor.
"""
import hashlib
import secrets
from datetime import datetime, timedelta

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from django_mongodb_backend.fields import ObjectIdAutoField, ArrayField

from .encryption import encrypt, decrypt


# ── Encrypted field descriptor ────────────────────────────────────────────────

class EncryptedCharField(models.CharField):
    """
    A CharField that transparently encrypts on save and decrypts on load.
    Stored as a ciphertext string in MongoDB.
    """
    def from_db_value(self, value, expression, connection):
        if not value:
            return value
        return decrypt(value)

    def to_python(self, value):
        if not value:
            return value
        # Only decrypt if it looks like a Fernet token (doesn't contain spaces)
        try:
            return decrypt(value)
        except Exception:
            return value  # already plaintext (e.g. during form validation)

    def get_prep_value(self, value):
        if not value:
            return value
        try:
            # Avoid double-encrypting
            decrypt(value)
            return value  # already encrypted
        except Exception:
            return encrypt(value)


# ── User Manager ──────────────────────────────────────────────────────────────

class UserManager(BaseUserManager):

    def create_user(self, username, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required.')
        if not username:
            raise ValueError('Username is required.')
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        if not getattr(user, 'roles', None):
            user.roles = [user.role or 'user']
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password=None, **extra_fields):
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_verified', True)
        return self.create_user(username, email, password, **extra_fields)


# ── User Model ────────────────────────────────────────────────────────────────

class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model stored as a MongoDB document.
    Primary key is MongoDB's ObjectId via ObjectIdAutoField.
    """

    id           = ObjectIdAutoField(primary_key=True)

    # Identity
    username     = models.CharField(max_length=64, unique=True)
    email        = models.EmailField(unique=True)
    first_name   = models.CharField(max_length=64, blank=True, default='')
    last_name    = models.CharField(max_length=64, blank=True, default='')

    # Role (legacy single-role — kept for DB backward compat)
    ROLE_CHOICES = [
        ('user',   'User'),
        ('admin',  'Admin'),
    ]
    role  = models.CharField(max_length=16, choices=ROLE_CHOICES, default='user')

    # Multi-role support — canonical source of truth after migration 0002
    roles = ArrayField(
        models.CharField(max_length=64),
        blank=True,
        default=list,
    )

    @property
    def effective_roles(self):
        """Active roles list. Falls back to legacy single-role field if roles is empty."""
        if self.roles:
            return list(self.roles)
        return [self.role] if self.role else ['user']

    # Status
    is_active    = models.BooleanField(default=True)
    is_staff     = models.BooleanField(default=False)   # required for admin site
    is_verified  = models.BooleanField(default=False)

    # Email verification
    verify_token = models.CharField(max_length=128, blank=True, default='')

    # Password reset
    reset_token     = models.CharField(max_length=128, blank=True, default='')
    reset_token_exp = models.DateTimeField(null=True, blank=True)

    # Appearance
    THEME_CHOICES = [
        ('ember',    'Ember'),
        ('midnight', 'Midnight'),
        ('terminal', 'Terminal'),
        ('arctic',   'Arctic'),
        ('rose',     'Rose'),
        ('dracula',  'Dracula'),
        ('abyss',    'Abyss'),
        ('sage',     'Sage'),
        ('sunset',   'Sunset'),
        ('cyberpunk', 'Cyberpunk'),
    ]
    theme = models.CharField(max_length=32, choices=THEME_CHOICES, default='ember')


    # Favorites (list of tool slugs)
    favorite_tools = ArrayField(
        models.CharField(max_length=64),
        blank=True,
        default=list,
    )

    # Timestamps
    created_at   = models.DateTimeField(default=timezone.now)
    last_login_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD  = 'username'
    REQUIRED_FIELDS = ['email']

    class Meta:
        app_label = 'accounts'
        db_table  = 'users'

    def __str__(self):
        return f'<User {self.username}>'

    # ── Password reset helpers ────────────────────────────────────────────────

    def generate_reset_token(self) -> str:
        """Generate a secure reset token, store its hash, return the raw token."""
        raw = secrets.token_urlsafe(32)
        self.reset_token = hashlib.sha256(raw.encode()).hexdigest()
        self.reset_token_exp = timezone.now() + timedelta(hours=1)
        self.save(update_fields=['reset_token', 'reset_token_exp'])
        return raw

    def verify_reset_token(self, raw_token: str) -> bool:
        hashed = hashlib.sha256(raw_token.encode()).hexdigest()
        return (
            bool(self.reset_token) and
            self.reset_token == hashed and
            self.reset_token_exp is not None and
            timezone.now() < self.reset_token_exp
        )

    def clear_reset_token(self):
        self.reset_token = ''
        self.reset_token_exp = None
        self.save(update_fields=['reset_token', 'reset_token_exp'])

    # ── Email verification helpers ────────────────────────────────────────────

    def generate_verify_token(self) -> str:
        token = secrets.token_urlsafe(32)
        self.verify_token = token
        self.save(update_fields=['verify_token'])
        return token


# ── Role ──────────────────────────────────────────────────────────────────────

class Role(models.Model):
    """Admin-managed roles. System roles (user, admin) cannot be deleted."""
    id        = ObjectIdAutoField(primary_key=True)
    slug      = models.CharField(max_length=64, unique=True)
    name      = models.CharField(max_length=128)
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        app_label = 'accounts'
        db_table  = 'roles'
        ordering  = ['name']

    def __str__(self):
        return f'<Role {self.slug}>'


# ── Audit Log ─────────────────────────────────────────────────────────────────

class AuditLog(models.Model):
    """Append-only record of every tool action a user performs."""

    id         = ObjectIdAutoField(primary_key=True)
    user       = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_logs',
    )
    username   = models.CharField(max_length=64)    # denormalised for fast display
    tool_slug  = models.CharField(max_length=64, db_index=True)
    tool_name  = models.CharField(max_length=128)
    inputs     = models.JSONField(default=dict)
    timestamp  = models.DateTimeField(default=timezone.now, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True, default='')

    class Meta:
        app_label = 'accounts'
        db_table  = 'audit_logs'
        ordering  = ['-timestamp']

    def __str__(self):
        return f'<AuditLog {self.username}:{self.tool_slug} {self.timestamp}>'

    @classmethod
    def record(cls, user, tool_slug: str, tool_name: str,
               inputs: dict, request=None):
        """Convenience factory — call at the end of every tool view."""
        ip = ua = ''
        if request:
            ip = (
                request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip()
                or request.META.get('REMOTE_ADDR', '')
                or None
            )
            ua = request.META.get('HTTP_USER_AGENT', '')[:512]
        cls.objects.create(
            user=user,
            username=getattr(user, 'username', ''),
            tool_slug=tool_slug,
            tool_name=tool_name,
            inputs=inputs,
            ip_address=ip or None,
            user_agent=ua,
        )
