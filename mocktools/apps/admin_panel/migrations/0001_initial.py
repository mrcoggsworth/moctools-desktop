from django.db import migrations, models
import django.utils.timezone
import django_mongodb_backend.fields


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='AdminWidget',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=128)),
                ('widget_type', models.CharField(
                    choices=[
                        ('stat',  'Stat Card'),
                        ('table', 'Table'),
                        ('bar',   'Bar Chart'),
                        ('line',  'Line Chart'),
                        ('pie',   'Pie Chart'),
                    ],
                    default='stat',
                    max_length=16,
                )),
                ('data_source', models.CharField(
                    choices=[
                        ('total_users',        'Total Users'),
                        ('active_users',       'Active Users'),
                        ('inactive_users',     'Inactive Users'),
                        ('total_teams',        'Total Teams'),
                        ('total_roles',        'Total Roles'),
                        ('total_tool_uses',    'Total Tool Uses'),
                        ('users_by_role',      'Users by Role'),
                        ('users_by_team',      'Users by Team'),
                        ('tool_usage',         'Tool Usage Breakdown'),
                        ('recent_activity',    'Recent Activity'),
                        ('activity_over_time', 'Activity Over Time'),
                    ],
                    max_length=32,
                )),
                ('date_range', models.CharField(
                    choices=[
                        ('all',    'All Time'),
                        ('7d',     'Last 7 Days'),
                        ('30d',    'Last 30 Days'),
                        ('90d',    'Last 90 Days'),
                        ('custom', 'Custom Range'),
                    ],
                    default='all',
                    max_length=8,
                )),
                ('date_from', models.DateTimeField(blank=True, null=True)),
                ('date_to',   models.DateTimeField(blank=True, null=True)),
                ('col_size', models.CharField(
                    choices=[
                        ('3',  'Small (25%)'),
                        ('4',  'Medium (33%)'),
                        ('6',  'Half (50%)'),
                        ('8',  'Wide (67%)'),
                        ('12', 'Full Width'),
                    ],
                    default='6',
                    max_length=2,
                )),
                ('position',   models.IntegerField(default=0)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
            ],
            options={
                'db_table':  'admin_widgets',
                'app_label': 'admin_panel',
                'ordering':  ['position', 'created_at'],
            },
        ),
    ]
