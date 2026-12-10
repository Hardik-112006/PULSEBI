from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from core.models import Role, User


@pytest.mark.django_db
def test_admin_creates_analyst_and_manager_and_monitors_workflow(settings, tmp_path):
    settings.DATASETS_RAW_DIR = tmp_path / 'raw'
    settings.DATASETS_PROCESSED_DIR = tmp_path / 'processed'

    admin_role = Role.objects.create(code=Role.ADMIN, name='Admin')
    Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    Role.objects.create(code=Role.BUSINESS_MANAGER, name='Business Manager')

    admin = User.objects.create_user(
        username='super_admin', email='admin@novamart.local', password='Password!123', role=admin_role
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    # 1. Admin creates Analyst & Manager
    res_analyst = client.post(
        reverse('admin-users-list'),
        {
            'username': 'nm_analyst',
            'email': 'analyst@novamart.local',
            'password': 'StrongPassword!1',
            'full_name': 'Elena Vance',
            'department': 'Data Engineering',
            'role_code': 'DATA_ANALYST',
            'is_active': True,
        },
        format='json',
    )
    assert res_analyst.status_code == 201
    assert res_analyst.data['role']['code'] == 'DATA_ANALYST'

    res_manager = client.post(
        reverse('admin-users-list'),
        {
            'username': 'nm_manager',
            'email': 'manager@novamart.local',
            'password': 'StrongPassword!1',
            'full_name': 'Marcus Cole',
            'department': 'Executive',
            'role_code': 'BUSINESS_MANAGER',
            'is_active': True,
        },
        format='json',
    )
    assert res_manager.status_code == 201

    # Summary endpoint returns role counts
    sum_resp = client.get(reverse('admin-users-summary'))
    assert sum_resp.status_code == 200
    assert sum_resp.data['role_counts']['DATA_ANALYST'] == 1
    assert sum_resp.data['role_counts']['BUSINESS_MANAGER'] == 1

    # 2. Analyst logs in, imports NovaMart sales_transactions.csv, ETL completes
    analyst = User.objects.get(username='nm_analyst')
    client.force_authenticate(user=analyst)

    # Analyst cannot promote self via profile update
    prof_resp = client.patch(
        reverse('auth-profile'),
        {'department': 'Analytics', 'role_code': 'ADMIN'},
        format='json',
    )
    assert prof_resp.status_code == 200
    analyst.refresh_from_db()
    assert analyst.role.code == 'DATA_ANALYST'

    demo_resp = client.post(
        reverse('datasets-import-demo'),
        {'filename': 'sales_transactions.csv'},
        format='json',
    )
    assert demo_resp.status_code == 201
    dataset_id = demo_resp.data['id']
    assert demo_resp.data['processing_status'] == 'COMPLETED'

    # 3. Manager logs in and views KPIs, Quarterly Q1-Q4, and Matplotlib chart
    manager = User.objects.get(username='nm_manager')
    client.force_authenticate(user=manager)

    kpi_resp = client.get(reverse('dataset-kpis', kwargs={'dataset_id': dataset_id}))
    assert kpi_resp.status_code == 200
    # 1 returned order in sales_transactions.csv must be excluded (24 total -> 23 net)
    assert kpi_resp.data['returned_orders_excluded'] == 1
    assert kpi_resp.data['kpis']['total_orders'] == 23
    assert kpi_resp.data['kpis']['profit'] is not None
    assert len(kpi_resp.data['regional_breakdown']) == 4
    assert len(kpi_resp.data['kpi_improvements']) >= 3

    # Quarterly filter Q1 2026
    q1_resp = client.get(
        reverse('dataset-kpis', kwargs={'dataset_id': dataset_id}),
        {'year': 2026, 'quarter': 'Q1'},
    )
    assert q1_resp.status_code == 200
    assert q1_resp.data['kpis']['total_orders'] == 3
    assert q1_resp.data['kpis']['total_revenue'] == 6030.0

    # Quarterly analytics endpoint (Q1-Q4 + comparisons)
    q_analytics = client.get(
        reverse('dataset-quarterly', kwargs={'dataset_id': dataset_id}),
        {'year': 2026},
    )
    assert q_analytics.status_code == 200
    assert len(q_analytics.data['quarters']) == 4
    assert q_analytics.data['comparisons']['q1_vs_q2'] is not None

    # Static Matplotlib PNG chart
    chart_resp = client.get(
        reverse('dataset-chart', kwargs={'dataset_id': dataset_id}) + '?type=quarterly'
    )
    assert chart_resp.status_code == 200
    assert chart_resp.headers['Content-Type'] == 'image/png'

    # 4. Admin monitors system
    client.force_authenticate(user=admin)
    mon_resp = client.get(reverse('admin-monitoring'))
    assert mon_resp.status_code == 200
    assert mon_resp.data['datasets']['completed'] >= 1
