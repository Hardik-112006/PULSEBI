import pandas as pd

from ml_engine.etl.validator import infer_schema_mapping, validate_dataframe


def test_infer_schema_mapping_handles_common_variants():
    cols = ['Order Date', 'Product Name', 'Total Revenue', 'Qty', 'Region']
    mapping = infer_schema_mapping(cols)
    assert mapping['Order Date'] == 'order_date'
    assert mapping['Product Name'] == 'product'
    assert mapping['Total Revenue'] == 'revenue'
    assert mapping['Qty'] == 'quantity'
    assert mapping['Region'] == 'region'


def test_validate_dataframe_rejects_negative_and_missing_required_rows():
    df = pd.DataFrame(
        {
            'order_date': ['2026-01-01', '2026-01-02', None],
            'product': ['Laptop', 'Mouse', 'Desk'],
            'quantity': [2, -1, 1],
            'unit_price': [500.0, 25.0, 200.0],
            'revenue': [1000.0, 25.0, 200.0],
        }
    )

    result = validate_dataframe(df, required_fields=['order_date', 'product', 'revenue'])
    assert result.is_valid is True
    assert result.report['valid_rows'] == 1
    assert result.report['rejected_rows'] == 2
    assert 'Negative value' in result.rejected_records[0]['reasons'][0]
    assert 'Missing required value' in result.rejected_records[1]['reasons'][0]


def test_validate_dataframe_fails_on_missing_required_column():
    df = pd.DataFrame({'product': ['Laptop'], 'revenue': [1000.0]})
    result = validate_dataframe(df, required_fields=['order_date', 'revenue'])
    assert result.is_valid is False
    assert result.report['missing_required_columns'] == ['order_date']
