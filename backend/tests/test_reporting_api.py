from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from core.models import Alert, AuditLog, Dataset, Role, User


@pytest.mark.django_db
def test_admin_csv_and_excel_export_and_download_headers(settings, tmp_path):
    settings.REPORTS_DIR = tmp_path / 'reports'

    admin_role = Role.objects.create(code=Role.ADMIN, name='Admin')
    admin = User.objects.create_user(
        username='exp_admin', email='exp_admin@example.com', password='Password!123', role=admin_role
    )

    csv_path = tmp_path / 'exp_sales.csv'
    csv_path.write_text('order_date,product,revenue\n2026-12-01,Laptop,1200\n', encoding='utf-8')
    dataset = Dataset.objects.create(
        name='Export Sales',
        owner=admin,
        raw_file_path=str(csv_path),
        file_format=Dataset.FORMAT_CSV,
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    # 1. Admin exports CSV
    csv_gen = client.post(
        reverse('reports-generate'),
        {
            'dataset': dataset.id,
            'title': 'Company Sales Export',
            'report_type': 'KPI_REPORT',
            'file_format': 'CSV',
        },
        format='json',
    )
    assert csv_gen.status_code == 201
    csv_dl = client.get(reverse('reports-download', kwargs={'pk': csv_gen.data['id']}))
    assert csv_dl.status_code == 200
    assert 'attachment; filename="company_sales_export_' in csv_dl.headers['Content-Disposition']
    assert '.csv"' in csv_dl.headers['Content-Disposition']

    # 2. Admin exports Excel (.xlsx)
    xlsx_gen = client.post(
        reverse('reports-generate'),
        {
            'dataset': dataset.id,
            'title': 'Company Sales Excel',
            'report_type': 'KPI_REPORT',
            'file_format': 'EXCEL',
        },
        format='json',
    )
    assert xlsx_gen.status_code == 201
    xlsx_dl = client.get(reverse('reports-download', kwargs={'pk': xlsx_gen.data['id']}))
    assert xlsx_dl.status_code == 200
    assert '.xlsx"' in xlsx_dl.headers['Content-Disposition']


@pytest.mark.django_db
def test_alerts_unread_dropdown_isolation_and_history(settings, tmp_path):
    admin_role = Role.objects.create(code=Role.ADMIN, name='Admin')
    manager_role = Role.objects.create(code=Role.BUSINESS_MANAGER, name='Business Manager')

    admin = User.objects.create_user(
        username='notif_admin', email='na@example.com', password='Password!123', role=admin_role
    )
    manager = User.objects.create_user(
        username='notif_mgr', email='nm@example.com', password='Password!123', role=manager_role
    )

    a1 = Alert.objects.create(
        recipient=manager,
        alert_type=Alert.TYPE_ANOMALY,
        severity=Alert.SEVERITY_HIGH,
        message='Manager alert 1',
    )
    a2 = Alert.objects.create(
        recipient=manager,
        alert_type=Alert.TYPE_KPI_THRESHOLD,
        severity=Alert.SEVERITY_WARNING,
        message='Manager alert 2',
    )
    Alert.objects.create(
        recipient=admin,
        alert_type=Alert.TYPE_SYSTEM,
        severity=Alert.SEVERITY_INFO,
        message='Admin-only alert',
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    # Manager only sees their 2 unread alerts
    unread_resp = client.get(reverse('alerts-unread'))
    assert unread_resp.status_code == 200
    assert unread_resp.data['unread_count'] == 2
    assert len(unread_resp.data['results']) == 2

    # Mark a1 read -> disappears from unread, remains in history
    mark_resp = client.post(reverse('alerts-mark-read', kwargs={'pk': a1.id}))
    assert mark_resp.status_code == 200
    assert mark_resp.data['is_read'] is True

    unread_after = client.get(reverse('alerts-unread'))
    assert unread_after.data['unread_count'] == 1
    assert [a['id'] for a in unread_after.data['results']] == [a2.id]

    history_resp = client.get(reverse('alerts-list'))
    assert history_resp.data['count'] == 2

    # Mark all read -> unread becomes empty, history retains both
    mark_all = client.post(reverse('alerts-mark-all-read'))
    assert mark_all.status_code == 200
    assert client.get(reverse('alerts-unread')).data['unread_count'] == 0
    assert client.get(reverse('alerts-list')).data['count'] == 2

    # AuditLog still Admin-only, including CSV/XLSX export with filters
    assert client.get(reverse('audit-logs-list')).status_code == 403
    assert client.get(reverse('audit-logs-export') + '?export_format=csv').status_code == 403

    client.force_authenticate(user=admin)
    assert client.get(reverse('audit-logs-list')).status_code == 200

    AuditLog.objects.create(
        user=admin,
        action=AuditLog.ACTION_UPLOAD,
        entity='Dataset',
        entity_id='10',
        metadata={'name': 'Sales'},
    )
    csv_export = client.get(
        reverse('audit-logs-export') + '?export_format=csv&action=UPLOAD&entity=Dataset'
    )
    assert csv_export.status_code == 200
    assert 'attachment; filename="audit_logs_' in csv_export.headers['Content-Disposition']
    assert b'Dataset' in csv_export.content

    xlsx_export = client.get(reverse('audit-logs-export') + '?export_format=xlsx')
    assert xlsx_export.status_code == 200
    assert '.xlsx"' in xlsx_export.headers['Content-Disposition']
