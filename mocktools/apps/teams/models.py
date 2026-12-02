from django.db import models
from django.utils import timezone
from django_mongodb_backend.fields import ObjectIdAutoField, ArrayField


class Team(models.Model):
    id          = ObjectIdAutoField(primary_key=True)
    name        = models.CharField(max_length=128, unique=True)
    slug        = models.SlugField(max_length=128, unique=True)
    description = models.CharField(max_length=512, blank=True, default='')
    created_at  = models.DateTimeField(default=timezone.now)
    created_by  = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='created_teams'
    )

    class Meta:
        app_label = 'teams'
        db_table  = 'teams'
        ordering  = ['name']

    def __str__(self):
        return f'<Team {self.slug}>'


class TeamRole(models.Model):
    """Manager-defined sub-role within a team. Restricts which team-granted tools are visible."""
    id            = ObjectIdAutoField(primary_key=True)
    team          = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='roles')
    name          = models.CharField(max_length=128)
    allowed_tools = ArrayField(models.CharField(max_length=64), blank=True, default=list)

    class Meta:
        app_label = 'teams'
        db_table  = 'team_roles'
        ordering  = ['name']

    def __str__(self):
        return f'<TeamRole {self.team_id}:{self.name}>'


class TeamMembership(models.Model):
    """Links a user to a team with an optional manager flag.
    Roles are stored in TeamMemberRole (many-to-many)."""
    id         = ObjectIdAutoField(primary_key=True)
    team       = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='memberships')
    user       = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='team_memberships'
    )
    is_manager = models.BooleanField(default=False)
    joined_at  = models.DateTimeField(default=timezone.now)

    class Meta:
        app_label = 'teams'
        db_table  = 'team_memberships'

    def __str__(self):
        return f'<TeamMembership {self.user_id}@{self.team_id}>'


class TeamMemberRole(models.Model):
    """Many-to-many: a team member can hold multiple team roles."""
    id         = ObjectIdAutoField(primary_key=True)
    membership = models.ForeignKey(
        TeamMembership, on_delete=models.CASCADE, related_name='member_roles'
    )
    team_role  = models.ForeignKey(
        TeamRole, on_delete=models.CASCADE, related_name='member_assignments'
    )

    class Meta:
        app_label = 'teams'
        db_table  = 'team_member_roles'

    def __str__(self):
        return f'<TeamMemberRole {self.membership_id}:{self.team_role_id}>'


class TeamToolGrant(models.Model):
    """Admin-defined: which tool slugs a team can access."""
    id        = ObjectIdAutoField(primary_key=True)
    team      = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='tool_grants')
    tool_slug = models.CharField(max_length=64)

    class Meta:
        app_label = 'teams'
        db_table  = 'team_tool_grants'

    def __str__(self):
        return f'<TeamToolGrant {self.team_id}:{self.tool_slug}>'


class TeamAuditLog(models.Model):
    """Append-only record of team management actions performed by managers/admins."""

    ACTION_CHOICES = [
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
    ]

    id              = ObjectIdAutoField(primary_key=True)
    team            = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='audit_logs')
    actor           = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, related_name='team_audit_actions'
    )
    actor_username  = models.CharField(max_length=64)
    action          = models.CharField(max_length=32, choices=ACTION_CHOICES)
    target_username = models.CharField(max_length=64, blank=True, default='')
    detail          = models.CharField(max_length=512, blank=True, default='')
    timestamp       = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        app_label = 'teams'
        db_table  = 'team_audit_logs'
        ordering  = ['-timestamp']

    def __str__(self):
        return f'<TeamAuditLog {self.team_id}:{self.action} by {self.actor_username}>'

    @classmethod
    def log(cls, team, actor, action, target_username='', detail=''):
        cls.objects.create(
            team=team,
            actor=actor,
            actor_username=getattr(actor, 'username', ''),
            action=action,
            target_username=target_username,
            detail=detail,
        )
