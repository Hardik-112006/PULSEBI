import pandas as pd
import pytest     

from ml_engine.etl.connectors import CSVConnector, ExcelConnector, extract_dataset


def test_csv_extraction_and_schema_inspection(tmp_path):
    csv_file = tmp_path / 'sales.csv'
    csv_file.write_text('order_id,product,revenue\n1,Laptop,1200.50\n2,Mouse,25.00\n', encoding='utf-8')

    result = extract_dataset(csv_file, file_format='CSV', preview_rows=1)
    assert result['row_count'] == 2
    assert result['column_count'] == 3
    assert result['columns'] == ['order_id', 'product', 'revenue']
    assert len(result['preview']) == 1
    assert result['preview'][0]['product'] == 'Laptop'


def test_excel_extraction(tmp_path):
    xlsx_file = tmp_path / 'sales.xlsx'
    pd.DataFrame({'product': ['Desk', 'Chair'], 'revenue': [450.0, 200.0]}).to_excel(xlsx_file, index=False)

    connector = ExcelConnector(xlsx_file)
    info = connector.inspect(preview_rows=5)
    assert info['row_count'] == 2
    assert info['columns'] == ['product', 'revenue']


def test_missing_file_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        CSVConnector(tmp_path / 'does_not_exist.csv').extract()
