import pandas as pd

from ml_engine.models.anomaly import detect_anomalies
from ml_engine.models.trends import analyze_trends


def test_anomaly_detection_flags_revenue_spike():
    dates = pd.date_range('2026-01-01', periods=12, freq='D')
    revs = [100.0] * 11 + [5000.0]
    df = pd.DataFrame(
        {
            'order_date': dates.strftime('%Y-%m-%d'),
            'revenue': revs,
            'quantity': [2] * 11 + [50],
            'product': ['Widget'] * 12,
        }
    )

    res = detect_anomalies(df)
    assert res['anomaly_count'] >= 1
    spike = [a for a in res['anomalies'] if a['detection_date'] == '2026-01-12']
    assert len(spike) == 1
    assert spike[0]['anomaly_type'] == 'REVENUE_SPIKE'
    assert spike[0]['severity'] in ('HIGH', 'CRITICAL')


def test_trend_analysis_detects_increasing_trend_and_repeat_customers():
    dates = pd.date_range('2026-01-01', periods=6, freq='ME')
    df = pd.DataFrame(
        {
            'order_date': dates.strftime('%Y-%m-%d'),
            'revenue': [1000, 1200, 1400, 1700, 2000, 2400],
            'product': ['Laptop', 'Laptop', 'Mouse', 'Laptop', 'Mouse', 'Laptop'],
            'customer_id': ['C1', 'C1', 'C2', 'C3', 'C2', 'C1'],
        }
    )

    res = analyze_trends(df, freq='M')
    assert res['trend_direction'] == 'increasing'
    assert res['growth_rate_pct'] == 140.0
    assert res['customer_behavior']['unique_customers'] == 3
    assert res['customer_behavior']['repeat_customers'] == 2
