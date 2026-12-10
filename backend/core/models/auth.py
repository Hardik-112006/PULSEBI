from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.Model):
    """Role definition for backend-enforced RBAC."""

    ADMIN = 'ADMIN'
    BUSINESS_MANAGER = 'BUSINESS_MANAGER'
    DATA_ANALYST = 'DATA_ANALYST'

    ROLE_CHOICES = [
        (ADMIN, 'Admin'),
        (BUSINESS_MANAGER, 'Business Manager'),
        (DATA_ANALYST, 'Data Analyst'),
    ]

    code = models.CharField(max_length=32, choices=ROLE_CHOICES, unique=True, db_index=True)
    name = models.CharField(max_length=64, unique=True)
    description = models.TextField(blank=True)
    permissions = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'roles'
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class User(AbstractUser):
    """Custom platform user linked to a Role with activity tracking."""

    email = models.EmailField(unique=True, db_index=True)
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name='users',
        null=True,
        blank=True,
    )
    job_title = models.CharField(max_length=120, blank=True)
    department = models.CharField(max_length=120, blank=True)
    last_activity_at = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users'
        ordering = ['username']
        indexes = [
            models.Index(fields=['role', 'is_active'], name='idx_user_role_active'),
        ]

    def __str__(self) -> str:
        return f'{self.username} ({self.role.name if self.role else "No Role"})'


class AuditLog(models.Model):
    """Immutable audit trail for security and operational monitoring."""

    ACTION_CREATE = 'CREATE'
    ACTION_READ = 'READ'
    ACTION_UPDATE = 'UPDATE'
    ACTION_DELETE = 'DELETE'
    ACTION_LOGIN = 'LOGIN'
    ACTION_LOGOUT = 'LOGOUT'
    ACTION_UPLOAD = 'UPLOAD'
    ACTION_ETL_RUN = 'ETL_RUN'
    ACTION_ANALYTICS_RUN = 'ANALYTICS_RUN'
    ACTION_REPORT_GENERATE = 'REPORT_GENERATE'

    ACTION_CHOICES = [
        (ACTION_CREATE, 'Create'),
        (ACTION_READ, 'Read'),
        (ACTION_UPDATE, 'Update'),
        (ACTION_DELETE, 'Delete'),
        (ACTION_LOGIN, 'Login'),
        (ACTION_LOGOUT, 'Logout'),
        (ACTION_UPLOAD, 'Upload'),
        (ACTION_ETL_RUN, 'ETL Run'),
        (ACTION_ANALYTICS_RUN, 'Analytics Run'),
        (ACTION_REPORT_GENERATE, 'Report Generate'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    action = models.CharField(max_length=32, choices=ACTION_CHOICES, db_index=True)
    entity = models.CharField(max_length=100, db_index=True)
    entity_id = models.CharField(max_length=64, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp'], name='idx_audit_user_ts'),
            models.Index(fields=['entity', 'timestamp'], name='idx_audit_entity_ts'),
        ]

    def __str__(self) -> str:
        actor = self.user.username if self.user else 'system'
        return f'[{self.timestamp:%Y-%m-%d %H:%M}] {actor}: {self.action} {self.entity}'
