import pandas as pd

from ml_engine.models.root_cause import analyze_root_cause


def test_root_cause_attributes_category_and_region_drops():
    df = pd.DataFrame(
        {
            'order_date': ['2026-01-01', '2026-01-05', '2026-02-01', '2026-02-05'],
            'category': ['Electronics', 'Furniture', 'Electronics', 'Furniture'],
            'region': ['North', 'South', 'North', 'South'],
            'product': ['Laptop', 'Chair', 'Laptop', 'Chair'],
            'revenue': [2000.0, 500.0, 400.0, 500.0],
        }
    )

    res = analyze_root_cause(df)
    assert res['status'] == 'completed'
    assert res['period_comparison']['revenue_delta'] == -1600.0
    assert any(
        f['dimension'] == 'category' and f['segment'] == 'Electronics' and f['revenue_delta'] == -1600.0
        for f in res['contributing_factors']
    )
    assert 'causal' in res['causation_disclaimer'].lower()
