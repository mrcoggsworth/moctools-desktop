"""
Add multi-role support:
  - New Role collection (slug, name, is_system)
  - roles ArrayField on User
  - Seed the 6 default roles
  - Copy each existing user's single role → roles list
"""
import django.db.models.deletion
from django.db import migrations, models
from django.utils import timezone
from django_mongodb_backend.fields import ObjectIdAutoField, ArrayField


# ── Data migration helpers ─────────────────────────────────────────────────────

def seed_roles_and_copy(apps, schema_editor):
    Role = apps.get_model('accounts', 'Role')
    User = apps.get_model('accounts', 'User')

    defaults = [
        ('user',  'User',   True),
        ('admin', 'Admin',  True),
        ('team1', 'Team 1', False),
        ('team2', 'Team 2', False),
        ('team3', 'Team 3', False),
        ('team4', 'Team 4', False),
    ]
    for slug, name, is_system in defaults:
        Role.objects.get_or_create(slug=slug, defaults={'name': name, 'is_system': is_system})

    for user in User.objects.all():
        existing = list(getattr(user, 'roles', None) or [])
        if not existing and user.role:
            user.roles = [user.role]
            user.save(update_fields=['roles'])


def noop(apps, schema_editor):
    pass


# ── Migration ─────────────────────────────────────────────────────────────────

class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        # 1. Create the roles collection
        migrations.CreateModel(
            name='Role',
            fields=[
                ('id', ObjectIdAutoField(primary_key=True, serialize=False)),
                ('slug', models.CharField(max_length=64, unique=True)),
                ('name', models.CharField(max_length=128)),
                ('is_system', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(default=timezone.now)),
            ],
            options={
                'db_table': 'roles',
                'ordering': ['name'],
                'app_label': 'accounts',
            },
        ),

        # 2. Add roles ArrayField to User
        migrations.AddField(
            model_name='user',
            name='roles',
            field=ArrayField(
                base_field=models.CharField(max_length=64),
                blank=True,
                default=list,
                size=None,
            ),
        ),

        # 3. Seed default roles + copy role → roles for existing users
        migrations.RunPython(seed_roles_and_copy, noop),
    ]
