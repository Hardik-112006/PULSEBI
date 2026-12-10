from typing import Any

import pandas as pd

from .forecasting import _find_col


def _dimension_contributions(
    prev_df: pd.DataFrame,
    curr_df: pd.DataFrame,
    dim_col: str,
    revenue_col: str,
    dimension_name: str,
) -> list[dict[str, Any]]:
    prev_grp = prev_df.groupby(dim_col)[revenue_col].sum()
    curr_grp = curr_df.groupby(dim_col)[revenue_col].sum()
    keys = set(prev_grp.index).union(set(curr_grp.index))
    items = []
    for k in keys:
        p_val = float(prev_grp.get(k, 0.0))
        c_val = float(curr_grp.get(k, 0.0))
        delta = round(c_val - p_val, 2)
        items.append(
            {
                'dimension': dimension_name,
                'segment': str(k),
                'previous_revenue': round(p_val, 2),
                'current_revenue': round(c_val, 2),
                'revenue_delta': delta,
                'direction': 'positive_contributor' if delta >= 0 else 'negative_contributor',
            }
        )
    items.sort(key=lambda x: abs(x['revenue_delta']), reverse=True)
    return items


def analyze_root_cause(df: pd.DataFrame) -> dict[str, Any]:
    """Compare current vs. previous period and attribute measurable contributing factors."""
    date_col = _find_col(df, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    revenue_col = _find_col(df, ('revenue', 'total_revenue', 'amount', 'sales_amount'))
    sales_col = _find_col(df, ('quantity', 'sales', 'units_sold', 'qty'))
    category_col = _find_col(df, ('category', 'product_category', 'department'))
    region_col = _find_col(df, ('region', 'territory', 'country', 'state'))
    product_col = _find_col(df, ('product', 'product_name', 'item', 'sku'))

    if not date_col or not revenue_col:
        return {
            'status': 'insufficient_columns',
            'message': 'Root cause analysis requires recognizable date and revenue columns.',
            'contributing_factors': [],
        }

    work = df.copy()
    work[date_col] = pd.to_datetime(work[date_col], errors='coerce')
    work[revenue_col] = pd.to_numeric(work[revenue_col], errors='coerce').fillna(0.0)
    if sales_col:
        work[sales_col] = pd.to_numeric(work[sales_col], errors='coerce').fillna(0.0)
    work = work.dropna(subset=[date_col]).sort_values(date_col)

    if len(work) < 4:
        return {
            'status': 'insufficient_data',
            'message': 'At least 4 dated records are required to compare periods.',
            'contributing_factors': [],
        }

    midpoint = work[date_col].iloc[len(work) // 2]
    prev_df = work[work[date_col] < midpoint]
    curr_df = work[work[date_col] >= midpoint]

    if prev_df.empty or curr_df.empty:
        half = len(work) // 2
        prev_df = work.iloc[:half]
        curr_df = work.iloc[half:]

    prev_rev = float(prev_df[revenue_col].sum())
    curr_rev = float(curr_df[revenue_col].sum())
    rev_delta = round(curr_rev - prev_rev, 2)
    rev_pct = round((rev_delta / prev_rev) * 100, 2) if prev_rev != 0 else None

    prev_orders = int(len(prev_df))
    curr_orders = int(len(curr_df))
    prev_aov = round(prev_rev / prev_orders, 2) if prev_orders > 0 else 0.0
    curr_aov = round(curr_rev / curr_orders, 2) if curr_orders > 0 else 0.0

    factors: list[dict[str, Any]] = []
    if category_col:
        factors.extend(_dimension_contributions(prev_df, curr_df, category_col, revenue_col, 'category')[:5])
    if region_col:
        factors.extend(_dimension_contributions(prev_df, curr_df, region_col, revenue_col, 'region')[:5])
    if product_col:
        factors.extend(_dimension_contributions(prev_df, curr_df, product_col, revenue_col, 'product')[:5])

    factors.sort(key=lambda x: abs(x['revenue_delta']), reverse=True)

    return {
        'status': 'completed',
        'period_comparison': {
            'previous_revenue': round(prev_rev, 2),
            'current_revenue': round(curr_rev, 2),
            'revenue_delta': rev_delta,
            'revenue_change_pct': rev_pct,
            'previous_orders': prev_orders,
            'current_orders': curr_orders,
            'previous_aov': prev_aov,
            'current_aov': curr_aov,
        },
        'contributing_factors': factors[:10],
        'causation_disclaimer': (
            'Contributing factors reflect observed segment-level variance and correlation across '
            'periods; they do not prove external causal mechanisms without controlled experiments.'
        ),
    }
