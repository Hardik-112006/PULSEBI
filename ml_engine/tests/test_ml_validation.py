import pandas as pd
import pytest

from ml_engine.models.forecasting import prepare_time_series, run_forecast


def test_chronological_split_and_missing_dates_handling():
    # Intentionally omit intermediate dates to verify continuous resampling
    df = pd.DataFrame(
        {
            'order_date': [
                '2026-01-01',
                '2026-01-02',
                '2026-01-04',
                '2026-01-06',
                '2026-01-08',
                '2026-01-10',
                '2026-01-12',
            ],
            'revenue': [100, 120, 140, 160, 180, 200, 220],
        }
    )

    ts = prepare_time_series(df, target_metric='revenue', freq='D')
    assert len(ts) == 12  # Continuous Jan 1 -> Jan 12
    assert ts.loc[ts['period'] == '2026-01-03', 'value'].iloc[0] == 0.0

    res = run_forecast(df, target_metric='revenue', freq='D', horizon=4)
    assert res['train_periods'] + res['test_periods'] == len(res['historical'])
    assert res['forecast'][0]['period'] > res['historical'][-1]['period']
    assert res['metrics']['MAE'] >= 0
    assert res['metrics']['RMSE'] >= 0


def test_forecast_error_handling_for_missing_columns_and_empty_df():
    with pytest.raises(ValueError):
        run_forecast(pd.DataFrame({'product': ['A'], 'revenue': [100]}))

    with pytest.raises(ValueError):
        run_forecast(pd.DataFrame({'order_date': ['2026-01-01'], 'product': ['A']}), target_metric='revenue')

    with pytest.raises(ValueError):
        run_forecast(pd.DataFrame(columns=['order_date', 'revenue']))
