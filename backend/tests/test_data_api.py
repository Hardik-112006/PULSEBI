import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
import pandas as pd
import pytest
from rest_framework.test import APIClient

from core.models import DataSource, Role, User


@pytest.mark.django_db
def test_data_source_crud_and_connection_check():
    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    manager_role = Role.objects.create(code=Role.BUSINESS_MANAGER, name='Business Manager')
    analyst = User.objects.create_user(
        username='ds_analyst', email='ds_analyst@example.com', password='Password!123', role=analyst_role
    )
    manager = User.objects.create_user(
        username='ds_manager', email='ds_manager@example.com', password='Password!123', role=manager_role
    )

    client = APIClient()
    # Manager cannot create data source
    client.force_authenticate(user=manager)
    create_resp = client.post(
        reverse('data-sources-list'),
        {'name': 'API Feed', 'source_type': DataSource.TYPE_REST_API, 'connection_metadata': {'url': 'https://api.example.com'}},
        format='json',
    )
    assert create_resp.status_code == 403

    # Analyst creates data source & checks connection
    client.force_authenticate(user=analyst)
    create_resp = client.post(
        reverse('data-sources-list'),
        {'name': 'API Feed', 'source_type': DataSource.TYPE_REST_API, 'connection_metadata': {'url': 'https://api.example.com'}},
        format='json',
    )
    assert create_resp.status_code == 201
    source_id = create_resp.data['id']

    check_resp = client.post(reverse('data-sources-check-connection', kwargs={'pk': source_id}))
    assert check_resp.status_code == 200
    assert check_resp.data['connection_status'] == DataSource.STATUS_ACTIVE


@pytest.mark.django_db
def test_dataset_csv_and_excel_upload_preview_status_and_isolation(settings, tmp_path):
    settings.DATASETS_RAW_DIR = tmp_path / 'raw'
    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    analyst = User.objects.create_user(
        username='csv_analyst', email='csv_analyst@example.com', password='Password!123', role=analyst_role
    )
    other_analyst = User.objects.create_user(
        username='other_analyst', email='other@example.com', password='Password!123', role=analyst_role
    )

    client = APIClient()
    client.force_authenticate(user=analyst)

    # 1. Upload CSV
    csv_bytes = b'order_date,product,category,revenue,quantity\n2026-01-01,Laptop,Electronics,1200,1\n2026-01-02,Mouse,Accessories,50,2\n'
    csv_file = SimpleUploadedFile('sales.csv', csv_bytes, content_type='text/csv')
    upload_resp = client.post(
        reverse('datasets-upload'),
        {'file': csv_file, 'name': 'January Sales'},
        format='multipart',
    )
    assert upload_resp.status_code == 201
    dataset_id = upload_resp.data['id']
    assert upload_resp.data['row_count'] == 2
    assert upload_resp.data['column_count'] == 5

    # 2. Preview
    preview_resp = client.get(reverse('datasets-preview', kwargs={'pk': dataset_id}))
    assert preview_resp.status_code == 200
    assert preview_resp.data['total_rows'] == 2
    assert len(preview_resp.data['records']) == 2

    # 3. Processing status
    status_resp = client.get(reverse('datasets-processing-status', kwargs={'pk': dataset_id}))
    assert status_resp.status_code == 200
    assert status_resp.data['processing_status'] == 'PENDING'
    assert status_resp.data['latest_run']['status'] == 'QUEUED'

    # 4. Upload Excel
    excel_buf = io.BytesIO()
    pd.DataFrame({'product': ['Desk'], 'revenue': [450]}).to_excel(excel_buf, index=False)
    excel_buf.seek(0)
    excel_file = SimpleUploadedFile(
        'office.xlsx',
        excel_buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    excel_resp = client.post(
        reverse('datasets-upload'),
        {'file': excel_file, 'name': 'Office Sales'},
        format='multipart',
    )
    assert excel_resp.status_code == 201
    assert excel_resp.data['file_format'] == 'EXCEL'

    # 5. Another user cannot access analyst's dataset
    client.force_authenticate(user=other_analyst)
    unauth_preview = client.get(reverse('datasets-preview', kwargs={'pk': dataset_id}))
    assert unauth_preview.status_code == 404
