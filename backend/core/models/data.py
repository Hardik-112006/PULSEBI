from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class DataSource(models.Model):
    """Configured external or file-based business data source."""

    TYPE_CSV = 'CSV'
    TYPE_EXCEL = 'EXCEL'
    TYPE_REST_API = 'REST_API'
    TYPE_DATABASE = 'DATABASE'

    SOURCE_TYPE_CHOICES = [
        (TYPE_CSV, 'CSV File'),
        (TYPE_EXCEL, 'Excel File'),
        (TYPE_REST_API, 'REST API'),
        (TYPE_DATABASE, 'Database'),
    ]

    STATUS_ACTIVE = 'ACTIVE'
    STATUS_INACTIVE = 'INACTIVE'
    STATUS_ERROR = 'ERROR'
    STATUS_PENDING = 'PENDING'

    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
        (STATUS_ERROR, 'Error'),
        (STATUS_PENDING, 'Pending'),
    ]

    name = models.CharField(max_length=150)
    source_type = models.CharField(max_length=24, choices=SOURCE_TYPE_CHOICES, db_index=True)
    connection_metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text='Non-secret connection configuration (URLs, host, sheet names, etc.).',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='data_sources',
    )
    connection_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'data_sources'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='uq_datasource_owner_name'),
        ]
        indexes = [
            models.Index(fields=['owner', 'source_type'], name='idx_datasource_owner_type'),
        ]

    def __str__(self) -> str:
        return f'{self.name} ({self.get_source_type_display()})'


class Dataset(models.Model):
    """Uploaded or ingested dataset with separate raw and processed file references."""

    FORMAT_CSV = 'CSV'
    FORMAT_EXCEL = 'EXCEL'
    FORMAT_JSON = 'JSON'
    FORMAT_PARQUET = 'PARQUET'
    FORMAT_SQL = 'SQL'

    FORMAT_CHOICES = [
        (FORMAT_CSV, 'CSV'),
        (FORMAT_EXCEL, 'Excel'),
        (FORMAT_JSON, 'JSON'),
        (FORMAT_PARQUET, 'Parquet'),
        (FORMAT_SQL, 'SQL'),
    ]

    STATUS_PENDING = 'PENDING'
    STATUS_PROCESSING = 'PROCESSING'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_FAILED = 'FAILED'

    PROCESSING_STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_FAILED, 'Failed'),
    ]

    name = models.CharField(max_length=200)
    data_source = models.ForeignKey(
        DataSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='datasets',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='datasets',
    )
    raw_file_path = models.CharField(max_length=500)
    processed_file_path = models.CharField(max_length=500, blank=True)
    file_format = models.CharField(max_length=16, choices=FORMAT_CHOICES, default=FORMAT_CSV)
    file_size_bytes = models.BigIntegerField(default=0, validators=[MinValueValidator(0)])
    row_count = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(0)])
    column_count = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(0)])
    schema_metadata = models.JSONField(default=dict, blank=True)
    processing_status = models.CharField(
        max_length=20,
        choices=PROCESSING_STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'datasets'
        ordering = ['-uploaded_at']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='uq_dataset_owner_name'),
        ]
        indexes = [
            models.Index(fields=['owner', 'processing_status'], name='idx_dataset_owner_status'),
        ]

    def __str__(self) -> str:
        return f'{self.name} [{self.processing_status}]'


class DataProcessingRun(models.Model):
    """Execution record for an automated ETL and data cleaning pipeline run."""

    STATUS_QUEUED = 'QUEUED'
    STATUS_RUNNING = 'RUNNING'
    STATUS_SUCCESS = 'SUCCESS'
    STATUS_FAILED = 'FAILED'

    RUN_STATUS_CHOICES = [
        (STATUS_QUEUED, 'Queued'),
        (STATUS_RUNNING, 'Running'),
        (STATUS_SUCCESS, 'Success'),
        (STATUS_FAILED, 'Failed'),
    ]

    dataset = models.ForeignKey(
        Dataset,
        on_delete=models.CASCADE,
        related_name='processing_runs',
    )
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processing_runs',
    )
    status = models.CharField(
        max_length=20,
        choices=RUN_STATUS_CHOICES,
        default=STATUS_QUEUED,
        db_index=True,
    )
    rows_processed = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    rows_dropped = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    cleaning_summary = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(default=timezone.now, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'data_processing_runs'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['dataset', 'status'], name='idx_etl_dataset_status'),
        ]

    def clean(self) -> None:
        super().clean()
        if self.completed_at and self.started_at and self.completed_at < self.started_at:
            raise ValidationError({'completed_at': 'Completion time cannot precede start time.'})

    def __str__(self) -> str:
        return f'ETL Run #{self.pk} ({self.dataset.name}: {self.status})'
