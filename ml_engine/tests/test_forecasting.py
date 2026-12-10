import pandas as pd
import pytest

from ml_engine.models.forecasting import run_forecast


def test_sales_and_revenue_forecast_returns_separated_history_and_predictions():
    dates = pd.date_range('2026-01-01', periods=20, freq='D')
    df = pd.DataFrame(
        {
            'order_date': dates.strftime('%Y-%m-%d'),
            'revenue': [100 + i * 15 for i in range(20)],
            'quantity': [2 + (i % 4) for i in range(20)],
        }
    )

    rev_res = run_forecast(df, target_metric='revenue', freq='D', horizon=7)
    assert rev_res['selected_model'] in {
        'MovingAverageBaseline',
        'RidgeRegression',
        'RandomForestRegressor',
    }
    assert len(rev_res['historical']) == 20
    assert len(rev_res['forecast']) == 7
    assert 'MAE' in rev_res['metrics']
    assert 'RMSE' in rev_res['metrics']
    assert rev_res['forecast'][0]['period'] > rev_res['historical'][-1]['period']

    sales_res = run_forecast(df, target_metric='sales', freq='D', horizon=5)
    assert sales_res['target_metric'] == 'sales'
    assert len(sales_res['forecast']) == 5


def test_forecast_rejects_insufficient_history():
    df = pd.DataFrame({'order_date': ['2026-01-01', '2026-01-02'], 'revenue': [100, 120]})
    with pytest.raises(ValueError):
        run_forecast(df, target_metric='revenue', freq='D', horizon=5)
