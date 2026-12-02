from django.db import models
from django_mongodb_backend.fields import ObjectIdAutoField, ArrayField


class ToolRoleConfig(models.Model):
    """Stores admin-defined role overrides for a tool. When present, replaces the registry default."""
    id    = ObjectIdAutoField(primary_key=True)
    slug  = models.CharField(max_length=64, unique=True)
    roles = ArrayField(models.CharField(max_length=16), blank=True, default=list)

    class Meta:
        app_label = 'tools'
        db_table  = 'tool_role_configs'

    def __str__(self):
        return f'<ToolRoleConfig {self.slug}: {self.roles}>'
