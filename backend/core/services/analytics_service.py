from pathlib import Path
from typing import Any

import pandas as pd

from core.models import Dataset

QUARTER_MONTHS = {
    'Q1': (1, 2, 3),
    'Q2': (4, 5, 6),
    'Q3': (7, 8, 9),
    'Q4': (10, 11, 12),
}


def _find_column(df: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    lower_map = {str(col).strip().lower(): col for col in df.columns}
    for candidate in candidates:
        if candidate in lower_map:
            return lower_map[candidate]
    return None


def _safe_growth_pct(current: float | None, previous: float | None) -> float | None:
    if current is None or previous is None or previous == 0:
        return None
    return round(((current - previous) / abs(previous)) * 100, 2)


def load_dataset_dataframe(dataset: Dataset) -> pd.DataFrame:
    file_path = Path(dataset.processed_file_path or dataset.raw_file_path)
    if not file_path.exists():
        raise FileNotFoundError(f'Dataset file not found: {file_path}')
    if file_path.suffix.lower() in ('.xlsx', '.xls'):
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


def _exclude_returned_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    status_col = _find_column(df, ('order_status', 'status', 'return_status'))
    returned_col = _find_column(df, ('is_returned', 'returned'))
    work = df.copy()
    excluded = 0

    if returned_col:
        mask = work[returned_col].astype(str).str.strip().str.lower().isin(('true', '1', 'yes'))
        excluded += int(mask.sum())
        work = work[~mask]
    elif status_col:
        mask = work[status_col].astype(str).str.strip().str.lower().isin(
            ('returned', 'cancelled', 'canceled', 'refunded')
        )
        excluded += int(mask.sum())
        work = work[~mask]

    return work, excluded


def apply_dataset_filters(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    product: str | None = None,
    region: str | None = None,
    year: str | int | None = None,
    quarter: str | None = None,
    month: str | int | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    filtered = df.copy()
    applied: dict[str, Any] = {}

    date_col = _find_column(filtered, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    if date_col and any([start_date, end_date, year, quarter, month]):
        parsed_dates = pd.to_datetime(filtered[date_col], errors='coerce')
        filtered = filtered.assign(_parsed_date=parsed_dates).dropna(subset=['_parsed_date'])

        if year:
            yr = int(year)
            filtered = filtered[filtered['_parsed_date'].dt.year == yr]
            applied['year'] = yr

        if quarter:
            q_norm = str(quarter).strip().upper()
            if q_norm in ('1', '2', '3', '4'):
                q_norm = f'Q{q_norm}'
            if q_norm in QUARTER_MONTHS:
                filtered = filtered[filtered['_parsed_date'].dt.month.isin(QUARTER_MONTHS[q_norm])]
                applied['quarter'] = q_norm

        if month:
            m_str = str(month).strip()
            if '-' in m_str:
                filtered = filtered[filtered['_parsed_date'].dt.strftime('%Y-%m') == m_str]
            else:
                filtered = filtered[filtered['_parsed_date'].dt.month == int(m_str)]
            applied['month'] = m_str

        if start_date:
            start_dt = pd.to_datetime(start_date, errors='raise')
            filtered = filtered[filtered['_parsed_date'] >= start_dt]
            applied['start_date'] = start_date
        if end_date:
            end_dt = pd.to_datetime(end_date, errors='raise')
            filtered = filtered[filtered['_parsed_date'] <= end_dt]
            applied['end_date'] = end_date

        filtered = filtered.drop(columns=['_parsed_date'])

    cat_col = _find_column(filtered, ('category', 'product_category', 'department'))
    if category and cat_col:
        filtered = filtered[filtered[cat_col].astype(str).str.lower() == category.strip().lower()]
        applied['category'] = category

    prod_col = _find_column(filtered, ('product', 'product_name', 'item', 'sku'))
    if product and prod_col:
        filtered = filtered[filtered[prod_col].astype(str).str.lower() == product.strip().lower()]
        applied['product'] = product

    reg_col = _find_column(filtered, ('region', 'territory', 'country', 'state'))
    if region and reg_col:
        filtered = filtered[filtered[reg_col].astype(str).str.lower() == region.strip().lower()]
        applied['region'] = region

    return filtered, applied


def _compute_metrics_block(df: pd.DataFrame) -> dict[str, Any]:
    revenue_col = _find_column(df, ('revenue', 'total_revenue', 'amount', 'sales_amount'))
    sales_col = _find_column(df, ('quantity', 'units_sold', 'sales', 'qty'))
    order_col = _find_column(df, ('order_id', 'invoice_id', 'transaction_id'))
    cost_col = _find_column(df, ('cost', 'total_cost', 'cogs'))
    profit_col = _find_column(df, ('profit', 'net_profit'))
    customer_col = _find_column(df, ('customer_id', 'customer', 'customer_name', 'client_id'))

    total_revenue = (
        round(float(pd.to_numeric(df[revenue_col], errors='coerce').sum()), 2)
        if revenue_col and len(df) > 0
        else (0.0 if revenue_col else None)
    )
    total_sales = (
        round(float(pd.to_numeric(df[sales_col], errors='coerce').sum()), 2)
        if sales_col and len(df) > 0
        else (0.0 if sales_col else None)
    )
    total_orders = int(df[order_col].nunique()) if order_col else int(len(df))
    aov = round(total_revenue / total_orders, 2) if total_revenue is not None and total_orders > 0 else None

    profit = None
    if profit_col:
        profit = round(float(pd.to_numeric(df[profit_col], errors='coerce').sum()), 2)
    elif revenue_col and cost_col:
        total_cost = float(pd.to_numeric(df[cost_col], errors='coerce').sum())
        profit = round((total_revenue or 0.0) - total_cost, 2)

    profit_margin = (
        round((profit / total_revenue) * 100, 2)
        if profit is not None and total_revenue and total_revenue != 0
        else None
    )
    customer_count = int(df[customer_col].nunique()) if customer_col else None

    return {
        'total_revenue': total_revenue,
        'total_sales': total_sales,
        'total_quantity': total_sales,
        'total_orders': total_orders,
        'average_order_value': aov,
        'profit': profit,
        'profit_margin': profit_margin,
        'customer_count': customer_count,
    }


def aggregate_periods(df: pd.DataFrame, granularity: str = 'Q') -> list[dict[str, Any]]:
    """Reusable aggregation for Monthly ('M'), Quarterly ('Q'), and Yearly ('Y')."""
    date_col = _find_column(df, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    if not date_col or df.empty:
        return []

    work = df.copy()
    work['_dt'] = pd.to_datetime(work[date_col], errors='coerce')
    work = work.dropna(subset=['_dt']).sort_values('_dt')
    if work.empty:
        return []

    gran = granularity.upper()
    if gran == 'M':
        work['_period'] = work['_dt'].dt.strftime('%Y-%m')
    elif gran == 'Y':
        work['_period'] = work['_dt'].dt.strftime('%Y')
    else:
        work['_period'] = work['_dt'].dt.to_period('Q').astype(str).str.replace('Q', '-Q', regex=False)

    results: list[dict[str, Any]] = []
    prev_rev = None
    prev_orders = None

    for period_key, grp in work.groupby('_period', sort=True):
        m = _compute_metrics_block(grp)
        rev_growth = _safe_growth_pct(m['total_revenue'], prev_rev)
        ord_growth = _safe_growth_pct(float(m['total_orders']), float(prev_orders) if prev_orders is not None else None)
        results.append(
            {
                'period': str(period_key),
                **m,
                'revenue_growth_pct': rev_growth,
                'order_growth_pct': ord_growth,
            }
        )
        prev_rev = m['total_revenue']
        prev_orders = m['total_orders']

    return results


def compute_quarterly_analytics(
    dataset: Dataset,
    year: str | int | None = None,
    category: str | None = None,
    region: str | None = None,
) -> dict[str, Any]:
    """Compute Q1-Q4 metrics and period-over-period / YoY comparisons."""
    raw_df = load_dataset_dataframe(dataset)
    net_df, returned_excluded = _exclude_returned_orders(raw_df)
    filtered, applied = apply_dataset_filters(net_df, year=year, category=category, region=region)

    quarters = aggregate_periods(filtered, granularity='Q')
    by_period = {q['period']: q for q in quarters}

    def _pair_cmp(p1: str | None, p2: str | None) -> dict[str, Any] | None:
        if not p1 or not p2 or p1 not in by_period or p2 not in by_period:
            return None
        q_a, q_b = by_period[p1], by_period[p2]
        return {
            'from_period': p1,
            'to_period': p2,
            'revenue_delta': round((q_b['total_revenue'] or 0) - (q_a['total_revenue'] or 0), 2),
            'revenue_growth_pct': _safe_growth_pct(q_b['total_revenue'], q_a['total_revenue']),
            'order_growth_pct': _safe_growth_pct(float(q_b['total_orders']), float(q_a['total_orders'])),
        }

    # Build Q1 vs Q2, Q2 vs Q3, Q3 vs Q4 for the latest year present
    latest_year = quarters[-1]['period'].split('-')[0] if quarters else None
    comparisons: dict[str, Any] = {
        'q1_vs_q2': _pair_cmp(f'{latest_year}-Q1', f'{latest_year}-Q2') if latest_year else None,
        'q2_vs_q3': _pair_cmp(f'{latest_year}-Q2', f'{latest_year}-Q3') if latest_year else None,
        'q3_vs_q4': _pair_cmp(f'{latest_year}-Q3', f'{latest_year}-Q4') if latest_year else None,
        'current_vs_previous': (
            _pair_cmp(quarters[-2]['period'], quarters[-1]['period']) if len(quarters) >= 2 else None
        ),
        'same_quarter_yoy': [],
    }

    for q_num in ('Q1', 'Q2', 'Q3', 'Q4'):
        matching = [q for q in quarters if q['period'].endswith(f'-{q_num}')]
        if len(matching) >= 2:
            comparisons['same_quarter_yoy'].append(
                _pair_cmp(matching[-2]['period'], matching[-1]['period'])
            )

    return {
        'dataset_id': dataset.id,
        'dataset_name': dataset.name,
        'applied_filters': applied,
        'returned_orders_excluded': returned_excluded,
        'quarters': quarters,
        'comparisons': comparisons,
    }


def compute_dataset_kpis(
    dataset: Dataset,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    product: str | None = None,
    region: str | None = None,
    year: str | int | None = None,
    quarter: str | None = None,
    month: str | int | None = None,
) -> dict[str, Any]:
    """Compute real KPIs, growth improvements, and breakdowns from available columns."""
    raw_df = load_dataset_dataframe(dataset)
    net_df, returned_excluded = _exclude_returned_orders(raw_df)
    filtered, applied_filters = apply_dataset_filters(
        net_df,
        start_date=start_date,
        end_date=end_date,
        category=category,
        product=product,
        region=region,
        year=year,
        quarter=quarter,
        month=month,
    )

    metrics = _compute_metrics_block(filtered)
    unavailable_kpis: list[str] = []
    if metrics['total_revenue'] is None:
        unavailable_kpis.append('total_revenue')
    if metrics['total_sales'] is None:
        unavailable_kpis.append('total_sales')
    if metrics['profit'] is None:
        unavailable_kpis.extend(['profit', 'profit_margin'])
    if metrics['customer_count'] is None:
        unavailable_kpis.append('customer_count')

    # Period-over-period KPI improvement (chronological half split)
    date_col = _find_column(filtered, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    growth = {
        'revenue_growth_pct': None,
        'sales_growth_pct': None,
        'order_growth_pct': None,
        'customer_growth_pct': None,
    }
    kpi_improvements: list[dict[str, Any]] = []

    if date_col and len(filtered) >= 2:
        dated = filtered.assign(_dt=pd.to_datetime(filtered[date_col], errors='coerce')).dropna(subset=['_dt']).sort_values('_dt')
        if len(dated) >= 2:
            mid = len(dated) // 2
            prev_m = _compute_metrics_block(dated.iloc[:mid])
            curr_m = _compute_metrics_block(dated.iloc[mid:])
            growth['revenue_growth_pct'] = _safe_growth_pct(curr_m['total_revenue'], prev_m['total_revenue'])
            growth['sales_growth_pct'] = _safe_growth_pct(curr_m['total_sales'], prev_m['total_sales'])
            growth['order_growth_pct'] = _safe_growth_pct(float(curr_m['total_orders']), float(prev_m['total_orders']))
            growth['customer_growth_pct'] = _safe_growth_pct(
                float(curr_m['customer_count']) if curr_m['customer_count'] is not None else None,
                float(prev_m['customer_count']) if prev_m['customer_count'] is not None else None,
            )
            for label, curr_v, prev_v, g_pct in [
                ('Total Revenue', curr_m['total_revenue'], prev_m['total_revenue'], growth['revenue_growth_pct']),
                ('Total Sales (Units)', curr_m['total_sales'], prev_m['total_sales'], growth['sales_growth_pct']),
                ('Total Orders', curr_m['total_orders'], prev_m['total_orders'], growth['order_growth_pct']),
                ('Customers', curr_m['customer_count'], prev_m['customer_count'], growth['customer_growth_pct']),
            ]:
                if curr_v is not None and prev_v is not None:
                    kpi_improvements.append(
                        {
                            'metric': label,
                            'previous_value': prev_v,
                            'current_value': curr_v,
                            'growth_pct': g_pct,
                        }
                    )

    revenue_col = _find_column(filtered, ('revenue', 'total_revenue', 'amount', 'sales_amount'))
    product_col = _find_column(filtered, ('product', 'product_name', 'item', 'sku'))
    category_col = _find_column(filtered, ('category', 'product_category', 'department'))
    region_col = _find_column(filtered, ('region', 'territory', 'country', 'state'))
    cost_col = _find_column(filtered, ('cost', 'total_cost', 'cogs'))
    profit_col = _find_column(filtered, ('profit', 'net_profit'))

    def _group_metric(group_col: str | None, key_name: str, ascending: bool = False, limit: int | None = None):
        if not group_col or not revenue_col or filtered.empty:
            return []
        work = filtered.copy()
        work['_rev'] = pd.to_numeric(work[revenue_col], errors='coerce').fillna(0.0)
        if profit_col:
            work['_prof'] = pd.to_numeric(work[profit_col], errors='coerce').fillna(0.0)
        elif cost_col:
            work['_prof'] = work['_rev'] - pd.to_numeric(work[cost_col], errors='coerce').fillna(0.0)
        else:
            work['_prof'] = None

        agg = work.groupby(group_col)['_rev'].sum().sort_values(ascending=ascending)
        if limit:
            agg = agg.head(limit)
        rows = []
        for k, v in agg.items():
            entry: dict[str, Any] = {key_name: str(k), 'revenue': round(float(v), 2)}
            if work['_prof'].notna().any():
                p_val = float(work[work[group_col] == k]['_prof'].sum())
                entry['profit'] = round(p_val, 2)
                entry['profit_margin'] = round((p_val / float(v)) * 100, 2) if v else None
            rows.append(entry)
        return rows

    product_performance = _group_metric(product_col, 'product', ascending=False, limit=10)
    bottom_products = _group_metric(product_col, 'product', ascending=True, limit=10)
    category_breakdown = _group_metric(category_col, 'category', ascending=False)
    regional_breakdown = _group_metric(region_col, 'region', ascending=False)
    monthly_performance = [
        {'period': p['period'], 'revenue': p['total_revenue'] or 0.0, 'sales': p['total_sales'] or 0.0}
        for p in aggregate_periods(filtered, granularity='M')
    ]
    quarterly_performance = aggregate_periods(filtered, granularity='Q')
    yearly_performance = aggregate_periods(filtered, granularity='Y')

    return {
        'dataset_id': dataset.id,
        'dataset_name': dataset.name,
        'row_count': int(len(filtered)),
        'returned_orders_excluded': returned_excluded,
        'applied_filters': applied_filters,
        'kpis': {
            **metrics,
            **growth,
        },
        'kpi_improvements': kpi_improvements,
        'unavailable_kpis': sorted(set(unavailable_kpis)),
        'product_performance': product_performance,
        'bottom_products': bottom_products,
        'category_breakdown': category_breakdown,
        'regional_breakdown': regional_breakdown,
        'monthly_performance': monthly_performance,
        'quarterly_performance': quarterly_performance,
        'yearly_performance': yearly_performance,
    }


def compute_trend_summary(dataset: Dataset) -> dict[str, Any]:
    kpi_data = compute_dataset_kpis(dataset)
    monthly = kpi_data['monthly_performance']
    if len(monthly) < 2:
        return {
            'dataset_id': dataset.id,
            'trend_direction': 'insufficient_data',
            'periods': monthly,
            'growth_rate_pct': None,
        }

    first_val = monthly[0]['revenue']
    last_val = monthly[-1]['revenue']
    growth_pct = _safe_growth_pct(last_val, first_val)
    direction = 'increasing' if last_val > first_val else 'decreasing' if last_val < first_val else 'stable'

    return {
        'dataset_id': dataset.id,
        'trend_direction': direction,
        'growth_rate_pct': growth_pct,
        'periods': monthly,
    }
