import csv
import json
from pathlib import Path
import uuid

from django.conf import settings
from django.http import FileResponse
from django.utils import timezone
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
        ext = 'csv' if file_format == Report.FORMAT_CSV else 'json'
        output_path = reports_dir / f'report_{uuid.uuid4().hex[:12]}.{ext}'

        if file_format == Report.FORMAT_CSV:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['metric', 'value'])
                for key, val in kpi_payload['kpis'].items():
                    writer.writerow([key, val])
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
                {'error': 'Generated report file not found.', 'status_code': 404},
                status=status.HTTP_404_NOT_FOUND,
            )
        return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=file_path.name)


class AlertViewSet(viewsets.ReadOnlyModelViewSet):
    """List user alerts and manage read/unread status."""

    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        user = self.request.user
        qs = Alert.objects.select_related('recipient', 'dataset')
        if get_user_role_code(user) == Role.ADMIN:
            return qs
        return qs.filter(recipient=user)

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
        updated = (
            self.get_queryset()
            .filter(recipient=request.user, is_read=False)
            .update(is_read=True, read_at=timezone.now())
        )
        return Response({'marked_read': updated}, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        count = Alert.objects.filter(recipient=request.user, is_read=False).count()
        return Response({'unread_count': count}, status=status.HTTP_200_OK)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Admin-only retrieval of system audit logs."""

    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get_queryset(self):
        qs = AuditLog.objects.select_related('user').all()
        action_param = self.request.query_params.get('action')
        entity_param = self.request.query_params.get('entity')
        if action_param:
            qs = qs.filter(action=action_param)
        if entity_param:
            qs = qs.filter(entity=entity_param)
        return qs
