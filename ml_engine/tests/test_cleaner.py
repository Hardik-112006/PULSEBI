import pandas as pd

from ml_engine.etl.cleaner import clean_dataframe


def test_cleaner_handles_duplicates_dates_currency_categories_and_outliers():
    df = pd.DataFrame(
        {
            ' order_date ': ['2026/01/05', '2026/01/05', '05-02-2026', 'invalid-date', '2026-03-01', '2026-03-02'],
            'category': [' electronics ', ' electronics ', 'FURNITURE', None, 'electronics', 'electronics'],
            'revenue': ['$1,200.50', '$1,200.50', '350', 'not_a_number', '400', '95000'],
            'quantity': ['2', '2', '1', '1', '3', '1'],
        }
    )

    result = clean_dataframe(df)
    cleaned = result.dataframe
    summary = result.summary

    assert summary['duplicates_removed'] == 1
    assert summary['cleaned_rows'] == 5
    assert cleaned.loc[0, 'order_date'] == '2026-01-05'
    assert cleaned.loc[1, 'category'] == 'Furniture'
    assert cleaned.loc[2, 'category'] == 'Unknown'
    assert cleaned.loc[0, 'revenue'] == 1200.50
    assert pd.isna(cleaned.loc[2, 'revenue'])
    assert summary['invalid_dates_coerced']['order_date'] == 1
    assert summary['invalid_numerics_coerced']['revenue'] == 1
    assert summary['outliers_detected']['revenue'] >= 1
