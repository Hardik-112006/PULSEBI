from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from core.models import Alert, Dataset, Role, User


@pytest.mark.django_db
def test_etl_api_handles_dirty_and_invalid_datasets(settings, tmp_path):
    settings.DATASETS_RAW_DIR = tmp_path / 'raw'
    settings.DATASETS_PROCESSED_DIR = tmp_path / 'processed'

    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    analyst = User.objects.create_user(
        username='etl_analyst', email='etl@example.com', password='Password!123', role=analyst_role
    )

    client = APIClient()
    client.force_authenticate(user=analyst)

    # 1. Upload dirty dataset with duplicates, currency strings, and a negative row
    dirty_bytes = (
        b'Order Date,product,category,qty,Total Revenue\n'
        b'2026/01/05,Laptop, electronics ,2,"$2,400.00"\n'
        b'2026/01/05,Laptop, electronics ,2,"$2,400.00"\n'
        b'2026-02-10,Chair,FURNITURE,-1,200\n'
    )
    upload_resp = client.post(
        reverse('datasets-upload'),
        {'file': SimpleUploadedFile('dirty.csv', dirty_bytes, content_type='text/csv'), 'name': 'Dirty Sales'},
        format='multipart',
    )
    assert upload_resp.status_code == 201
    dataset_id = upload_resp.data['id']

    # Run ETL synchronously for deterministic verification
    etl_resp = client.post(
        reverse('datasets-run-etl', kwargs={'pk': dataset_id}) + '?sync=true',
        {'required_fields': ['order_date', 'product', 'revenue']},
        format='json',
    )
    assert etl_resp.status_code == 200
    assert etl_resp.data['status'] == 'SUCCESS'
    assert etl_resp.data['rows_processed'] == 1
    assert etl_resp.data['rows_dropped'] == 2

    dataset = Dataset.objects.get(pk=dataset_id)
    assert dataset.processing_status == Dataset.STATUS_COMPLETED
    assert dataset.processed_file_path != ''
    assert dataset.raw_file_path != dataset.processed_file_path

    # Runs history endpoint
    runs_resp = client.get(reverse('datasets-runs', kwargs={'pk': dataset_id}))
    assert runs_resp.status_code == 200
    assert len(runs_resp.data) >= 2

    # 2. Invalid dataset (missing required column) triggers FAILED run + Alert
    incomplete_bytes = b'product,qty\nLaptop,2\n'
    bad_upload = client.post(
        reverse('datasets-upload'),
        {'file': SimpleUploadedFile('bad.csv', incomplete_bytes, content_type='text/csv'), 'name': 'Incomplete Sales'},
        format='multipart',
    )
    bad_id = bad_upload.data['id']
    bad_etl = client.post(
        reverse('datasets-run-etl', kwargs={'pk': bad_id}) + '?sync=true',
        {'required_fields': ['order_date', 'revenue']},
        format='json',
    )
    assert bad_etl.status_code == 200
    assert bad_etl.data['status'] == 'FAILED'
    assert Alert.objects.filter(recipient=analyst, alert_type=Alert.TYPE_ETL_FAILURE).exists()
