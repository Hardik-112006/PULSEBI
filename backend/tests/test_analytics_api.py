from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from core.models import AIAnalytics, AIRecommendation, Dataset, Role, User


@pytest.mark.django_db
def test_dashboard_and_kpi_analytics_apis(tmp_path):
    analyst_role = Role.objects.create(code=Role.DATA_ANALYST, name='Data Analyst')
    analyst = User.objects.create_user(
        username='kpi_analyst', email='kpi@example.com', password='Password!123', role=analyst_role
    )

    csv_path = tmp_path / 'kpi_sales.csv'
    csv_path.write_text(
        'order_date,order_id,customer_id,product,category,revenue,quantity\n'
        '2026-01-10,101,C1,Laptop,Electronics,1000,1\n'
        '2026-02-15,102,C2,Chair,Furniture,500,2\n'
        '2026-02-20,103,C1,Phone,Electronics,1500,1\n',
        encoding='utf-8',
    )

    dataset = Dataset.objects.create(
        name='KPI Sales',
        owner=analyst,
        raw_file_path=str(csv_path),
        file_format=Dataset.FORMAT_CSV,
    )

    analysis = AIAnalytics.objects.create(
        dataset=dataset,
        triggered_by=analyst,
        analysis_type=AIAnalytics.TYPE_SALES_FORECAST,
        model_name='LinearRegression',
        metrics={'MAE': 12.0, 'RMSE': 15.0, 'R2': 0.91},
        results={'next_month_sales': 3200},
    )
    AIRecommendation.objects.create(
        analysis=analysis,
        title='Expand Electronics stock',
        recommendation_text='Electronics grew 50% MoM.',
        priority=AIRecommendation.PRIORITY_HIGH,
    )

    client = APIClient()
    client.force_authenticate(user=analyst)

    # 1. KPI summary (note: cost/profit not in CSV -> must be None, never fabricated)
    kpi_resp = client.get(reverse('dataset-kpis', kwargs={'dataset_id': dataset.id}))
    assert kpi_resp.status_code == 200
    assert kpi_resp.data['kpis']['total_revenue'] == 3000.0
    assert kpi_resp.data['kpis']['total_sales'] == 4.0
    assert kpi_resp.data['kpis']['total_orders'] == 3
    assert kpi_resp.data['kpis']['customer_count'] == 2
    assert kpi_resp.data['kpis']['profit'] is None
    assert 'profit' in kpi_resp.data['unavailable_kpis']

    # 2. Category filter
    cat_resp = client.get(
        reverse('dataset-kpis', kwargs={'dataset_id': dataset.id}),
        {'category': 'Electronics'},
    )
    assert cat_resp.status_code == 200
    assert cat_resp.data['kpis']['total_revenue'] == 2500.0

    # 3. Trends
    trend_resp = client.get(reverse('dataset-trends', kwargs={'dataset_id': dataset.id}))
    assert trend_resp.status_code == 200
    assert trend_resp.data['trend_direction'] == 'increasing'

    # 4. Predictions & Recommendations
    pred_resp = client.get(reverse('dataset-predictions', kwargs={'dataset_id': dataset.id}))
    assert pred_resp.status_code == 200
    assert pred_resp.data['is_prediction'] is True
    assert pred_resp.data['count'] == 1

    rec_resp = client.get(reverse('recommendations-list'))
    assert rec_resp.status_code == 200
    assert rec_resp.data['count'] == 1

    # 5. Dashboard + Widget creation
    dash_resp = client.post(
        reverse('dashboards-list'),
        {'title': 'Q1 BI Board', 'description': 'Main board'},
        format='json',
    )
    assert dash_resp.status_code == 201
    dash_id = dash_resp.data['id']

    widget_resp = client.post(
        reverse('dashboard-widgets-list'),
        {
            'dashboard': dash_id,
            'dataset': dataset.id,
            'title': 'Revenue Line',
            'widget_type': 'LINE_CHART',
            'display_order': 1,
        },
        format='json',
    )
    assert widget_resp.status_code == 201
