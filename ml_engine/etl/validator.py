from dataclasses import dataclass, field
from typing import Any

import pandas as pd


COMMON_BUSINESS_ALIASES: dict[str, tuple[str, ...]] = {
    'order_id': ('order_id', 'order id', 'invoice_id', 'transaction_id'),
    'order_date': ('order_date', 'order date', 'date', 'order_dt', 'transaction_date', 'created_at'),
    'product': ('product', 'product_name', 'product name', 'item', 'sku'),
    'category': ('category', 'product_category', 'department'),
    'quantity': ('quantity', 'qty', 'units_sold', 'units'),
    'sales': ('sales', 'sales_count'),
    'revenue': ('revenue', 'total_revenue', 'total revenue', 'amount', 'sales_amount'),
    'unit_price': ('unit_price', 'unit price', 'price'),
    'cost': ('cost', 'total_cost', 'cogs'),
    'customer_id': ('customer_id', 'customer id', 'customer', 'client_id'),
    'region': ('region', 'territory', 'country', 'state'),
}


@dataclass
class ValidationResult:
    is_valid: bool
    valid_df: pd.DataFrame
    rejected_records: list[dict[str, Any]] = field(default_factory=list)
    report: dict[str, Any] = field(default_factory=dict)


def infer_schema_mapping(
    columns: list[str],
    user_mapping: dict[str, str] | None = None,
) -> dict[str, str]:
    """Infer canonical business field names from raw column headers."""
    mapping: dict[str, str] = {}
    normalized_lookup = {str(col).strip().lower(): str(col).strip() for col in columns}

    for canonical, aliases in COMMON_BUSINESS_ALIASES.items():
        for alias in aliases:
            if alias in normalized_lookup:
                raw_col = normalized_lookup[alias]
                if raw_col != canonical:
                    mapping[raw_col] = canonical
                break

    if user_mapping:
        for raw_col, canonical in user_mapping.items():
            mapping[str(raw_col).strip()] = str(canonical).strip()

    return mapping


def validate_dataframe(
    df: pd.DataFrame,
    required_fields: list[str] | None = None,
) -> ValidationResult:
    """Validate cleaned DataFrame for required columns, types, and business rules."""
    required = [f.strip() for f in (required_fields or []) if f.strip()]
    missing_cols = [col for col in required if col not in df.columns]

    if missing_cols:
        report = {
            'is_valid': False,
            'total_rows': int(len(df)),
            'valid_rows': 0,
            'rejected_rows': int(len(df)),
            'missing_required_columns': missing_cols,
            'warnings': [],
            'errors': [f'Missing required column(s): {", ".join(missing_cols)}'],
            'rejected_samples': [],
        }
        return ValidationResult(is_valid=False, valid_df=df.iloc[0:0].copy(), rejected_records=[], report=report)

    if len(df) == 0:
        report = {
            'is_valid': False,
            'total_rows': 0,
            'valid_rows': 0,
            'rejected_rows': 0,
            'missing_required_columns': [],
            'warnings': [],
            'errors': ['Dataset contains no rows after cleaning.'],
            'rejected_samples': [],
        }
        return ValidationResult(is_valid=False, valid_df=df.copy(), rejected_records=[], report=report)

    rejected_indices: set[int] = set()
    rejected_records: list[dict[str, Any]] = []
    warnings: list[str] = []

    non_negative_cols = [c for c in ('quantity', 'unit_price', 'cost', 'revenue', 'sales') if c in df.columns]

    for idx, row in df.iterrows():
        reasons: list[str] = []

        for req_col in required:
            if pd.isna(row[req_col]) or str(row[req_col]).strip() == '':
                reasons.append(f'Missing required value in "{req_col}".')

        for num_col in non_negative_cols:
            val = row[num_col]
            if pd.notna(val):
                try:
                    if float(val) < 0:
                        reasons.append(f'Negative value ({val}) in "{num_col}".')
                except (TypeError, ValueError):
                    reasons.append(f'Non-numeric value ({val}) in "{num_col}".')

        if reasons:
            rejected_indices.add(idx)
            rejected_records.append(
                {
                    'row_index': int(idx),
                    'reasons': reasons,
                }
            )

    valid_df = df.drop(index=list(rejected_indices)).reset_index(drop=True)

    # Non-blocking business consistency check: revenue vs quantity * unit_price
    if {'quantity', 'unit_price', 'revenue'}.issubset(valid_df.columns) and len(valid_df) > 0:
        expected = pd.to_numeric(valid_df['quantity'], errors='coerce') * pd.to_numeric(
            valid_df['unit_price'], errors='coerce'
        )
        actual = pd.to_numeric(valid_df['revenue'], errors='coerce')
        diff_mask = (expected - actual).abs() > (0.05 * actual.abs().clip(lower=1.0))
        mismatch_count = int(diff_mask.fillna(False).sum())
        if mismatch_count > 0:
            warnings.append(
                f'{mismatch_count} row(s) have revenue differing by >5% from quantity * unit_price.'
            )

    is_valid = len(valid_df) > 0
    errors = [] if is_valid else ['All rows were rejected during validation.']

    report = {
        'is_valid': is_valid,
        'total_rows': int(len(df)),
        'valid_rows': int(len(valid_df)),
        'rejected_rows': int(len(rejected_records)),
        'missing_required_columns': [],
        'warnings': warnings,
        'errors': errors,
        'rejected_samples': rejected_records[:25],
    }
    return ValidationResult(
        is_valid=is_valid,
        valid_df=valid_df,
        rejected_records=rejected_records,
        report=report,
    )
