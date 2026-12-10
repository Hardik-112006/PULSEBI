import csv
import json
from pathlib import Path
import re
import uuid

from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.utils import timezone
import pandas as pd
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.audit import log_audit_event
from core.models import Alert, AuditLog, Report, Role
from core.permissions import IsAdminOrManager, IsAdminRole, IsOwnerOrAdmin, get_user_role_code
from core.serializers import (
    AlertSerializer,
    AuditLogSerializer,
    ReportGenerateSerializer,
    ReportSerializer,
)
from core.services import compute_dataset_kpis


class ReportViewSet(viewsets.ReadOnlyModelViewSet):
    """Generate, list, and download analytical business reports."""

    serializer_class = ReportSerializer

    def get_permissions(self):
        if self.action == 'generate':
            return [IsAuthenticated(), IsAdminOrManager()]
        return [IsAuthenticated(), IsOwnerOrAdmin()]

    def get_queryset(self):
        user = self.request.user
        if get_user_role_code(user) == Role.ADMIN:
            return Report.objects.select_related('owner', 'dataset').all()
        return Report.objects.select_related('owner', 'dataset').filter(owner=user)

    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        serializer = ReportGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dataset = serializer.validated_data['dataset']
        role_code = get_user_role_code(request.user)
        if (
            dataset.owner_id != request.user.id
            and role_code != Role.ADMIN
            and not (role_code == Role.BUSINESS_MANAGER and dataset.processing_status == dataset.STATUS_COMPLETED)
        ):
            return Response(
                {'error': 'You do not have permission to generate a report for this dataset.', 'status_code': 403},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            kpi_payload = compute_dataset_kpis(dataset)
        except FileNotFoundError as exc:
            return Response({'error': str(exc), 'status_code': 404}, status=status.HTTP_404_NOT_FOUND)

        reports_dir = Path(settings.REPORTS_DIR)
        reports_dir.mkdir(parents=True, exist_ok=True)

        file_format = serializer.validated_data['file_format']
        ext_map = {
            Report.FORMAT_CSV: 'csv',
            Report.FORMAT_EXCEL: 'xlsx',
            Report.FORMAT_JSON: 'json',
        }
        ext = ext_map.get(file_format, 'json')
        safe_title = re.sub(r'[^A-Za-z0-9_-]+', '_', serializer.validated_data['title'].strip()).strip('_').lower() or 'report'
        date_stamp = timezone.now().strftime('%Y-%m-%d')
        filename = f'{safe_title}_{date_stamp}.{ext}'
        output_path = reports_dir / f'{uuid.uuid4().hex[:8]}_{filename}'

        if file_format == Report.FORMAT_CSV:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['metric', 'value'])
                for key, val in kpi_payload['kpis'].items():
                    writer.writerow([key, val])
        elif file_format == Report.FORMAT_EXCEL:
            rows = [{'metric': key, 'value': val} for key, val in kpi_payload['kpis'].items()]
            pd.DataFrame(rows).to_excel(output_path, index=False, engine='openpyxl')
        else:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(kpi_payload, f, indent=2)

        report = Report.objects.create(
            owner=request.user,
            dataset=dataset,
            title=serializer.validated_data['title'],
            report_type=serializer.validated_data['report_type'],
            file_path=str(output_path),
            file_format=file_format,
        )

        log_audit_event(
            request.user,
            AuditLog.ACTION_REPORT_GENERATE,
            'Report',
            entity_id=str(report.id),
            metadata={'title': report.title, 'file_format': file_format},
            request=request,
        )

        return Response(ReportSerializer(report).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        report = self.get_object()
        file_path = Path(report.file_path)
        if not file_path.exists():
            return Response(
                {'error': 'Generated report file not found on disk.', 'status_code': 404},
                status=status.HTTP_404_NOT_FOUND,
            )

        content_types = {
            Report.FORMAT_CSV: 'text/csv; charset=utf-8',
            Report.FORMAT_EXCEL: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            Report.FORMAT_JSON: 'application/json',
        }
        ext_map = {
            Report.FORMAT_CSV: 'csv',
            Report.FORMAT_EXCEL: 'xlsx',
            Report.FORMAT_JSON: 'json',
        }
        ext = ext_map.get(report.file_format, file_path.suffix.lstrip('.') or 'bin')
        safe_title = re.sub(r'[^A-Za-z0-9_-]+', '_', report.title.strip()).strip('_').lower() or 'report'
        download_name = f'{safe_title}_{report.created_at.strftime("%Y-%m-%d")}.{ext}'

        response = FileResponse(
            open(file_path, 'rb'),
            as_attachment=True,
            filename=download_name,
            content_type=content_types.get(report.file_format, 'application/octet-stream'),
        )
        response['Content-Disposition'] = f'attachment; filename="{download_name}"'
        return response


class AlertViewSet(viewsets.ReadOnlyModelViewSet):
    """List user alerts and manage read/unread status."""

    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        user = self.request.user
        qs = Alert.objects.select_related('recipient', 'dataset').filter(recipient=user)
        is_read_param = self.request.query_params.get('is_read')
        if is_read_param is not None:
            lowered = is_read_param.strip().lower()
            if lowered in ('true', '1'):
                qs = qs.filter(is_read=True)
            elif lowered in ('false', '0'):
                qs = qs.filter(is_read=False)
        return qs

    @action(detail=False, methods=['get'], url_path='unread')
    def unread(self, request):
        """Return only unread alerts for the authenticated user."""
        qs = Alert.objects.select_related('recipient', 'dataset').filter(
            recipient=request.user,
            is_read=False,
        )
        return Response(
            {
                'unread_count': qs.count(),
                'results': AlertSerializer(qs[:20], many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        alert = self.get_object()
        if not alert.is_read:
            alert.is_read = True
            alert.read_at = timezone.now()
            alert.save(update_fields=['is_read', 'read_at'])
        return Response(AlertSerializer(alert).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_read(self, request):
        updated = Alert.objects.filter(recipient=request.user, is_read=False).update(
            is_read=True,
            read_at=timezone.now(),
        )
        return Response({'marked_read': updated}, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        count = Alert.objects.filter(recipient=request.user, is_read=False).count()
        return Response({'unread_count': count}, status=status.HTTP_200_OK)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Admin-only retrieval and CSV/XLSX export of system audit logs."""

    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get_queryset(self):
        qs = AuditLog.objects.select_related('user').all()
        action_param = self.request.query_params.get('action')
        entity_param = self.request.query_params.get('entity')
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if action_param:
            qs = qs.filter(action=action_param)
        if entity_param:
            qs = qs.filter(entity__icontains=entity_param)
        if start_date:
            qs = qs.filter(timestamp__date__gte=start_date)
        if end_date:
            qs = qs.filter(timestamp__date__lte=end_date)
        return qs

    @action(detail=False, methods=['get'], url_path='export')
    def export(self, request):
        """Export filtered audit logs as CSV or Excel (.xlsx)."""
        fmt = request.query_params.get('export_format', 'csv').strip().lower()
        if fmt not in ('csv', 'xlsx'):
            return Response(
                {'error': 'Unsupported export format. Use "csv" or "xlsx".', 'status_code': 400},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = self.get_queryset()
        rows = [
            {
                'id': log.id,
                'timestamp': log.timestamp.isoformat(),
                'user': log.user.username if log.user else 'system',
                'action': log.action,
                'module': log.entity,
                'entity_id': log.entity_id,
                'ip_address': log.ip_address or '',
                'details': json.dumps(log.metadata or {}),
            }
            for log in qs
        ]
        date_stamp = timezone.now().strftime('%Y-%m-%d')
        filename = f'audit_logs_{date_stamp}.{fmt}'

        if fmt == 'csv':
            response = HttpResponse(content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            writer = csv.DictWriter(
                response,
                fieldnames=['id', 'timestamp', 'user', 'action', 'module', 'entity_id', 'ip_address', 'details'],
            )
            writer.writeheader()
            writer.writerows(rows)
            return response

        import io

        buf = io.BytesIO()
        df = pd.DataFrame(
            rows,
            columns=['id', 'timestamp', 'user', 'action', 'module', 'entity_id', 'ip_address', 'details'],
        )
        df.to_excel(buf, index=False, engine='openpyxl')
        buf.seek(0)
        response = HttpResponse(
            buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
