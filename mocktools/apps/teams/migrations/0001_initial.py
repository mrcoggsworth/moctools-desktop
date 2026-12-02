from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
import django_mongodb_backend.fields


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('accounts', '__first__'),
    ]

    operations = [
        migrations.CreateModel(
            name='Team',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=128, unique=True)),
                ('slug', models.SlugField(max_length=128, unique=True)),
                ('description', models.CharField(blank=True, default='', max_length=512)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('created_by', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='created_teams',
                    to='accounts.user',
                )),
            ],
            options={
                'db_table': 'teams',
                'app_label': 'teams',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='TeamRole',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=128)),
                ('allowed_tools', django_mongodb_backend.fields.ArrayField(
                    models.CharField(max_length=64), blank=True, default=list
                )),
                ('team', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='roles',
                    to='teams.team',
                )),
            ],
            options={
                'db_table': 'team_roles',
                'app_label': 'teams',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='TeamMembership',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                ('is_manager', models.BooleanField(default=False)),
                ('joined_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('team', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='memberships',
                    to='teams.team',
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='team_memberships',
                    to='accounts.user',
                )),
                ('team_role', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='members',
                    to='teams.teamrole',
                )),
            ],
            options={
                'db_table': 'team_memberships',
                'app_label': 'teams',
            },
        ),
        migrations.CreateModel(
            name='TeamToolGrant',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                ('tool_slug', models.CharField(max_length=64)),
                ('team', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='tool_grants',
                    to='teams.team',
                )),
            ],
            options={
                'db_table': 'team_tool_grants',
                'app_label': 'teams',
            },
        ),
    ]
