from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .data import Dataset


class Dashboard(models.Model):
    """User-owned BI dashboard containing interactive analytical widgets."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='dashboards',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'dashboards'
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'title'], name='uq_dashboard_owner_title'),
        ]

    def __str__(self) -> str:
        return f'{self.title} ({self.owner.username})'


class DashboardWidget(models.Model):
    """Configurable visualization or KPI card belonging to a Dashboard."""

    TYPE_KPI_CARD = 'KPI_CARD'
    TYPE_LINE_CHART = 'LINE_CHART'
    TYPE_BAR_CHART = 'BAR_CHART'
    TYPE_PIE_CHART = 'PIE_CHART'
    TYPE_AREA_CHART = 'AREA_CHART'
    TYPE_SCATTER_PLOT = 'SCATTER_PLOT'
    TYPE_TABLE = 'TABLE'
    TYPE_FORECAST_CHART = 'FORECAST_CHART'

    WIDGET_TYPE_CHOICES = [
        (TYPE_KPI_CARD, 'KPI Card'),
        (TYPE_LINE_CHART, 'Line Chart'),
        (TYPE_BAR_CHART, 'Bar Chart'),
        (TYPE_PIE_CHART, 'Pie Chart'),
        (TYPE_AREA_CHART, 'Area Chart'),
        (TYPE_SCATTER_PLOT, 'Scatter Plot'),
        (TYPE_TABLE, 'Data Table'),
        (TYPE_FORECAST_CHART, 'Forecast Chart'),
    ]

    dashboard = models.ForeignKey(
        Dashboard,
        on_delete=models.CASCADE,
        related_name='widgets',
    )
    dataset = models.ForeignKey(
        Dataset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='widgets',
    )
    title = models.CharField(max_length=200)
    widget_type = models.CharField(max_length=32, choices=WIDGET_TYPE_CHOICES)
    configuration = models.JSONField(default=dict, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'dashboard_widgets'
        ordering = ['display_order', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['dashboard', 'title'],
                name='uq_widget_dashboard_title',
            ),
        ]
        indexes = [
            models.Index(fields=['dashboard', 'display_order'], name='idx_widget_dash_order'),
        ]

    def __str__(self) -> str:
        return f'{self.dashboard.title} — {self.title}'


class AIAnalytics(models.Model):
    """Stores executed ML/AI analysis runs, evaluation metrics, and structured results."""

    TYPE_SALES_FORECAST = 'SALES_FORECAST'
    TYPE_REVENUE_FORECAST = 'REVENUE_FORECAST'
    TYPE_ANOMALY_DETECTION = 'ANOMALY_DETECTION'
    TYPE_TREND_ANALYSIS = 'TREND_ANALYSIS'
    TYPE_ROOT_CAUSE = 'ROOT_CAUSE'
    TYPE_CLASSIFICATION = 'CLASSIFICATION'

    ANALYSIS_TYPE_CHOICES = [
        (TYPE_SALES_FORECAST, 'Sales Forecasting'),
        (TYPE_REVENUE_FORECAST, 'Revenue Forecasting'),
        (TYPE_ANOMALY_DETECTION, 'Anomaly Detection'),
        (TYPE_TREND_ANALYSIS, 'Trend Analysis'),
        (TYPE_ROOT_CAUSE, 'Root Cause Analysis'),
        (TYPE_CLASSIFICATION, 'Classification'),
    ]

    dataset = models.ForeignKey(
        Dataset,
        on_delete=models.CASCADE,
        related_name='ai_analyses',
    )
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_analyses',
    )
    analysis_type = models.CharField(max_length=32, choices=ANALYSIS_TYPE_CHOICES, db_index=True)
    model_name = models.CharField(max_length=120)
    model_version = models.CharField(max_length=40, default='1.0.0')
    metrics = models.JSONField(
        default=dict,
        blank=True,
        help_text='Evaluation metrics (MAE, RMSE, R2, Accuracy, Precision, Recall, F1).',
    )
    results = models.JSONField(default=dict, blank=True)
    executed_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = 'ai_analytics'
        verbose_name_plural = 'AI analytics'
        ordering = ['-executed_at']
        constraints = [
            models.UniqueConstraint(
                fields=['dataset', 'analysis_type'],
                name='uq_ai_dataset_analysis_type',
            ),
        ]
        indexes = [
            models.Index(fields=['dataset', 'analysis_type'], name='idx_ai_dataset_type'),
        ]

    def __str__(self) -> str:
        return f'{self.get_analysis_type_display()} on {self.dataset.name}'


class AIRecommendation(models.Model):
    """Actionable business recommendation derived from an AIAnalytics run."""

    PRIORITY_LOW = 'LOW'
    PRIORITY_MEDIUM = 'MEDIUM'
    PRIORITY_HIGH = 'HIGH'
    PRIORITY_CRITICAL = 'CRITICAL'

    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
        (PRIORITY_CRITICAL, 'Critical'),
    ]

    STATUS_NEW = 'NEW'
    STATUS_REVIEWED = 'REVIEWED'
    STATUS_IN_PROGRESS = 'IN_PROGRESS'
    STATUS_IMPLEMENTED = 'IMPLEMENTED'
    STATUS_DISMISSED = 'DISMISSED'

    STATUS_CHOICES = [
        (STATUS_NEW, 'New'),
        (STATUS_REVIEWED, 'Reviewed'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_IMPLEMENTED, 'Implemented'),
        (STATUS_DISMISSED, 'Dismissed'),
    ]

    analysis = models.ForeignKey(
        AIAnalytics,
        on_delete=models.CASCADE,
        related_name='recommendations',
    )
    title = models.CharField(max_length=200)
    recommendation_text = models.TextField()
    priority = models.CharField(
        max_length=16,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_NEW,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ai_recommendations'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['analysis', 'title'],
                name='uq_rec_analysis_title',
            ),
        ]
        indexes = [
            models.Index(fields=['priority', 'status'], name='idx_rec_priority_status'),
        ]

    def __str__(self) -> str:
        return f'[{self.priority}] {self.title}'


class Report(models.Model):
    """Generated analytical or executive report."""

    TYPE_EXECUTIVE = 'EXECUTIVE_SUMMARY'
    TYPE_KPI = 'KPI_REPORT'
    TYPE_FORECAST = 'FORECAST_REPORT'
    TYPE_ANOMALY = 'ANOMALY_REPORT'
    TYPE_CUSTOM = 'CUSTOM'

    REPORT_TYPE_CHOICES = [
        (TYPE_EXECUTIVE, 'Executive Summary'),
        (TYPE_KPI, 'KPI Report'),
        (TYPE_FORECAST, 'Forecast Report'),
        (TYPE_ANOMALY, 'Anomaly Report'),
        (TYPE_CUSTOM, 'Custom Report'),
    ]

    FORMAT_PDF = 'PDF'
    FORMAT_CSV = 'CSV'
    FORMAT_EXCEL = 'EXCEL'
    FORMAT_JSON = 'JSON'

    FORMAT_CHOICES = [
        (FORMAT_PDF, 'PDF'),
        (FORMAT_CSV, 'CSV'),
        (FORMAT_EXCEL, 'Excel'),
        (FORMAT_JSON, 'JSON'),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='reports',
    )
    dataset = models.ForeignKey(
        Dataset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports',
    )
    title = models.CharField(max_length=200)
    report_type = models.CharField(max_length=32, choices=REPORT_TYPE_CHOICES, db_index=True)
    file_path = models.CharField(max_length=500, blank=True)
    file_format = models.CharField(max_length=16, choices=FORMAT_CHOICES, default=FORMAT_PDF)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'reports'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', 'report_type'], name='idx_report_owner_type'),
        ]

    def __str__(self) -> str:
        return f'{self.title} ({self.file_format})'


class Alert(models.Model):
    """Smart alert or notification triggered by anomalies, KPIs, or ETL events."""

    TYPE_ANOMALY = 'ANOMALY'
    TYPE_KPI_THRESHOLD = 'KPI_THRESHOLD'
    TYPE_ETL_FAILURE = 'ETL_FAILURE'
    TYPE_FORECAST_WARNING = 'FORECAST_WARNING'
    TYPE_SYSTEM = 'SYSTEM'

    ALERT_TYPE_CHOICES = [
        (TYPE_ANOMALY, 'Anomaly'),
        (TYPE_KPI_THRESHOLD, 'KPI Threshold'),
        (TYPE_ETL_FAILURE, 'ETL Failure'),
        (TYPE_FORECAST_WARNING, 'Forecast Warning'),
        (TYPE_SYSTEM, 'System'),
    ]

    SEVERITY_INFO = 'INFO'
    SEVERITY_WARNING = 'WARNING'
    SEVERITY_HIGH = 'HIGH'
    SEVERITY_CRITICAL = 'CRITICAL'

    SEVERITY_CHOICES = [
        (SEVERITY_INFO, 'Info'),
        (SEVERITY_WARNING, 'Warning'),
        (SEVERITY_HIGH, 'High'),
        (SEVERITY_CRITICAL, 'Critical'),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='alerts',
    )
    dataset = models.ForeignKey(
        Dataset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alerts',
    )
    alert_type = models.CharField(max_length=32, choices=ALERT_TYPE_CHOICES, db_index=True)
    severity = models.CharField(
        max_length=16,
        choices=SEVERITY_CHOICES,
        default=SEVERITY_INFO,
        db_index=True,
    )
    message = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', 'created_at'], name='idx_alert_recipient_read'),
        ]

    def clean(self) -> None:
        super().clean()
        if self.is_read and self.read_at is None:
            self.read_at = timezone.now()
        elif not self.is_read and self.read_at is not None:
            raise ValidationError({'read_at': 'Unread alerts cannot have a read_at timestamp.'})

    def __str__(self) -> str:
        return f'[{self.severity}] {self.alert_type} -> {self.recipient.username}'
