from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd


NUMERIC_CANDIDATE_FIELDS = {'quantity', 'sales', 'revenue', 'unit_price', 'cost', 'profit'}
DATE_CANDIDATE_FIELDS = {'order_date', 'date', 'created_at', 'transaction_date'}
CATEGORY_CANDIDATE_FIELDS = {'category', 'region', 'product', 'department'}


@dataclass
class CleaningResult:
    dataframe: pd.DataFrame
    summary: dict[str, Any] = field(default_factory=dict)


def _clean_numeric_series(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors='coerce')
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(r'[\$,€£\s]', '', regex=True)
        .replace({'': np.nan, 'nan': np.nan, 'None': np.nan, 'null': np.nan, 'N/A': np.nan})
    )
    return pd.to_numeric(cleaned, errors='coerce')


def _detect_iqr_outliers(series: pd.Series) -> int:
    numeric = pd.to_numeric(series, errors='coerce').dropna()
    if len(numeric) < 4:
        return 0
    q1 = numeric.quantile(0.25)
    q3 = numeric.quantile(0.75)
    iqr = q3 - q1
    if iqr == 0:
        return 0
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return int(((numeric < lower) | (numeric > upper)).sum())


def clean_dataframe(
    df: pd.DataFrame,
    schema_mapping: dict[str, str] | None = None,
    drop_duplicates: bool = True,
    fill_unknown_categories: bool = True,
) -> CleaningResult:
    """Clean and normalize a business DataFrame without fabricating numeric metrics."""
    work = df.copy()
    initial_rows = int(len(work))

    # 1. Strip column whitespace and apply optional schema mapping
    work.columns = [str(col).strip() for col in work.columns]
    if schema_mapping:
        work = work.rename(columns=schema_mapping)

    # 2. Drop completely empty rows
    work = work.dropna(how='all')
    empty_rows_dropped = initial_rows - int(len(work))

    # 3. Trim string whitespace across object/string columns
    for col in work.select_dtypes(include=['object', 'string']).columns:
        work[col] = work[col].apply(lambda v: v.strip() if isinstance(v, str) else v)

    # 4. Remove duplicate rows
    duplicates_removed = 0
    if drop_duplicates:
        before_dup = len(work)
        work = work.drop_duplicates()
        duplicates_removed = int(before_dup - len(work))

    # 5. Normalize date columns
    date_columns_normalized: list[str] = []
    invalid_dates_coerced: dict[str, int] = {}
    for col in work.columns:
        if col.lower() in DATE_CANDIDATE_FIELDS or 'date' in col.lower():
            non_null_before = int(work[col].notna().sum())
            parsed = pd.to_datetime(work[col], errors='coerce', format='mixed')
            non_null_after = int(parsed.notna().sum())
            invalid_count = max(0, non_null_before - non_null_after)
            if invalid_count > 0:
                invalid_dates_coerced[col] = invalid_count
            work[col] = parsed.dt.strftime('%Y-%m-%d')
            date_columns_normalized.append(col)

    # 6. Convert numeric fields safely (stripping currency symbols/commas)
    numeric_columns_converted: list[str] = []
    invalid_numerics_coerced: dict[str, int] = {}
    for col in work.columns:
        if col.lower() in NUMERIC_CANDIDATE_FIELDS:
            non_null_before = int(work[col].notna().sum())
            converted = _clean_numeric_series(work[col])
            non_null_after = int(converted.notna().sum())
            invalid_count = max(0, non_null_before - non_null_after)
            if invalid_count > 0:
                invalid_numerics_coerced[col] = invalid_count
            work[col] = converted
            numeric_columns_converted.append(col)

    # 7. Standardize category/region casing & handle missing categoricals
    standardized_categories: list[str] = []
    for col in work.columns:
        if col.lower() in {'category', 'region'}:
            if fill_unknown_categories:
                work[col] = work[col].fillna('Unknown')
            work[col] = work[col].apply(
                lambda v: ' '.join(str(v).split()).title() if pd.notna(v) and str(v).strip() else v
            )
            standardized_categories.append(col)

    # 8. Missing values & outlier summary (without fabricating sales/revenue)
    missing_values_remaining = {
        str(col): int(count) for col, count in work.isna().sum().items() if count > 0
    }
    outliers_detected = {}
    for col in work.select_dtypes(include=[np.number]).columns:
        outlier_count = _detect_iqr_outliers(work[col])
        if outlier_count > 0:
            outliers_detected[str(col)] = outlier_count

    work = work.reset_index(drop=True)

    summary = {
        'initial_rows': initial_rows,
        'cleaned_rows': int(len(work)),
        'empty_rows_dropped': empty_rows_dropped,
        'duplicates_removed': duplicates_removed,
        'date_columns_normalized': date_columns_normalized,
        'invalid_dates_coerced': invalid_dates_coerced,
        'numeric_columns_converted': numeric_columns_converted,
        'invalid_numerics_coerced': invalid_numerics_coerced,
        'standardized_categories': standardized_categories,
        'missing_values_remaining': missing_values_remaining,
        'outliers_detected': outliers_detected,
    }
    return CleaningResult(dataframe=work, summary=summary)
