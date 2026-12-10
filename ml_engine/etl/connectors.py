from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import pandas as pd


class BaseDataConnector(ABC):
    """Abstract connector interface for extensible data source extraction."""

    @abstractmethod
    def extract(self) -> pd.DataFrame:
        """Extract data into a Pandas DataFrame."""

    def inspect(self, preview_rows: int = 20) -> dict[str, Any]:
        """Extract and return schema metadata and a safe record preview."""
        df = self.extract()
        safe_preview = df.head(preview_rows).where(pd.notnull(df), None)
        return {
            'row_count': int(len(df)),
            'column_count': int(len(df.columns)),
            'columns': [str(c) for c in df.columns],
            'dtypes': {str(col): str(dtype) for col, dtype in df.dtypes.items()},
            'preview': safe_preview.to_dict(orient='records'),
        }


class CSVConnector(BaseDataConnector):
    """Safe CSV extractor with encoding fallback and size guard."""

    MAX_FILE_BYTES = 100 * 1024 * 1024  # 100 MB safety guard

    def __init__(self, file_path: str | Path, delimiter: str = ',', chunksize: int | None = None):
        self.file_path = Path(file_path)
        self.delimiter = delimiter
        self.chunksize = chunksize

    def extract(self) -> pd.DataFrame:
        if not self.file_path.exists():
            raise FileNotFoundError(f'CSV file not found: {self.file_path}')
        if self.file_path.stat().st_size > self.MAX_FILE_BYTES:
            raise ValueError('CSV file exceeds maximum safe processing size (100 MB).')

        for encoding in ('utf-8', 'utf-8-sig', 'latin-1'):
            try:
                if self.chunksize:
                    chunks = pd.read_csv(
                        self.file_path,
                        sep=self.delimiter,
                        encoding=encoding,
                        chunksize=self.chunksize,
                    )
                    return pd.concat(chunks, ignore_index=True)
                return pd.read_csv(self.file_path, sep=self.delimiter, encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError(f'Unable to decode CSV file {self.file_path.name} with supported encodings.')


class ExcelConnector(BaseDataConnector):
    """Safe Excel (.xlsx/.xls) extractor using openpyxl."""

    MAX_FILE_BYTES = 50 * 1024 * 1024  # 50 MB safety guard

    def __init__(self, file_path: str | Path, sheet_name: str | int = 0):
        self.file_path = Path(file_path)
        self.sheet_name = sheet_name

    def extract(self) -> pd.DataFrame:
        if not self.file_path.exists():
            raise FileNotFoundError(f'Excel file not found: {self.file_path}')
        if self.file_path.stat().st_size > self.MAX_FILE_BYTES:
            raise ValueError('Excel file exceeds maximum safe processing size (50 MB).')

        return pd.read_excel(self.file_path, sheet_name=self.sheet_name, engine='openpyxl')


class RestAPIConnector(BaseDataConnector):
    """Extensible connector interface for REST API sources."""

    def __init__(self, url: str, headers: dict[str, str] | None = None):
        self.url = url
        self.headers = headers or {}

    def extract(self) -> pd.DataFrame:
        raise NotImplementedError('REST API live extraction is scheduled for an upcoming connector plugin.')


class DatabaseConnector(BaseDataConnector):
    """Extensible connector interface for external SQL database sources."""

    def __init__(self, connection_params: dict[str, Any], query: str):
        self.connection_params = connection_params
        self.query = query

    def extract(self) -> pd.DataFrame:
        raise NotImplementedError('External SQL database extraction is scheduled for an upcoming connector plugin.')


def get_connector(file_path: str | Path, file_format: str = 'CSV', **kwargs) -> BaseDataConnector:
    fmt = file_format.upper()
    if fmt == 'CSV':
        return CSVConnector(file_path, **kwargs)
    if fmt == 'EXCEL':
        return ExcelConnector(file_path, **kwargs)
    raise ValueError(f'Unsupported file format for extraction: {file_format}')


def extract_dataset(file_path: str | Path, file_format: str = 'CSV', preview_rows: int = 20) -> dict[str, Any]:
    """Extract a dataset and return its DataFrame alongside schema & preview metadata."""
    connector = get_connector(file_path, file_format)
    df = connector.extract()
    safe_preview = df.head(preview_rows).where(pd.notnull(df), None)
    return {
        'dataframe': df,
        'row_count': int(len(df)),
        'column_count': int(len(df.columns)),
        'columns': [str(c) for c in df.columns],
        'dtypes': {str(col): str(dtype) for col, dtype in df.dtypes.items()},
        'preview': safe_preview.to_dict(orient='records'),
    }
