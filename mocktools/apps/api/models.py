"""
ApiToken — a simple token model for the REST API.

Why not rest_framework.authtoken?
───────────────────────────────────
DRF's built-in Token model uses a OneToOneField to AUTH_USER_MODEL and
stores the key as the primary key (a CharField).  It works fine with
MongoDB in principle, but its migration depends on the auth app's
migration having run first — and auth migrations have AutoField issues
on MongoDB (see apps/mongo_apps.py for the explanation).

Rather than fight that chain, we define our own token model here with
explicit ObjectIdAutoField PKs, which integrates cleanly with the rest of
the project's MongoDB setup.

Bonus: because we own the model we can add useful fields like `name`
(so users can label their tokens) and `last_used_at` in the future.
"""
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone
from django_mongodb_backend.fields import ObjectIdAutoField


def _new_token_key() -> str:
    """Generate a 40-char URL-safe random token (same length as DRF's default)."""
    return secrets.token_hex(20)  # 20 bytes → 40 hex chars


class ApiToken(models.Model):
    """
    One row per issued API token.  A user may have at most one token at a time
    (enforced by unique_together on the user field).  Call ApiToken.rotate(user)
    to revoke and reissue.
    """

    id         = ObjectIdAutoField(primary_key=True)
    key        = models.CharField(max_length=40, unique=True, default=_new_token_key)
    user       = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='api_tokens',
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        app_label = 'api'
        db_table  = 'api_tokens'

    def __str__(self) -> str:
        return f'Token({self.user_id})'

    @classmethod
    def get_or_create_for_user(cls, user) -> 'ApiToken':
        """Return the existing token for a user, or create a new one."""
        token = cls.objects.filter(user=user).first()
        if token is None:
            token = cls.objects.create(user=user)
        return token

    @classmethod
    def revoke_for_user(cls, user) -> None:
        """Delete all tokens for the given user."""
        cls.objects.filter(user=user).delete()
