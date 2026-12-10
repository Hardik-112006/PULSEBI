from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from .forecasting import _find_col


def detect_anomalies(df: pd.DataFrame) -> dict[str, Any]:
    """Detect unusual spikes/drops in revenue, sales, order volume, and products."""
    date_col = _find_col(df, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    revenue_col = _find_col(df, ('revenue', 'total_revenue', 'amount', 'sales_amount'))
    sales_col = _find_col(df, ('quantity', 'sales', 'units_sold', 'qty'))
    order_col = _find_col(df, ('order_id', 'invoice_id', 'transaction_id'))
    product_col = _find_col(df, ('product', 'product_name', 'item', 'sku'))

    anomalies: list[dict[str, Any]] = []

    if date_col and (revenue_col or sales_col):
        work = df.copy()
        work[date_col] = pd.to_datetime(work[date_col], errors='coerce')
        work = work.dropna(subset=[date_col])

        if not work.empty:
            agg_dict: dict[str, Any] = {}
            if revenue_col:
                work[revenue_col] = pd.to_numeric(work[revenue_col], errors='coerce').fillna(0.0)
                agg_dict[revenue_col] = 'sum'
            if sales_col:
                work[sales_col] = pd.to_numeric(work[sales_col], errors='coerce').fillna(0.0)
                agg_dict[sales_col] = 'sum'
            if order_col:
                agg_dict[order_col] = 'nunique'

            daily = work.groupby(work[date_col].dt.strftime('%Y-%m-%d')).agg(agg_dict).sort_index()
            if not order_col:
                daily['_orders'] = work.groupby(work[date_col].dt.strftime('%Y-%m-%d')).size()

            numeric_cols = list(daily.columns)
            if len(daily) >= 8:
                iso = IsolationForest(contamination=0.1, random_state=42)
                labels = iso.fit_predict(daily[numeric_cols].to_numpy())
                anomaly_dates = daily.index[labels == -1]
            else:
                # Statistical z-score fallback for shorter series
                anomaly_dates = []
                for col in numeric_cols:
                    vals = daily[col].to_numpy(dtype=float)
                    std = float(np.std(vals))
                    if std > 0:
                        z = np.abs((vals - float(np.mean(vals))) / std)
                        for idx_dt in daily.index[z > 2.0]:
                            if idx_dt not in anomaly_dates:
                                anomaly_dates.append(idx_dt)

            for dt_str in anomaly_dates:
                row = daily.loc[dt_str]
                primary_col = revenue_col or sales_col or numeric_cols[0]
                detected = float(row[primary_col])
                baseline = float(daily[primary_col].median())
                std = float(daily[primary_col].std()) if len(daily) > 1 else 0.0
                z_score = abs(detected - baseline) / std if std > 0 else 0.0

                if primary_col == revenue_col:
                    a_type = 'REVENUE_SPIKE' if detected >= baseline else 'REVENUE_DROP'
                    metric_name = 'revenue'
                elif primary_col == sales_col:
                    a_type = 'SALES_SPIKE' if detected >= baseline else 'SALES_DROP'
                    metric_name = 'sales'
                else:
                    a_type = 'ORDER_VOLUME_ANOMALY'
                    metric_name = 'orders'

                severity = 'CRITICAL' if z_score >= 3.0 else 'HIGH' if z_score >= 2.0 else 'WARNING'
                anomalies.append(
                    {
                        'anomaly_type': a_type,
                        'affected_metric': metric_name,
                        'detected_value': round(detected, 2),
                        'expected_value': round(baseline, 2),
                        'severity': severity,
                        'detection_date': str(dt_str),
                        'explanation': (
                            f'{metric_name.title()} on {dt_str} was {detected:.2f} vs. '
                            f'median baseline {baseline:.2f}.'
                        ),
                    }
                )

    # Product-level outlier check
    if product_col and revenue_col:
        prod_rev = (
            df.assign(_rev=pd.to_numeric(df[revenue_col], errors='coerce').fillna(0.0))
            .groupby(product_col)['_rev']
            .sum()
        )
        if len(prod_rev) >= 4:
            median_p = float(prod_rev.median())
            std_p = float(prod_rev.std())
            if std_p > 0:
                for prod_name, val in prod_rev.items():
                    if abs(float(val) - median_p) / std_p >= 2.2:
                        anomalies.append(
                            {
                                'anomaly_type': 'PRODUCT_PERFORMANCE_ANOMALY',
                                'affected_metric': f'product:{prod_name}',
                                'detected_value': round(float(val), 2),
                                'expected_value': round(median_p, 2),
                                'severity': 'WARNING',
                                'detection_date': 'overall',
                                'explanation': (
                                    f'Product "{prod_name}" revenue ({float(val):.2f}) deviates '
                                    f'significantly from product median ({median_p:.2f}).'
                                ),
                            }
                        )

    return {
        'model_name': 'IsolationForest + StatisticalBaseline',
        'anomaly_count': len(anomalies),
        'anomalies': anomalies,
    }
