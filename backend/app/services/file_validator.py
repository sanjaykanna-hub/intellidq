"""
File validation and profiling service.

Responsible for:
- Checking file sizes, extensions, and MIME types.
- Calculating file checksum (SHA256).
- Parsing files into pandas dataframes to check integrity.
- Inferring data types and generating basic column metadata.
"""
import hashlib
import os
import uuid
from typing import Dict, Any, List, Tuple
import magic
import numpy as np
import pandas as pd
from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import (
    FileTooLargeException,
    UnsupportedFileTypeException,
    ValidationException,
)


class FileValidator:
    @staticmethod
    def validate_file_metadata(file: UploadFile) -> Tuple[str, str]:
        """
        Validate file extension and size.
        Returns (extension, original_filename).
        """
        # Validate extension
        filename = file.filename or "unknown"
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise UnsupportedFileTypeException(
                f"File extension '.{ext}' is not allowed. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            )

        # Validate size (using spool or read head)
        file.file.seek(0, os.SEEK_END)
        size_bytes = file.file.tell()
        file.file.seek(0)  # Reset pointer

        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if size_bytes > max_bytes:
            raise FileTooLargeException(
                f"File size ({size_bytes / (1024*1024):.2f} MB) exceeds maximum allowed ({settings.MAX_UPLOAD_SIZE_MB} MB)"
            )

        return ext, filename

    @staticmethod
    def calculate_checksum(file_path: str) -> str:
        """Calculate SHA256 checksum of a file on disk."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(8192):
                sha256.update(chunk)
        return sha256.hexdigest()

    @staticmethod
    def validate_mime_type(file_path: str) -> str:
        """Validate actual file MIME type using magic bytes."""
        mime = magic.Magic(mime=True)
        mime_type = mime.from_file(file_path)

        allowed_mimes = {
            "csv": ["text/csv", "text/plain", "application/csv"],
            "xlsx": [
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "application/octet-stream",
                "application/zip",
                "application/x-zip-compressed",
            ],
        }


        # Check if the file matches any allowed MIME type
        is_valid = False
        for ext, mimes in allowed_mimes.items():
            if mime_type in mimes:
                is_valid = True
                break

        if not is_valid:
            # Clean up the file if it fails validation
            if os.path.exists(file_path):
                os.remove(file_path)
            raise UnsupportedFileTypeException(
                f"Actual file format (MIME: {mime_type}) does not match allowed types."
            )

        return mime_type

    @classmethod
    def save_uploaded_file(cls, file: UploadFile, ext: str) -> Tuple[str, int]:
        """Save file to the upload directory with a sanitized UUID name. Returns (path, size_bytes)."""
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        unique_name = f"{uuid.uuid4()}.{ext}"
        target_path = os.path.join(settings.UPLOAD_DIR, unique_name)

        # Write chunks to disk
        size_bytes = 0
        with open(target_path, "wb") as f:
            while chunk := file.file.read(8192):
                f.write(chunk)
                size_bytes += len(chunk)

        # Double check size matches limit
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if size_bytes > max_bytes:
            if os.path.exists(target_path):
                os.remove(target_path)
            raise FileTooLargeException("File size exceeds maximum allowed limit.")

        return target_path, size_bytes

    @classmethod
    def parse_and_profile_file(
        cls, file_path: str, file_format: str
    ) -> Tuple[int, int, List[Dict[str, Any]]]:
        """
        Parse file into a pandas dataframe and generate basic column metadata.
        Returns (row_count, column_count, column_metadata_list).
        """
        try:
            if file_format == "csv":
                # Basic delimiter inference
                try:
                    df = pd.read_csv(file_path, nrows=5)
                    sep = ","
                    # simple check if delimiter is semicolon or tab
                    if df.shape[1] <= 1:
                        # Try tab or semicolon
                        df_semi = pd.read_csv(file_path, sep=";", nrows=5)
                        df_tab = pd.read_csv(file_path, sep="\t", nrows=5)
                        if df_semi.shape[1] > df.shape[1]:
                            sep = ";"
                        elif df_tab.shape[1] > df.shape[1]:
                            sep = "\t"
                    df = pd.read_csv(file_path, sep=sep)
                except Exception:
                    df = pd.read_csv(file_path)
            elif file_format == "xlsx":
                df = pd.read_excel(file_path)
            else:
                raise UnsupportedFileTypeException("Unsupported file format")
        except Exception as e:
            if os.path.exists(file_path):
                os.remove(file_path)
            raise ValidationException(f"Failed to parse data file: {str(e)}")

        row_count = len(df)
        column_count = len(df.columns)

        if row_count == 0 or column_count == 0:
            if os.path.exists(file_path):
                os.remove(file_path)
            raise ValidationException("Dataset must have at least 1 row and 1 column.")

        columns_meta = []
        for idx, col_name in enumerate(df.columns):
            col_series = df[col_name]
            col_meta = cls._profile_column(col_series, col_name, idx)
            columns_meta.append(col_meta)

        return row_count, column_count, columns_meta

    @classmethod
    def _profile_column(cls, series: pd.Series, name: str, position: int) -> Dict[str, Any]:
        """Profile a single pandas series to extract counts and stats."""
        total_rows = len(series)
        null_count = int(series.isna().sum())
        null_pct = float(null_count / total_rows) if total_rows > 0 else 0.0

        # drop nulls for stats calculations
        non_null_series = series.dropna()
        unique_count = int(non_null_series.nunique())
        unique_pct = float(unique_count / len(non_null_series)) if len(non_null_series) > 0 else 0.0

        # Infer type
        inferred_type = cls._infer_type(series, non_null_series, unique_count)

        # Generate basic stats
        stats = {}
        if inferred_type in ("numerical", "boolean"):
            try:
                stats = {
                    "min": float(non_null_series.min()) if len(non_null_series) > 0 else None,
                    "max": float(non_null_series.max()) if len(non_null_series) > 0 else None,
                    "mean": float(non_null_series.mean()) if len(non_null_series) > 0 else None,
                    "median": float(non_null_series.median()) if len(non_null_series) > 0 else None,
                    "std": float(non_null_series.std()) if len(non_null_series) > 1 else 0.0,
                }
                # replace NaN with None for JSON compliance
                for k, v in stats.items():
                    if v is not None and np.isnan(v):
                        stats[k] = None
            except Exception:
                stats = {}
        elif inferred_type == "datetime":
            try:
                dt_series = pd.to_datetime(non_null_series, errors="coerce")
                stats = {
                    "min": dt_series.min().isoformat() if len(dt_series.dropna()) > 0 else None,
                    "max": dt_series.max().isoformat() if len(dt_series.dropna()) > 0 else None,
                }
            except Exception:
                stats = {}

        # Top values (for strings, categoricals, text)
        if unique_count > 0:
            top_counts = non_null_series.value_counts().head(5)
            stats["top_values"] = [
                {"value": str(val), "count": int(cnt)} for val, cnt in top_counts.items()
            ]

        return {
            "name": str(name),
            "position": position,
            "inferred_type": inferred_type,
            "null_count": null_count,
            "null_pct": null_pct,
            "unique_count": unique_count,
            "unique_pct": unique_pct,
            "stats": stats,
        }

    @staticmethod
    def _infer_type(series: pd.Series, non_null_series: pd.Series, unique_count: int) -> str:
        """Infer logical data type of a column."""
        if len(non_null_series) == 0:
            return "unknown"

        # Check boolean
        if pd.api.types.is_bool_dtype(series):
            return "boolean"
        if unique_count <= 2:
            # check if values are like [0, 1] or ['y', 'n'] or ['true', 'false']
            vals = set(non_null_series.astype(str).str.lower().unique())
            bool_sets = [{"0", "1"}, {"t", "f"}, {"true", "false"}, {"y", "n"}, {"yes", "no"}]
            for b_set in bool_sets:
                if vals.issubset(b_set):
                    return "boolean"

        # Check numeric
        if pd.api.types.is_numeric_dtype(series):
            return "numerical"

        # Check datetime
        # (avoid parsing huge string columns as dates by trying a fast checks)
        try:
            # check if dtype is date/datetime
            if pd.api.types.is_datetime64_any_dtype(series):
                return "datetime"
            # attempt parsing if the string contains date characters
            sample = non_null_series.head(10).astype(str)
            if sample.str.contains(r"\d{4}[-/]\d{2}[-/]\d{2}").any():
                pd.to_datetime(sample, errors="raise")
                return "datetime"
        except Exception:
            pass

        # Check categorical vs text based on cardinality
        if unique_count < 100 or (unique_count / len(non_null_series) < 0.05):
            return "categorical"

        return "text"
