from pathlib import Path

from ml_engine.etl import run_etl_pipeline


def test_run_etl_pipeline_valid_dirty_and_incomplete_datasets(tmp_path):
    # 1. Dirty dataset: duplicate + negative quantity + missing required date after coercion
    dirty_csv = tmp_path / 'dirty.csv'
    dirty_csv.write_text(
        'Order Date,product,category,qty,Total Revenue\n'
        '2026/01/05,Laptop, electronics ,2,"$2,400.00"\n'
        '2026/01/05,Laptop, electronics ,2,"$2,400.00"\n'
        '2026-02-01,Chair,FURNITURE,-1,200\n'
        'bad-date,Lamp,,1,45\n',
        encoding='utf-8',
    )
    out_csv = tmp_path / 'processed' / 'dirty_clean.csv'

    res = run_etl_pipeline(
        raw_file_path=dirty_csv,
        processed_output_path=out_csv,
        file_format='CSV',
        required_fields=['order_date', 'product', 'revenue'],
    )
    assert res.status == 'SUCCESS'
    assert res.rows_processed == 1
    assert res.rows_dropped == 3
    assert Path(res.processed_file_path).exists()

    # 2. Incomplete dataset missing required column
    incomplete_csv = tmp_path / 'incomplete.csv'
    incomplete_csv.write_text('product,qty\nLaptop,2\n', encoding='utf-8')
    fail_res = run_etl_pipeline(
        raw_file_path=incomplete_csv,
        processed_output_path=tmp_path / 'processed' / 'fail.csv',
        file_format='CSV',
        required_fields=['order_date', 'revenue'],
    )
    assert fail_res.status == 'FAILED'
    assert 'order_date' in fail_res.error_message
