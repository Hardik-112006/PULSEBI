from typing import Any

import numpy as np
import pandas as pd

from .forecasting import _find_col, prepare_time_series


def analyze_trends(df: pd.DataFrame, freq: str = 'M') -> dict[str, Any]:
    """Identify revenue/sales trends, seasonality hints, product shifts, and customer metrics."""
    ts = prepare_time_series(df, target_metric='revenue', freq=freq)
    values = ts['value'].to_numpy(dtype=float)

    if len(values) < 2:
        direction = 'insufficient_data'
        slope = 0.0
        growth_pct = None
    else:
        x = np.arange(len(values), dtype=float)
        slope = float(np.polyfit(x, values, 1)[0])
        first_val, last_val = float(values[0]), float(values[-1])
        growth_pct = round(((last_val - first_val) / first_val) * 100, 2) if first_val != 0 else None
        if slope > 0.01 * max(1.0, float(np.mean(values))):
            direction = 'increasing'
        elif slope < -0.01 * max(1.0, float(np.mean(values))):
            direction = 'decreasing'
        else:
            direction = 'stable'

    # Seasonal pattern check if >= 6 periods
    seasonality = None
    if len(ts) >= 6:
        ts['month'] = ts['period'].dt.month
        monthly_means = ts.groupby('month')['value'].mean()
        if len(monthly_means) >= 3 and float(monthly_means.mean()) > 0:
            cv = float(monthly_means.std() / monthly_means.mean())
            seasonality = {
                'detected': cv >= 0.15,
                'variation_coefficient': round(cv, 3),
                'peak_month': int(monthly_means.idxmax()),
            }

    # Product performance shifts (first half vs second half)
    date_col = _find_col(df, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    product_col = _find_col(df, ('product', 'product_name', 'item', 'sku'))
    revenue_col = _find_col(df, ('revenue', 'total_revenue', 'amount', 'sales_amount'))
    customer_col = _find_col(df, ('customer_id', 'customer', 'customer_name', 'client_id'))

    product_changes: list[dict[str, Any]] = []
    if date_col and product_col and revenue_col:
        work = df[[date_col, product_col, revenue_col]].copy()
        work[date_col] = pd.to_datetime(work[date_col], errors='coerce')
        work[revenue_col] = pd.to_numeric(work[revenue_col], errors='coerce').fillna(0.0)
        work = work.dropna(subset=[date_col]).sort_values(date_col)
        if len(work) >= 4:
            midpoint = work[date_col].iloc[len(work) // 2]
            first_half = work[work[date_col] < midpoint].groupby(product_col)[revenue_col].sum()
            second_half = work[work[date_col] >= midpoint].groupby(product_col)[revenue_col].sum()
            all_prods = set(first_half.index).union(set(second_half.index))
            for prod in sorted(all_prods):
                prev_v = float(first_half.get(prod, 0.0))
                curr_v = float(second_half.get(prod, 0.0))
                delta = round(curr_v - prev_v, 2)
                product_changes.append(
                    {
                        'product': str(prod),
                        'previous_period_revenue': round(prev_v, 2),
                        'current_period_revenue': round(curr_v, 2),
                        'change': delta,
                    }
                )
            product_changes.sort(key=lambda x: x['change'], reverse=True)

    customer_behavior = None
    if customer_col:
        counts = df[customer_col].dropna().value_counts()
        total_customers = int(len(counts))
        repeat_customers = int((counts > 1).sum())
        customer_behavior = {
            'unique_customers': total_customers,
            'repeat_customers': repeat_customers,
            'repeat_rate_pct': round((repeat_customers / total_customers) * 100, 2)
            if total_customers > 0
            else 0.0,
        }

    return {
        'trend_direction': direction,
        'slope_per_period': round(slope, 2),
        'growth_rate_pct': growth_pct,
        'seasonality': seasonality,
        'product_changes': product_changes[:10],
        'customer_behavior': customer_behavior,
        'periods': [
            {'period': r['period'].strftime('%Y-%m-%d'), 'value': round(float(r['value']), 2)}
            for _, r in ts.iterrows()
        ],
    }
