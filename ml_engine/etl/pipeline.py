from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .cleaner import clean_dataframe
from .connectors import extract_dataset
from .validator import infer_schema_mapping, validate_dataframe


@dataclass
class ETLResult:
    status: str
    rows_processed: int = 0
    rows_dropped: int = 0
    processed_file_path: str = ''
    schema_metadata: dict[str, str] = field(default_factory=dict)
    cleaning_summary: dict[str, Any] = field(default_factory=dict)
    validation_report: dict[str, Any] = field(default_factory=dict)
    error_message: str = ''


def run_etl_pipeline(
    raw_file_path: str | Path,
    processed_output_path: str | Path,
    file_format: str = 'CSV',
    schema_mapping: dict[str, str] | None = None,
    required_fields: list[str] | None = None,
) -> ETLResult:
    """Execute full EXTRACT -> TRANSFORM -> VALIDATE -> LOAD pipeline."""
    try:
        # 1. EXTRACT
        extracted = extract_dataset(raw_file_path, file_format=file_format)
        raw_df = extracted['dataframe']
        inferred_mapping = infer_schema_mapping(extracted['columns'], user_mapping=schema_mapping)

        # 2. TRANSFORM
        cleaned = clean_dataframe(raw_df, schema_mapping=inferred_mapping)

        # 3. VALIDATE
        validation = validate_dataframe(cleaned.dataframe, required_fields=required_fields)
        if not validation.is_valid:
            return ETLResult(
                status='FAILED',
                rows_processed=0,
                rows_dropped=int(len(raw_df)),
                cleaning_summary=cleaned.summary,
                validation_report=validation.report,
                error_message='; '.join(validation.report.get('errors', ['Validation failed.'])),
            )

        # 4. LOAD
        out_path = Path(processed_output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        validation.valid_df.to_csv(out_path, index=False, encoding='utf-8')

        schema_metadata = {str(col): str(dtype) for col, dtype in validation.valid_df.dtypes.items()}
        valid_rows = int(len(validation.valid_df))
        rows_dropped = max(0, int(len(raw_df)) - valid_rows)

        return ETLResult(
            status='SUCCESS',
            rows_processed=valid_rows,
            rows_dropped=rows_dropped,
            processed_file_path=str(out_path),
            schema_metadata=schema_metadata,
            cleaning_summary={
                **cleaned.summary,
                'schema_mapping_applied': inferred_mapping,
            },
            validation_report=validation.report,
        )
    except Exception as exc:
        return ETLResult(
            status='FAILED',
            error_message=str(exc),
        )
