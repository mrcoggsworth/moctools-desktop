"""
Admin Panel — Models
AdminWidget: persisted widget configuration for the admin dashboard.
"""
from django.db import models
from django.utils import timezone
from django_mongodb_backend.fields import ObjectIdAutoField


class AdminWidget(models.Model):
    WIDGET_TYPE_CHOICES = [
        ('stat',  'Stat Card'),
        ('table', 'Table'),
        ('bar',   'Bar Chart'),
        ('line',  'Line Chart'),
        ('pie',   'Pie Chart'),
    ]
    DATA_SOURCE_CHOICES = [
        ('total_users',       'Total Users'),
        ('active_users',      'Active Users'),
        ('inactive_users',    'Inactive Users'),
        ('total_teams',       'Total Teams'),
        ('total_roles',       'Total Roles'),
        ('total_tool_uses',   'Total Tool Uses'),
        ('users_by_role',     'Users by Role'),
        ('users_by_team',     'Users by Team'),
        ('tool_usage',        'Tool Usage Breakdown'),
        ('recent_activity',   'Recent Activity'),
        ('activity_over_time','Activity Over Time'),
    ]
    DATE_RANGE_CHOICES = [
        ('all',    'All Time'),
        ('7d',     'Last 7 Days'),
        ('30d',    'Last 30 Days'),
        ('90d',    'Last 90 Days'),
        ('custom', 'Custom Range'),
    ]
    COL_SIZE_CHOICES = [
        ('3',  'Small (25%)'),
        ('4',  'Medium (33%)'),
        ('6',  'Half (50%)'),
        ('8',  'Wide (67%)'),
        ('12', 'Full Width'),
    ]

    # Stat-only data sources (single count value)
    STAT_SOURCES  = {'total_users', 'active_users', 'inactive_users',
                     'total_teams', 'total_roles', 'total_tool_uses'}
    # Breakdown sources compatible with bar/line/pie charts and tables
    CHART_SOURCES = {'users_by_role', 'users_by_team', 'tool_usage', 'activity_over_time'}
    # Table-only sources (not renderable as chart/stat)
    TABLE_SOURCES = {'recent_activity'}

    id          = ObjectIdAutoField(primary_key=True)
    title       = models.CharField(max_length=128)
    widget_type = models.CharField(max_length=16, choices=WIDGET_TYPE_CHOICES, default='stat')
    data_source = models.CharField(max_length=32, choices=DATA_SOURCE_CHOICES)
    date_range  = models.CharField(max_length=8,  choices=DATE_RANGE_CHOICES,  default='all')
    date_from   = models.DateTimeField(null=True, blank=True)
    date_to     = models.DateTimeField(null=True, blank=True)
    col_size    = models.CharField(max_length=2,  choices=COL_SIZE_CHOICES,    default='6')
    position    = models.IntegerField(default=0)
    created_at  = models.DateTimeField(default=timezone.now)

    class Meta:
        app_label = 'admin_panel'
        db_table  = 'admin_widgets'
        ordering  = ['position', 'created_at']

    def __str__(self):
        return f'<AdminWidget {self.title}>'

    @property
    def date_range_label(self):
        mapping = {'7d': 'Last 7 days', '30d': 'Last 30 days', '90d': 'Last 90 days'}
        if self.date_range == 'custom' and self.date_from and self.date_to:
            fmt = lambda d: d.strftime('%b') + ' ' + str(d.day)
            return f"{fmt(self.date_from)} – {fmt(self.date_to)}"
        return mapping.get(self.date_range, '')
