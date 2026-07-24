"""Source-file reading and minimum schema validation."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from growthsphere.data_ingestion.schemas import (
    TABLE_SCHEMAS,
)


@dataclass(
    frozen=True,
    slots=True,
)
class SourceInspection:
    """Validated metadata extracted from one source file."""

    row_count: int
    schema_fingerprint: str


def calculate_sha256(
    path: Path,
) -> str:
    """Calculate a streaming SHA-256 checksum for a source file."""

    digest = hashlib.sha256()

    with path.open(
        "rb",
    ) as file_handle:
        for chunk in iter(
            lambda: file_handle.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def read_source(
    path: Path,
    source_format: str,
) -> pd.DataFrame:
    """Read a supported Stage 2 source file into a dataframe."""

    if source_format == "parquet":
        return pd.read_parquet(path)

    if source_format == "csv":
        return pd.read_csv(
            path,
            low_memory=False,
        )

    raise ValueError(f"Unsupported source format: {source_format}")


def inspect_source(
    table_name: str,
    path: Path,
    source_format: str,
) -> SourceInspection:
    """Read and validate the minimum contract for one source table."""

    schema = TABLE_SCHEMAS[table_name]

    frame = read_source(
        path,
        source_format,
    )

    missing_columns = sorted(set(schema.required_columns).difference(frame.columns))

    if missing_columns:
        raise ValueError(f"{table_name} is missing required columns: {missing_columns}")

    if frame.empty and not schema.allow_empty:
        raise ValueError(f"{table_name} contains no rows.")

    primary_key = frame[schema.primary_key]

    if primary_key.isna().any():
        raise ValueError(f"{table_name}.{schema.primary_key} contains null values.")

    duplicate_count = int(primary_key.duplicated().sum())

    if duplicate_count:
        raise ValueError(
            f"{table_name}.{schema.primary_key} contains {duplicate_count} duplicate values."
        )

    fingerprint_input = "|".join((f"{column}:{frame[column].dtype}") for column in frame.columns)

    schema_fingerprint = hashlib.sha256(fingerprint_input.encode("utf-8")).hexdigest()

    return SourceInspection(
        row_count=int(len(frame)),
        schema_fingerprint=(schema_fingerprint),
    )
