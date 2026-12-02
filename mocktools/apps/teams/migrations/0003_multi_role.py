from django.db import migrations, models
import django.db.models.deletion
import django_mongodb_backend.fields


class Migration(migrations.Migration):

    dependencies = [
        ('teams', '0002_teamauditlog'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
          database_operations=[],
          state_operations=[
            # Remove the single team_role FK from TeamMembership
            migrations.RemoveField(
                model_name='teammembership',
                name='team_role',
            ),
            # Create the new many-to-many junction table
            migrations.CreateModel(
                name='TeamMemberRole',
                fields=[
                    ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                    ('membership', models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='member_roles',
                        to='teams.teammembership',
                    )),
                    ('team_role', models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='member_assignments',
                        to='teams.teamrole',
                    )),
                ],
                options={
                    'db_table': 'team_member_roles',
                    'app_label': 'teams',
                },
            ),
          ]
        ),
    ]
