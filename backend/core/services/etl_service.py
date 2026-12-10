from pathlib import Path
import threading
import uuid

from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone

from core.audit import log_audit_event
from core.models import Alert, AuditLog, DataProcessingRun, Dataset
from ml_engine.etl import run_etl_pipeline


def execute_dataset_etl(
    dataset_id: int,
    run_id: int,
    schema_mapping: dict[str, str] | None = None,
    required_fields: list[str] | None = None,
) -> DataProcessingRun:
    """Execute ETL pipeline for a dataset and persist run metrics & status."""
    close_old_connections()
    dataset = Dataset.objects.get(pk=dataset_id)
    run = DataProcessingRun.objects.get(pk=run_id)

    run.status = DataProcessingRun.STATUS_RUNNING
    run.started_at = timezone.now()
    run.save(update_fields=['status', 'started_at'])

    processed_dir = Path(settings.DATASETS_PROCESSED_DIR)
    processed_path = processed_dir / f'dataset_{dataset.id}_{uuid.uuid4().hex[:8]}_clean.csv'

    result = run_etl_pipeline(
        raw_file_path=dataset.raw_file_path,
        processed_output_path=processed_path,
        file_format=dataset.file_format,
        schema_mapping=schema_mapping,
        required_fields=required_fields,
    )

    run.completed_at = timezone.now()
    run.rows_processed = result.rows_processed
    run.rows_dropped = result.rows_dropped
    run.cleaning_summary = {
        **result.cleaning_summary,
        'validation_report': result.validation_report,
    }
    run.error_message = result.error_message

    if result.status == 'SUCCESS':
        run.status = DataProcessingRun.STATUS_SUCCESS
        dataset.processed_file_path = result.processed_file_path
        dataset.row_count = result.rows_processed
        dataset.column_count = len(result.schema_metadata)
        dataset.schema_metadata = result.schema_metadata
        dataset.processing_status = Dataset.STATUS_COMPLETED
    else:
        run.status = DataProcessingRun.STATUS_FAILED
        dataset.processing_status = Dataset.STATUS_FAILED
        Alert.objects.create(
            recipient=dataset.owner,
            dataset=dataset,
            alert_type=Alert.TYPE_ETL_FAILURE,
            severity=Alert.SEVERITY_HIGH,
            message=f'ETL failed for dataset "{dataset.name}": {result.error_message}',
        )

    run.save()
    dataset.save()
    close_old_connections()
    return run


def dispatch_dataset_etl(
    dataset: Dataset,
    user,
    schema_mapping: dict[str, str] | None = None,
    required_fields: list[str] | None = None,
    run_async: bool = True,
) -> DataProcessingRun:
    """Queue and dispatch an ETL run (asynchronously by default to avoid blocking)."""
    dataset.processing_status = Dataset.STATUS_PROCESSING
    dataset.save(update_fields=['processing_status'])

    run = DataProcessingRun.objects.create(
        dataset=dataset,
        triggered_by=user,
        status=DataProcessingRun.STATUS_QUEUED,
    )

    log_audit_event(
        user,
        AuditLog.ACTION_ETL_RUN,
        'Dataset',
        entity_id=str(dataset.id),
        metadata={'run_id': run.id, 'async': run_async},
    )

    if run_async:
        worker = threading.Thread(
            target=execute_dataset_etl,
            args=(dataset.id, run.id, schema_mapping, required_fields),
            daemon=True,
        )
        worker.start()
        return run

    return execute_dataset_etl(dataset.id, run.id, schema_mapping, required_fields)
