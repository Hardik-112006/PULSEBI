# Data Ingestion & ETL Engine Documentation

## 1. Architecture (`ml_engine/etl/`)

The ETL engine is decoupled from Django HTTP views and follows four deterministic stages:

```text
EXTRACT (connectors.py) → TRANSFORM (cleaner.py) → VALIDATE (validator.py) → LOAD (pipeline.py)
```

- **Connectors (`connectors.py`):**
  - `CSVConnector`: Safe UTF-8 / UTF-8-SIG / Latin-1 extraction with 100 MB guard.
  - `ExcelConnector`: Safe `openpyxl` extraction with 50 MB guard.
  - `RestAPIConnector` & `DatabaseConnector`: Extensible abstract interfaces (`BaseDataConnector`) for future live connectors.
- **Cleaner (`cleaner.py`):**
  - Trims whitespace, removes exact duplicates, normalizes dates to ISO `YYYY-MM-DD`, parses currency/numeric fields without fabricating missing values, standardizes category/region casing, and detects IQR outliers.
- **Validator & Schema Mapper (`validator.py`):**
  - `infer_schema_mapping()` maps common column aliases (`Order Date`, `Total Revenue`, `Qty`, etc.) to canonical business fields (`order_id`, `order_date`, `product`, `category`, `quantity`, `sales`, `revenue`, `unit_price`, `cost`, `customer_id`, `region`) without assuming every dataset contains all fields.
  - `validate_dataframe()` checks required columns, non-negative constraints, and `revenue` vs `quantity * unit_price` consistency, returning structured `rejected_records` explanations.
- **Loader & Tracking (`pipeline.py` + `backend/core/services/etl_service.py`):**
  - Writes cleaned CSV output to `datasets/processed/` while keeping `datasets/raw/` immutable.
  - Runs asynchronously in a background worker thread by default (`POST /api/datasets/{id}/run-etl/` returns `202 Accepted`), or synchronously with `?sync=true`.
  - Records `DataProcessingRun` history (`GET /api/datasets/{id}/runs/`) and triggers an `Alert` on ETL failure.

## 2. Sample Datasets (`datasets/samples/`)

- `sample_valid_sales.csv`: Clean multi-month retail dataset with all 10 business columns.
- `sample_dirty_sales.csv`: Contains duplicate rows, mixed date formats, `$` currency strings, inconsistent category casing, an invalid date, and a negative quantity row for testing ETL cleaning & rejection.
