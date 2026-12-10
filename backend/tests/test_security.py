from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from core.models import Dataset, Role, User


@pytest.mark.django_db
def test_unauthenticated_requests_blocked_across_protected_endpoints():
    client = APIClient()
    protected_urls = [
        reverse('datasets-list'),
        reverse('data-sources-list'),
        reverse('dashboards-list'),
        reverse('recommendations-list'),
        reverse('reports-list'),
        reverse('alerts-list'),
        reverse('audit-logs-list'),
        reverse('admin-users-list'),
    ]
    for url in protected_urls:
        assert client.get(url).status_code == 401

    assert client.post(reverse('assistant-chat'), {'question': 'hello'}, format='json').status_code == 401


@pytest.mark.django_db
def test_file_upload_validation_and_sensitive_field_exclusion(settings, tmp_path):
    settings.DATASETS_RAW_DIR = tmp_path / 'raw'
    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    user = User.objects.create_user(
        username='sec_user', email='sec@example.com', password='Password!123', role=analyst_role
    )

    client = APIClient()
    # Login response must never expose password hash
    login_resp = client.post(
        reverse('auth-login'),
        {'username': 'sec_user', 'password': 'Password!123'},
        format='json',
    )
    assert login_resp.status_code == 200
    assert 'password' not in login_resp.data['user']

    client.force_authenticate(user=user)

    # Disallowed executable/script extension must be rejected
    bad_file = SimpleUploadedFile('malware.py', b'import os', content_type='text/x-python')
    resp_ext = client.post(reverse('datasets-upload'), {'file': bad_file}, format='multipart')
    assert resp_ext.status_code == 400

    # Empty CSV must be rejected
    empty_file = SimpleUploadedFile('empty.csv', b'', content_type='text/csv')
    resp_empty = client.post(reverse('datasets-upload'), {'file': empty_file}, format='multipart')
    assert resp_empty.status_code == 400


@pytest.mark.django_db
def test_cross_user_dataset_and_ml_isolation(tmp_path):
    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    owner = User.objects.create_user(
        username='owner_u', email='owner_u@example.com', password='Password!123', role=analyst_role
    )
    attacker = User.objects.create_user(
        username='attacker_u', email='attacker_u@example.com', password='Password!123', role=analyst_role
    )

    csv_path = tmp_path / 'secret.csv'
    csv_path.write_text('order_date,revenue\n2026-01-01,1000\n', encoding='utf-8')
    dataset = Dataset.objects.create(
        name='Confidential Sales',
        owner=owner,
        raw_file_path=str(csv_path),
        file_format=Dataset.FORMAT_CSV,
    )

    client = APIClient()
    client.force_authenticate(user=attacker)

    assert client.get(reverse('dataset-kpis', kwargs={'dataset_id': dataset.id})).status_code == 404
    assert client.post(reverse('ml-forecast', kwargs={'dataset_id': dataset.id})).status_code == 404
    assert client.post(reverse('ml-anomalies', kwargs={'dataset_id': dataset.id})).status_code == 404
    assert (
        client.post(
            reverse('assistant-chat'),
            {'dataset_id': dataset.id, 'question': 'Total revenue?'},
            format='json',
        ).status_code
        == 404
    )
