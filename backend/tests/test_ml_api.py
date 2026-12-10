from django.urls import reverse
import pandas as pd
import pytest
from rest_framework.test import APIClient

from core.models import AIAnalytics, AIRecommendation, Alert, Dataset, Role, User


@pytest.mark.django_db
def test_ml_forecast_anomalies_root_cause_recommendations_and_chat_apis(tmp_path):
    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    manager_role = Role.objects.create(code=Role.BUSINESS_MANAGER, name='Business Manager')
    analyst = User.objects.create_user(
        username='ml_analyst', email='ml@example.com', password='Password!123', role=analyst_role
    )
    manager = User.objects.create_user(
        username='ml_manager', email='ml_mgr@example.com', password='Password!123', role=manager_role
    )

    dates = pd.date_range('2026-01-01', periods=14, freq='D')
    revs = [200.0 + i * 20 for i in range(13)] + [5000.0]
    df = pd.DataFrame(
        {
            'order_date': dates.strftime('%Y-%m-%d'),
            'product': ['Laptop'] * 14,
            'category': ['Electronics'] * 14,
            'quantity': [2] * 13 + [40],
            'revenue': revs,
        }
    )
    csv_path = tmp_path / 'ml_sales.csv'
    df.to_csv(csv_path, index=False)

    dataset = Dataset.objects.create(
        name='ML Retail Dataset',
        owner=analyst,
        raw_file_path=str(csv_path),
        processed_file_path=str(csv_path),
        file_format=Dataset.FORMAT_CSV,
        processing_status=Dataset.STATUS_COMPLETED,
    )

    client = APIClient()
    client.force_authenticate(user=analyst)

    # 1. Run Revenue Forecast
    fc_resp = client.post(
        reverse('ml-forecast', kwargs={'dataset_id': dataset.id}),
        {'target_metric': 'revenue', 'freq': 'D', 'horizon': 7},
        format='json',
    )
    assert fc_resp.status_code == 201
    assert len(fc_resp.data['results']['forecast']) == 7
    assert 'RMSE' in fc_resp.data['metrics']

    # 2. Run Anomaly Detection (creates Alert for Analyst and active Business Managers)
    anom_resp = client.post(reverse('ml-anomalies', kwargs={'dataset_id': dataset.id}))
    assert anom_resp.status_code == 201
    assert anom_resp.data['results']['anomaly_count'] >= 1
    assert Alert.objects.filter(recipient=analyst, alert_type=Alert.TYPE_ANOMALY).exists()
    assert Alert.objects.filter(recipient=manager, alert_type=Alert.TYPE_ANOMALY).exists()

    # 3. Run Root Cause Analysis
    rc_resp = client.post(reverse('ml-root-cause', kwargs={'dataset_id': dataset.id}))
    assert rc_resp.status_code == 201
    assert rc_resp.data['results']['status'] == 'completed'

    # 4. Generate Recommendations
    rec_resp = client.post(reverse('ml-recommendations', kwargs={'dataset_id': dataset.id}))
    assert rec_resp.status_code == 201
    assert len(rec_resp.data) >= 1

    # 5. Grounded AI Chat Assistant
    chat_resp = client.post(
        reverse('assistant-chat'),
        {'dataset_id': dataset.id, 'question': "Predict next month's sales."},
        format='json',
    )
    assert chat_resp.status_code == 200
    assert chat_resp.data['grounded'] is True
    assert 'RMSE' in chat_resp.data['answer']

    # 6. Repeated ML runs update existing records instead of creating duplicates
    initial_fc_id = fc_resp.data['id']
    initial_rec_count = AIRecommendation.objects.filter(analysis__dataset=dataset).count()
    initial_ai_count = AIAnalytics.objects.filter(dataset=dataset).count()

    fc_resp_2 = client.post(
        reverse('ml-forecast', kwargs={'dataset_id': dataset.id}),
        {'target_metric': 'revenue', 'freq': 'D', 'horizon': 10},
        format='json',
    )
    assert fc_resp_2.status_code == 201
    assert fc_resp_2.data['id'] == initial_fc_id
    assert len(fc_resp_2.data['results']['forecast']) == 10

    # Different analysis context (sales vs revenue) creates a separate record
    sales_fc_resp = client.post(
        reverse('ml-forecast', kwargs={'dataset_id': dataset.id}),
        {'target_metric': 'sales', 'freq': 'D', 'horizon': 5},
        format='json',
    )
    assert sales_fc_resp.status_code == 201
    assert sales_fc_resp.data['id'] != initial_fc_id

    # Re-running anomalies, root-cause, and recommendations must not duplicate rows
    client.post(reverse('ml-anomalies', kwargs={'dataset_id': dataset.id}))
    client.post(reverse('ml-root-cause', kwargs={'dataset_id': dataset.id}))
    client.post(reverse('ml-recommendations', kwargs={'dataset_id': dataset.id}))

    assert AIAnalytics.objects.filter(dataset=dataset).count() == initial_ai_count + 1  # +1 for sales context
    assert AIRecommendation.objects.filter(analysis__dataset=dataset).count() == initial_rec_count

    # Different dataset gets its own separate AIAnalytics records
    dataset_2 = Dataset.objects.create(
        name='ML Retail Dataset 2',
        owner=analyst,
        raw_file_path=str(csv_path),
        processed_file_path=str(csv_path),
        file_format=Dataset.FORMAT_CSV,
        processing_status=Dataset.STATUS_COMPLETED,
    )
    ds2_fc = client.post(
        reverse('ml-forecast', kwargs={'dataset_id': dataset_2.id}),
        {'target_metric': 'revenue', 'freq': 'D', 'horizon': 7},
        format='json',
    )
    assert ds2_fc.status_code == 201
    assert ds2_fc.data['id'] != initial_fc_id
