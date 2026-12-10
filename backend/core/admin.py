from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    AIAnalytics,
    AIRecommendation,
    Alert,
    AuditLog,
    Dashboard,
    DashboardWidget,
    DataProcessingRun,
    Dataset,
    DataSource,
    Report,
    Role,
    User,
)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'created_at')
    search_fields = ('name', 'code')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'is_active', 'last_activity_at')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'email', 'department')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('BI Profile', {'fields': ('role', 'job_title', 'department', 'last_activity_at')}),
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'entity', 'entity_id')
    list_filter = ('action', 'entity')
    search_fields = ('user__username', 'entity', 'entity_id')
    readonly_fields = ('timestamp',)


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'source_type', 'owner', 'connection_status', 'last_synced_at')
    list_filter = ('source_type', 'connection_status')
    search_fields = ('name', 'owner__username')


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ('name', 'file_format', 'owner', 'processing_status', 'row_count', 'uploaded_at')
    list_filter = ('file_format', 'processing_status')
    search_fields = ('name', 'owner__username')


@admin.register(DataProcessingRun)
class DataProcessingRunAdmin(admin.ModelAdmin):
    list_display = ('id', 'dataset', 'status', 'rows_processed', 'rows_dropped', 'started_at')
    list_filter = ('status',)
    search_fields = ('dataset__name',)


@admin.register(Dashboard)
class DashboardAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'is_default', 'updated_at')
    list_filter = ('is_default',)
    search_fields = ('title', 'owner__username')


@admin.register(DashboardWidget)
class DashboardWidgetAdmin(admin.ModelAdmin):
    list_display = ('title', 'dashboard', 'widget_type', 'display_order')
    list_filter = ('widget_type',)
    search_fields = ('title', 'dashboard__title')


@admin.register(AIAnalytics)
class AIAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('analysis_type', 'dataset', 'model_name', 'model_version', 'executed_at')
    list_filter = ('analysis_type', 'model_name')
    search_fields = ('dataset__name', 'model_name')


@admin.register(AIRecommendation)
class AIRecommendationAdmin(admin.ModelAdmin):
    list_display = ('title', 'priority', 'status', 'analysis', 'created_at')
    list_filter = ('priority', 'status')
    search_fields = ('title', 'recommendation_text')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'report_type', 'file_format', 'owner', 'created_at')
    list_filter = ('report_type', 'file_format')
    search_fields = ('title', 'owner__username')


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('alert_type', 'severity', 'recipient', 'is_read', 'created_at')
    list_filter = ('alert_type', 'severity', 'is_read')
    search_fields = ('message', 'recipient__username')
