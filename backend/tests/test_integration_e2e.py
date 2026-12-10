from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
import pandas as pd
import pytest
from rest_framework.test import APIClient

from core.models import AIAnalytics, AIRecommendation, Alert, AuditLog, DataProcessingRun, Dataset, Report


@pytest.mark.django_db
def test_full_end_to_end_bi_workflow(settings, tmp_path):
    """Verify: Register -> Upload -> ETL -> KPIs -> Forecast -> Anomalies -> Recs -> Report -> Alert."""
    settings.DATASETS_RAW_DIR = tmp_path / 'raw'
    settings.DATASETS_PROCESSED_DIR = tmp_path / 'processed'
    settings.REPORTS_DIR = tmp_path / 'reports'

    client = APIClient()

    # 1. Register & authenticate as Business Manager? Actually Data Analyst uploads & runs ETL,
    #    or Admin can execute the full workflow across all modules.
    reg_resp = client.post(
        reverse('auth-register'),
        {
            'username': 'e2e_analyst',
            'email': 'e2e@example.com',
            'password': 'StrongPassword!999',
            'password_confirm': 'StrongPassword!999',
            'role_code': 'DATA_ANALYST',
        },
        format='json',
    )
    assert reg_resp.status_code == 201
    access = reg_resp.data['tokens']['access']
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

    # 2. Upload dataset (14 days with a spike on day 14)
    dates = pd.date_range('2026-01-01', periods=14, freq='D')
    revs = [300.0 + i * 25 for i in range(13)] + [6000.0]
    df = pd.DataFrame(
        {
            'order_date': dates.strftime('%Y-%m-%d'),
            'order_id': [f'ORD-{i}' for i in range(14)],
            'customer_id': [f'C-{i % 5}' for i in range(14)],
            'product': ['Laptop'] * 10 + ['Monitor'] * 4,
            'category': ['Electronics'] * 14,
            'quantity': [2] * 13 + [30],
            'revenue': revs,
        }
    )
    csv_bytes = df.to_csv(index=False).encode('utf-8')
    up_resp = client.post(
        reverse('datasets-upload'),
        {'file': SimpleUploadedFile('e2e_sales.csv', csv_bytes, content_type='text/csv'), 'name': 'E2E Sales'},
        format='multipart',
    )
    assert up_resp.status_code == 201
    dataset_id = up_resp.data['id']

    # 3. Run ETL
    etl_resp = client.post(reverse('datasets-run-etl', kwargs={'pk': dataset_id}) + '?sync=true')
    assert etl_resp.status_code == 200
    assert etl_resp.data['status'] == DataProcessingRun.STATUS_SUCCESS

    # 4. KPI Calculation
    kpi_resp = client.get(reverse('dataset-kpis', kwargs={'dataset_id': dataset_id}))
    assert kpi_resp.status_code == 200
    assert kpi_resp.data['kpis']['total_orders'] == 14
    assert kpi_resp.data['kpis']['customer_count'] == 5

    # 5. ML Forecast
    fc_resp = client.post(
        reverse('ml-forecast', kwargs={'dataset_id': dataset_id}),
        {'target_metric': 'revenue', 'freq': 'D', 'horizon': 7},
        format='json',
    )
    assert fc_resp.status_code == 201
    assert len(fc_resp.data['results']['forecast']) == 7

    # 6. Anomaly Detection & Alert
    anom_resp = client.post(reverse('ml-anomalies', kwargs={'dataset_id': dataset_id}))
    assert anom_resp.status_code == 201
    assert Alert.objects.filter(dataset_id=dataset_id).exists()

    # 7. AI Recommendations
    rec_resp = client.post(reverse('ml-recommendations', kwargs={'dataset_id': dataset_id}))
    assert rec_resp.status_code == 201
    assert AIRecommendation.objects.filter(analysis__dataset_id=dataset_id).exists()

    # 8. Grounded AI Assistant
    chat_resp = client.post(
        reverse('assistant-chat'),
        {'dataset_id': dataset_id, 'question': 'What are the top-selling products?'},
        format='json',
    )
    assert chat_resp.status_code == 200
    assert 'Laptop' in chat_resp.data['answer']

    # 9. Verify DB persistence & AuditLogs
    assert Dataset.objects.filter(pk=dataset_id, processing_status=Dataset.STATUS_COMPLETED).exists()
    assert AIAnalytics.objects.filter(dataset_id=dataset_id).count() >= 3
    assert AuditLog.objects.filter(entity='Dataset').exists()
