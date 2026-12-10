from pathlib import Path
import re
import uuid

from django.conf import settings
from django.db import IntegrityError
from django.utils import timezone
import pandas as pd
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.audit import log_audit_event
from core.models import AuditLog, DataProcessingRun, Dataset, DataSource, Role
from core.permissions import IsAdminOrAnalyst, IsOwnerOrAdmin, get_user_role_code
from core.services import dispatch_dataset_etl
from core.serializers import (
    DataProcessingRunSerializer,
    DatasetSerializer,
    DatasetUploadSerializer,
    DataSourceSerializer,
)


def _read_dataframe(file_path: Path, file_format: str) -> pd.DataFrame:
    if file_path.suffix.lower() in ('.xlsx', '.xls') or (
        file_format == Dataset.FORMAT_EXCEL and file_path.suffix.lower() != '.csv'
    ):
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


class DataSourceViewSet(viewsets.ModelViewSet):
    """Manage business data sources with role-based access control."""

    serializer_class = DataSourceSerializer

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy', 'check_connection'):
            return [IsAuthenticated(), IsAdminOrAnalyst(), IsOwnerOrAdmin()]
        return [IsAuthenticated(), IsOwnerOrAdmin()]

    def get_queryset(self):
        user = self.request.user
        if get_user_role_code(user) == Role.ADMIN:
            return DataSource.objects.select_related('owner').all()
        return DataSource.objects.select_related('owner').filter(owner=user)

    def perform_create(self, serializer):
        source = serializer.save(owner=self.request.user)
        log_audit_event(
            self.request.user,
            AuditLog.ACTION_CREATE,
            'DataSource',
            entity_id=str(source.id),
            metadata={'name': source.name, 'source_type': source.source_type},
            request=self.request,
        )

    def perform_update(self, serializer):
        source = serializer.save()
        log_audit_event(
            self.request.user,
            AuditLog.ACTION_UPDATE,
            'DataSource',
            entity_id=str(source.id),
            request=self.request,
        )

    @action(detail=True, methods=['post'], url_path='run-etl')
    def run_etl(self, request, pk=None):
        """Trigger automated ETL & cleaning pipeline for this dataset."""
        dataset = self.get_object()
        schema_mapping = request.data.get('schema_mapping')
        required_fields = request.data.get('required_fields')
        run_sync = str(request.query_params.get('sync', 'false')).lower() in ('true', '1', 'yes')

        run = dispatch_dataset_etl(
            dataset=dataset,
            user=request.user,
            schema_mapping=schema_mapping if isinstance(schema_mapping, dict) else None,
            required_fields=required_fields if isinstance(required_fields, list) else None,
            run_async=not run_sync,
        )
        return Response(
            DataProcessingRunSerializer(run).data,
            status=status.HTTP_200_OK if run_sync else status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=['get'], url_path='runs')
    def runs(self, request, pk=None):
        """List all ETL processing runs for this dataset."""
        dataset = self.get_object()
        qs = dataset.processing_runs.all()
        return Response(DataProcessingRunSerializer(qs, many=True).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='import-demo')
    def import_demo(self, request):
        """Import NovaMart Retail demo datasets and run ETL automatically."""
        demo_dir = Path(settings.PROJECT_ROOT) / 'datasets' / 'samples' / 'novamart'
        if not demo_dir.exists():
            return Response(
                {'error': 'NovaMart demo datasets directory not found.', 'status_code': 404},
                status=status.HTTP_404_NOT_FOUND,
            )

        requested_file = request.data.get('filename', 'sales_transactions.csv')
        allowed_files = {
            'sales_transactions.csv': 'NovaMart Retail — Sales Transactions (Demo)',
            'products.csv': 'NovaMart Retail — Products Catalog (Demo)',
            'customers.csv': 'NovaMart Retail — Customers (Demo)',
            'quarterly_targets.csv': 'NovaMart Retail — Quarterly Targets (Demo)',
            'inventory_snapshot.csv': 'NovaMart Retail — Inventory Snapshot (Demo)',
        }
        if requested_file not in allowed_files:
            return Response(
                {'error': 'Unsupported demo dataset file.', 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        src_path = demo_dir / requested_file
        raw_dir = Path(settings.DATASETS_RAW_DIR)
        raw_dir.mkdir(parents=True, exist_ok=True)
        dest_path = raw_dir / f'{uuid.uuid4().hex[:8]}_{requested_file}'
        dest_path.write_bytes(src_path.read_bytes())

        df = pd.read_csv(dest_path)
        schema_metadata = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
        dataset_name = allowed_files[requested_file]

        dataset, _ = Dataset.objects.update_or_create(
            owner=request.user,
            name=dataset_name,
            defaults={
                'raw_file_path': str(dest_path),
                'file_format': Dataset.FORMAT_CSV,
                'file_size_bytes': dest_path.stat().st_size,
                'row_count': int(len(df)),
                'column_count': int(len(df.columns)),
                'schema_metadata': schema_metadata,
                'processing_status': Dataset.STATUS_PENDING,
            },
        )
        dispatch_dataset_etl(dataset=dataset, user=request.user, run_async=False)
        dataset.refresh_from_db()
        return Response(DatasetSerializer(dataset).data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        log_audit_event(
            self.request.user,
            AuditLog.ACTION_DELETE,
            'DataSource',
            entity_id=str(instance.id),
            metadata={'name': instance.name},
            request=self.request,
        )
        instance.delete()

    @action(detail=True, methods=['post'], url_path='check-connection')
    def check_connection(self, request, pk=None):
        """Validate data source configuration and update connection status."""
        source = self.get_object()
        meta = source.connection_metadata or {}
        is_valid = False
        message = 'Connection configuration verified.'

        if source.source_type in (DataSource.TYPE_CSV, DataSource.TYPE_EXCEL):
            is_valid = True
        elif source.source_type == DataSource.TYPE_REST_API:
            url = str(meta.get('url', ''))
            is_valid = url.startswith('http://') or url.startswith('https://')
            if not is_valid:
                message = 'REST API source requires a valid http(s) "url" in connection_metadata.'
        elif source.source_type == DataSource.TYPE_DATABASE:
            is_valid = bool(meta.get('host') and meta.get('database'))
            if not is_valid:
                message = 'Database source requires "host" and "database" in connection_metadata.'

        source.connection_status = DataSource.STATUS_ACTIVE if is_valid else DataSource.STATUS_ERROR
        source.last_synced_at = timezone.now()
        source.save(update_fields=['connection_status', 'last_synced_at'])

        return Response(
            {
                'id': source.id,
                'connection_status': source.connection_status,
                'last_synced_at': source.last_synced_at,
                'message': message,
            },
            status=status.HTTP_200_OK if is_valid else status.HTTP_400_BAD_REQUEST,
        )


class DatasetViewSet(viewsets.ModelViewSet):
    """Upload, inspect, preview, and delete CSV/Excel datasets."""

    serializer_class = DatasetSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_permissions(self):
        if self.action in ('upload', 'create', 'destroy', 'run_etl', 'import_demo'):
            return [IsAuthenticated(), IsAdminOrAnalyst(), IsOwnerOrAdmin()]
        return [IsAuthenticated(), IsOwnerOrAdmin()]

    def get_queryset(self):
        user = self.request.user
        role_code = get_user_role_code(user)
        if role_code == Role.ADMIN:
            return Dataset.objects.select_related('owner', 'data_source').all()
        if role_code == Role.BUSINESS_MANAGER:
            return Dataset.objects.select_related('owner', 'data_source').filter(
                processing_status=Dataset.STATUS_COMPLETED
            ) | Dataset.objects.select_related('owner', 'data_source').filter(owner=user)
        return Dataset.objects.select_related('owner', 'data_source').filter(owner=user)

    def create(self, request, *args, **kwargs):
        return self.upload(request, *args, **kwargs)

    @action(detail=False, methods=['post'], url_path='upload')
    def upload(self, request):
        """Upload a CSV or Excel file, store raw copy, and extract schema metadata."""
        serializer = DatasetUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data['file']
        raw_name = Path(uploaded_file.name).stem
        ext = Path(uploaded_file.name).suffix.lower()
        dataset_name = (serializer.validated_data.get('name') or raw_name).strip()
        data_source = serializer.validated_data.get('data_source')

        if data_source and data_source.owner_id != request.user.id and get_user_role_code(request.user) != Role.ADMIN:
            return Response(
                {'error': 'You do not have permission to attach this data source.', 'status_code': 403},
                status=status.HTTP_403_FORBIDDEN,
            )

        raw_dir = Path(settings.DATASETS_RAW_DIR)
        raw_dir.mkdir(parents=True, exist_ok=True)
        safe_stem = re.sub(r'[^A-Za-z0-9._-]+', '_', raw_name)[:80] or 'dataset'
        target_path = raw_dir / f'{uuid.uuid4().hex[:12]}_{safe_stem}{ext}'

        with open(target_path, 'wb') as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)

        file_format = Dataset.FORMAT_EXCEL if ext in ('.xlsx', '.xls') else Dataset.FORMAT_CSV

        try:
            df = _read_dataframe(target_path, file_format)
        except Exception as exc:
            target_path.unlink(missing_ok=True)
            return Response(
                {'error': 'Unable to parse uploaded file.', 'details': str(exc), 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        schema_metadata = {str(col): str(dtype) for col, dtype in df.dtypes.items()}

        try:
            dataset = Dataset.objects.create(
                name=dataset_name,
                data_source=data_source,
                owner=request.user,
                raw_file_path=str(target_path),
                file_format=file_format,
                file_size_bytes=uploaded_file.size,
                row_count=int(len(df)),
                column_count=int(len(df.columns)),
                schema_metadata=schema_metadata,
                processing_status=Dataset.STATUS_PENDING,
            )
        except IntegrityError:
            target_path.unlink(missing_ok=True)
            return Response(
                {'error': f'A dataset named "{dataset_name}" already exists for your account.', 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        DataProcessingRun.objects.create(
            dataset=dataset,
            triggered_by=request.user,
            status=DataProcessingRun.STATUS_QUEUED,
            rows_processed=0,
            cleaning_summary={'stage': 'ingested'},
        )
        log_audit_event(
            request.user,
            AuditLog.ACTION_UPLOAD,
            'Dataset',
            entity_id=str(dataset.id),
            metadata={'name': dataset.name, 'rows': dataset.row_count, 'columns': dataset.column_count},
            request=request,
        )

        return Response(DatasetSerializer(dataset).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'], url_path='preview')
    def preview(self, request, pk=None):
        """Return a paginated preview of records from the dataset."""
        dataset = self.get_object()
        file_path = Path(dataset.processed_file_path or dataset.raw_file_path)
        if not file_path.exists():
            return Response(
                {'error': 'Dataset file not found on disk.', 'status_code': 404},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            limit = min(max(int(request.query_params.get('limit', 50)), 1), 200)
            offset = max(int(request.query_params.get('offset', 0)), 0)
        except ValueError:
            return Response(
                {'error': 'Invalid limit or offset query parameter.', 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        df = _read_dataframe(file_path, dataset.file_format)
        slice_df = df.iloc[offset : offset + limit].where(pd.notnull(df), None)
        return Response(
            {
                'dataset_id': dataset.id,
                'total_rows': int(len(df)),
                'offset': offset,
                'limit': limit,
                'columns': list(df.columns),
                'records': slice_df.to_dict(orient='records'),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['get'], url_path='status')
    def processing_status(self, request, pk=None):
        """Return dataset processing status and latest ETL run details."""
        dataset = self.get_object()
        latest_run = dataset.processing_runs.first()
        return Response(
            {
                'dataset_id': dataset.id,
                'processing_status': dataset.processing_status,
                'latest_run': DataProcessingRunSerializer(latest_run).data if latest_run else None,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'], url_path='run-etl')
    def run_etl(self, request, pk=None):
        """Trigger automated ETL & cleaning pipeline for this dataset."""
        dataset = self.get_object()
        schema_mapping = request.data.get('schema_mapping')
        required_fields = request.data.get('required_fields')
        run_sync = str(request.query_params.get('sync', 'false')).lower() in ('true', '1', 'yes')

        run = dispatch_dataset_etl(
            dataset=dataset,
            user=request.user,
            schema_mapping=schema_mapping if isinstance(schema_mapping, dict) else None,
            required_fields=required_fields if isinstance(required_fields, list) else None,
            run_async=not run_sync,
        )
        return Response(
            DataProcessingRunSerializer(run).data,
            status=status.HTTP_200_OK if run_sync else status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=['get'], url_path='runs')
    def runs(self, request, pk=None):
        """List all ETL processing runs for this dataset."""
        dataset = self.get_object()
        qs = dataset.processing_runs.all()
        return Response(DataProcessingRunSerializer(qs, many=True).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='import-demo')
    def import_demo(self, request):
        """Import NovaMart Retail demo datasets and run ETL automatically."""
        demo_dir = Path(settings.PROJECT_ROOT) / 'datasets' / 'samples' / 'novamart'
        if not demo_dir.exists():
            return Response(
                {'error': 'NovaMart demo datasets directory not found.', 'status_code': 404},
                status=status.HTTP_404_NOT_FOUND,
            )

        requested_file = request.data.get('filename', 'sales_transactions.csv')
        allowed_files = {
            'sales_transactions.csv': 'NovaMart Retail — Sales Transactions (Demo)',
            'products.csv': 'NovaMart Retail — Products Catalog (Demo)',
            'customers.csv': 'NovaMart Retail — Customers (Demo)',
            'quarterly_targets.csv': 'NovaMart Retail — Quarterly Targets (Demo)',
            'inventory_snapshot.csv': 'NovaMart Retail — Inventory Snapshot (Demo)',
        }
        if requested_file not in allowed_files:
            return Response(
                {'error': 'Unsupported demo dataset file.', 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        src_path = demo_dir / requested_file
        raw_dir = Path(settings.DATASETS_RAW_DIR)
        raw_dir.mkdir(parents=True, exist_ok=True)
        dest_path = raw_dir / f'{uuid.uuid4().hex[:8]}_{requested_file}'
        dest_path.write_bytes(src_path.read_bytes())

        df = pd.read_csv(dest_path)
        schema_metadata = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
        dataset_name = allowed_files[requested_file]

        dataset, _ = Dataset.objects.update_or_create(
            owner=request.user,
            name=dataset_name,
            defaults={
                'raw_file_path': str(dest_path),
                'file_format': Dataset.FORMAT_CSV,
                'file_size_bytes': dest_path.stat().st_size,
                'row_count': int(len(df)),
                'column_count': int(len(df.columns)),
                'schema_metadata': schema_metadata,
                'processing_status': Dataset.STATUS_PENDING,
            },
        )
        dispatch_dataset_etl(dataset=dataset, user=request.user, run_async=False)
        dataset.refresh_from_db()
        return Response(DatasetSerializer(dataset).data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        for path_str in (instance.raw_file_path, instance.processed_file_path):
            if path_str:
                Path(path_str).unlink(missing_ok=True)
        log_audit_event(
            self.request.user,
            AuditLog.ACTION_DELETE,
            'Dataset',
            entity_id=str(instance.id),
            metadata={'name': instance.name},
            request=self.request,
        )
        instance.delete()
