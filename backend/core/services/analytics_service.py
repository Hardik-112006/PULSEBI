from pathlib import Path
from typing import Any

import pandas as pd

from core.models import Dataset


def _find_column(df: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    lower_map = {str(col).strip().lower(): col for col in df.columns}
    for candidate in candidates:
        if candidate in lower_map:
            return lower_map[candidate]
    return None


def load_dataset_dataframe(dataset: Dataset) -> pd.DataFrame:
    file_path = Path(dataset.processed_file_path or dataset.raw_file_path)
    if not file_path.exists():
        raise FileNotFoundError(f'Dataset file not found: {file_path}')
    if file_path.suffix.lower() in ('.xlsx', '.xls'):
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


def apply_dataset_filters(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    product: str | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    filtered = df.copy()
    applied: dict[str, Any] = {}

    date_col = _find_column(filtered, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))
    if date_col and (start_date or end_date):
        parsed_dates = pd.to_datetime(filtered[date_col], errors='coerce')
        filtered = filtered.assign(_parsed_date=parsed_dates)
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

    return filtered, applied


def compute_dataset_kpis(
    dataset: Dataset,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    product: str | None = None,
) -> dict[str, Any]:
    """Compute real KPIs strictly from available dataset columns without fabrication."""
    df = load_dataset_dataframe(dataset)
    filtered, applied_filters = apply_dataset_filters(df, start_date, end_date, category, product)

    revenue_col = _find_column(filtered, ('revenue', 'total_revenue', 'amount', 'sales_amount'))
    sales_col = _find_column(filtered, ('quantity', 'units_sold', 'sales', 'qty'))
    order_col = _find_column(filtered, ('order_id', 'invoice_id', 'transaction_id'))
    cost_col = _find_column(filtered, ('cost', 'total_cost', 'cogs'))
    profit_col = _find_column(filtered, ('profit', 'net_profit'))
    customer_col = _find_column(filtered, ('customer_id', 'customer', 'customer_name', 'client_id'))
    product_col = _find_column(filtered, ('product', 'product_name', 'item', 'sku'))
    category_col = _find_column(filtered, ('category', 'product_category', 'department'))
    date_col = _find_column(filtered, ('order_date', 'date', 'created_at', 'transaction_date', 'timestamp'))

    unavailable_kpis: list[str] = []

    total_revenue = float(pd.to_numeric(filtered[revenue_col], errors='coerce').sum()) if revenue_col else None
    if total_revenue is None:
        unavailable_kpis.append('total_revenue')

    total_sales = float(pd.to_numeric(filtered[sales_col], errors='coerce').sum()) if sales_col else None
    if total_sales is None:
        unavailable_kpis.append('total_sales')

    if order_col:
        total_orders = int(filtered[order_col].nunique())
    elif len(filtered) > 0:
        total_orders = int(len(filtered))
    else:
        total_orders = 0

    average_order_value = (
        round(total_revenue / total_orders, 2)
        if total_revenue is not None and total_orders > 0
        else None
    )

    profit = None
    profit_margin = None
    if profit_col:
        profit = float(pd.to_numeric(filtered[profit_col], errors='coerce').sum())
    elif revenue_col and cost_col:
        total_cost = float(pd.to_numeric(filtered[cost_col], errors='coerce').sum())
        profit = round(total_revenue - total_cost, 2) if total_revenue is not None else None
    else:
        unavailable_kpis.extend(['profit', 'profit_margin'])

    if profit is not None and total_revenue and total_revenue != 0:
        profit_margin = round((profit / total_revenue) * 100, 2)

    customer_count = int(filtered[customer_col].nunique()) if customer_col else None
    if customer_count is None:
        unavailable_kpis.append('customer_count')

    product_performance = []
    if product_col and revenue_col:
        grouped = (
            filtered.assign(_rev=pd.to_numeric(filtered[revenue_col], errors='coerce').fillna(0))
            .groupby(product_col)['_rev']
            .sum()
            .sort_values(ascending=False)
        )
        product_performance = [
            {'product': str(k), 'revenue': round(float(v), 2)}
            for k, v in grouped.head(10).items()
        ]

    category_breakdown = []
    if category_col and revenue_col:
        grouped_cat = (
            filtered.assign(_rev=pd.to_numeric(filtered[revenue_col], errors='coerce').fillna(0))
            .groupby(category_col)['_rev']
            .sum()
            .sort_values(ascending=False)
        )
        category_breakdown = [
            {'category': str(k), 'revenue': round(float(v), 2)}
            for k, v in grouped_cat.items()
        ]

    monthly_performance = []
    if date_col and revenue_col:
        temp = filtered.copy()
        temp['_dt'] = pd.to_datetime(temp[date_col], errors='coerce')
        temp['_rev'] = pd.to_numeric(temp[revenue_col], errors='coerce').fillna(0)
        temp = temp.dropna(subset=['_dt'])
        if not temp.empty:
            temp['_month'] = temp['_dt'].dt.to_period('M').astype(str)
            monthly = temp.groupby('_month')['_rev'].sum().sort_index()
            monthly_performance = [
                {'period': str(m), 'revenue': round(float(v), 2)}
                for m, v in monthly.items()
            ]

    return {
        'dataset_id': dataset.id,
        'dataset_name': dataset.name,
        'row_count': int(len(filtered)),
        'applied_filters': applied_filters,
        'kpis': {
            'total_revenue': round(total_revenue, 2) if total_revenue is not None else None,
            'total_sales': round(total_sales, 2) if total_sales is not None else None,
            'total_orders': total_orders,
            'average_order_value': average_order_value,
            'profit': round(profit, 2) if profit is not None else None,
            'profit_margin': profit_margin,
            'customer_count': customer_count,
        },
        'unavailable_kpis': sorted(set(unavailable_kpis)),
        'product_performance': product_performance,
        'category_breakdown': category_breakdown,
        'monthly_performance': monthly_performance,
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
    growth_pct = round(((last_val - first_val) / first_val) * 100, 2) if first_val else None
    if last_val > first_val:
        direction = 'increasing'
    elif last_val < first_val:
        direction = 'decreasing'
    else:
        direction = 'stable'

    return {
        'dataset_id': dataset.id,
        'trend_direction': direction,
        'growth_rate_pct': growth_pct,
        'periods': monthly,
    }
