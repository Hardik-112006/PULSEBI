from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def _find_col(df: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    lookup = {str(c).strip().lower(): c for c in df.columns}
    for cand in candidates:
        if cand in lookup:
            return lookup[cand]
    return None


def prepare_time_series(
    df: pd.DataFrame,
    target_metric: str = 'revenue',
    freq: str = 'D',
) -> pd.DataFrame:
    """Aggregate business transactions into a continuous time series."""
    date_col = _find_col(df, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    if not date_col:
        raise ValueError('Dataset does not contain a recognizable date column.')

    if target_metric == 'sales':
        target_col = _find_col(df, ('quantity', 'sales', 'units_sold', 'qty'))
    else:
        target_col = _find_col(df, ('revenue', 'total_revenue', 'amount', 'sales_amount'))

    if not target_col:
        raise ValueError(f'Dataset does not contain a column for "{target_metric}".')

    work = df[[date_col, target_col]].copy()
    work[date_col] = pd.to_datetime(work[date_col], errors='coerce')
    work[target_col] = pd.to_numeric(work[target_col], errors='coerce')
    work = work.dropna(subset=[date_col, target_col])

    if work.empty:
        raise ValueError('No valid dated numeric records available for forecasting.')

    pandas_freq = {'D': 'D', 'W': 'W-MON', 'M': 'ME'}.get(freq.upper(), 'D')
    ts = (
        work.set_index(date_col)[target_col]
        .resample(pandas_freq)
        .sum()
        .fillna(0.0)
        .reset_index()
    )
    ts.columns = ['period', 'value']
    return ts.sort_values('period').reset_index(drop=True)


def _build_features(ts: pd.DataFrame) -> pd.DataFrame:
    feat = pd.DataFrame(index=ts.index)
    feat['t'] = np.arange(len(ts), dtype=float)
    feat['month'] = ts['period'].dt.month.astype(float)
    feat['dayofweek'] = ts['period'].dt.day_of_week.astype(float)
    feat['lag_1'] = ts['value'].shift(1).bfill()
    feat['lag_2'] = ts['value'].shift(2).bfill()
    feat['rolling_3'] = ts['value'].shift(1).rolling(3, min_periods=1).mean().bfill()
    return feat


def _evaluate(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float | None]:
    mae = round(float(mean_absolute_error(y_true, y_pred)), 4)
    rmse = round(float(root_mean_squared_error(y_true, y_pred)), 4)
    r2 = round(float(r2_score(y_true, y_pred)), 4) if len(y_true) >= 2 and np.var(y_true) > 0 else None
    return {'MAE': mae, 'RMSE': rmse, 'R2': r2}


def run_forecast(
    df: pd.DataFrame,
    target_metric: str = 'revenue',
    freq: str = 'D',
    horizon: int = 14,
) -> dict[str, Any]:
    """Train and compare baseline/ML forecasting models using chronological split."""
    ts = prepare_time_series(df, target_metric=target_metric, freq=freq)
    n = len(ts)
    if n < 6:
        raise ValueError(
            f'Insufficient time-series periods ({n}) for chronological train/test split; at least 6 periods required.'
        )

    test_size = max(2, int(round(n * 0.2)))
    if n - test_size < 4:
        test_size = 2

    features = _build_features(ts)
    X_train, X_test = features.iloc[:-test_size], features.iloc[-test_size:]
    y_train, y_test = ts['value'].iloc[:-test_size].to_numpy(), ts['value'].iloc[-test_size:].to_numpy()

    candidates: dict[str, dict[str, Any]] = {}

    # 1. Moving Average Baseline
    ma_window = min(3, len(y_train))
    ma_pred_val = float(np.mean(y_train[-ma_window:]))
    ma_preds = np.full(shape=len(y_test), fill_value=ma_pred_val)
    candidates['MovingAverageBaseline'] = {
        'metrics': _evaluate(y_test, ma_preds),
        'residuals': y_test - ma_preds,
    }

    # 2. Ridge Regression
    ridge = Pipeline([('scaler', StandardScaler()), ('model', Ridge(alpha=1.0))])
    ridge.fit(X_train, y_train)
    ridge_preds = ridge.predict(X_test)
    candidates['RidgeRegression'] = {
        'metrics': _evaluate(y_test, ridge_preds),
        'residuals': y_test - ridge_preds,
        'estimator': ridge,
    }

    # 3. Random Forest Regressor
    rf = RandomForestRegressor(n_estimators=50, max_depth=4, random_state=42)
    rf.fit(X_train, y_train)
    rf_preds = rf.predict(X_test)
    candidates['RandomForestRegressor'] = {
        'metrics': _evaluate(y_test, rf_preds),
        'residuals': y_test - rf_preds,
        'estimator': rf,
    }

    best_name = min(candidates.keys(), key=lambda name: candidates[name]['metrics']['RMSE'])
    best_info = candidates[best_name]
    residual_std = float(np.std(best_info['residuals'])) if len(best_info['residuals']) > 1 else 0.0

    # Retrain selected model on full historical series for future forecasting
    history_values = list(ts['value'].astype(float))
    last_date = ts['period'].iloc[-1]
    step_delta = (
        pd.DateOffset(months=1)
        if freq.upper() == 'M'
        else pd.DateOffset(weeks=1)
        if freq.upper() == 'W'
        else pd.DateOffset(days=1)
    )

    if best_name != 'MovingAverageBaseline':
        full_model = best_info['estimator']
        full_model.fit(features, ts['value'].to_numpy())
    else:
        full_model = None

    forecast_points: list[dict[str, Any]] = []
    for step in range(1, horizon + 1):
        next_date = last_date + step_delta * step
        if full_model is None:
            pred = float(np.mean(history_values[-min(3, len(history_values)):]))
        else:
            row_feat = pd.DataFrame(
                [
                    {
                        't': float(len(history_values)),
                        'month': float(next_date.month),
                        'dayofweek': float(next_date.day_of_week),
                        'lag_1': float(history_values[-1]),
                        'lag_2': float(history_values[-2] if len(history_values) >= 2 else history_values[-1]),
                        'rolling_3': float(np.mean(history_values[-min(3, len(history_values)):])),
                    }
                ]
            )
            pred = float(full_model.predict(row_feat)[0])

        pred = max(0.0, pred)
        history_values.append(pred)
        margin = 1.96 * residual_std
        forecast_points.append(
            {
                'period': next_date.strftime('%Y-%m-%d'),
                'value': round(pred, 2),
                'lower_bound': round(max(0.0, pred - margin), 2),
                'upper_bound': round(pred + margin, 2),
            }
        )

    historical_points = [
        {'period': row['period'].strftime('%Y-%m-%d'), 'value': round(float(row['value']), 2)}
        for _, row in ts.iterrows()
    ]

    return {
        'target_metric': target_metric,
        'frequency': freq.upper(),
        'horizon': horizon,
        'selected_model': best_name,
        'metrics': best_info['metrics'],
        'candidate_evaluations': {
            name: info['metrics'] for name, info in candidates.items()
        },
        'train_periods': int(len(X_train)),
        'test_periods': int(len(X_test)),
        'historical': historical_points,
        'forecast': forecast_points,
        'limitations': (
            'Forecasts extrapolate historical patterns using time-indexed lag features; '
            'external shocks, promotions, or short histories reduce accuracy.'
        ),
    }
