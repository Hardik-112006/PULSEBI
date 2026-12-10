from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from core.models import Alert, AuditLog, Dataset, Role, User


@pytest.mark.django_db
def test_reporting_alert_and_audit_log_apis(settings, tmp_path):
    settings.REPORTS_DIR = tmp_path / 'reports'

    admin_role = Role.objects.create(code=Role.ADMIN, name='Admin')
    manager_role = Role.objects.create(code=Role.BUSINESS_MANAGER, name='Business Manager')

    admin = User.objects.create_user(
        username='rep_admin', email='rep_admin@example.com', password='Password!123', role=admin_role
    )
    manager = User.objects.create_user(
        username='rep_manager', email='rep_manager@example.com', password='Password!123', role=manager_role
    )

    csv_path = tmp_path / 'rep_sales.csv'
    csv_path.write_text('order_date,product,revenue\n2026-01-01,Laptop,1200\n', encoding='utf-8')
    dataset = Dataset.objects.create(
        name='Report Sales',
        owner=manager,
        raw_file_path=str(csv_path),
        file_format=Dataset.FORMAT_CSV,
    )

    alert = Alert.objects.create(
        recipient=manager,
        dataset=dataset,
        alert_type=Alert.TYPE_KPI_THRESHOLD,
        severity=Alert.SEVERITY_WARNING,
        message='Revenue threshold crossed.',
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    # 1. Generate & download report
    gen_resp = client.post(
        reverse('reports-generate'),
        {
            'dataset': dataset.id,
            'title': 'Q1 Revenue Summary',
            'report_type': 'KPI_REPORT',
            'file_format': 'CSV',
        },
        format='json',
    )
    assert gen_resp.status_code == 201
    report_id = gen_resp.data['id']

    dl_resp = client.get(reverse('reports-download', kwargs={'pk': report_id}))
    assert dl_resp.status_code == 200

    # 2. Alerts: unread count & mark read
    unread_resp = client.get(reverse('alerts-unread-count'))
    assert unread_resp.status_code == 200
    assert unread_resp.data['unread_count'] == 1

    mark_resp = client.post(reverse('alerts-mark-read', kwargs={'pk': alert.id}))
    assert mark_resp.status_code == 200
    assert mark_resp.data['is_read'] is True

    # 3. Audit logs: Manager blocked (403), Admin allowed (200)
    assert client.get(reverse('audit-logs-list')).status_code == 403

    client.force_authenticate(user=admin)
    audit_resp = client.get(reverse('audit-logs-list'))
    assert audit_resp.status_code == 200
    assert audit_resp.data['count'] >= 1
