from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
import django_mongodb_backend.fields


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '__first__'),
        ('teams', '0001_initial'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
          database_operations=[],
          state_operations=[migrations.CreateModel(
            name='TeamAuditLog',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                ('actor_username', models.CharField(max_length=64)),
                ('action', models.CharField(
                    choices=[
                        ('member_added',    'Member Added'),
                        ('member_removed',  'Member Removed'),
                        ('manager_granted', 'Manager Granted'),
                        ('manager_revoked', 'Manager Revoked'),
                        ('role_assigned',   'Role Assigned'),
                        ('role_cleared',    'Role Cleared'),
                        ('role_created',    'Role Created'),
                        ('role_updated',    'Role Updated'),
                        ('role_deleted',    'Role Deleted'),
                        ('tools_updated',   'Tool Grants Updated'),
                    ],
                    max_length=32,
                )),
                ('target_username', models.CharField(blank=True, default='', max_length=64)),
                ('detail', models.CharField(blank=True, default='', max_length=512)),
                ('timestamp', models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ('actor', models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='team_audit_actions',
                    to='accounts.user',
                )),
                ('team', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='audit_logs',
                    to='teams.team',
                )),
            ],
            options={
                'db_table': 'team_audit_logs',
                'app_label': 'teams',
                'ordering': ['-timestamp'],
            },
          )]),
    ]
