"""Persistence and metadata utilities for synthetic datasets."""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from growthsphere.data_generation.config import DataGenerationConfig


def _sha256(
    path: Path,
) -> str:
    """Return the SHA-256 digest for a file."""

    digest = hashlib.sha256()

    with path.open("rb") as file_handle:
        for chunk in iter(
            lambda: file_handle.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def _serialisable_schema(
    frame: pd.DataFrame,
) -> dict[str, str]:
    """Represent dataframe column types as JSON-safe strings."""

    return {str(column): str(dtype) for column, dtype in frame.dtypes.items()}


def write_tables(
    tables: dict[
        str,
        pd.DataFrame,
    ],
    config: DataGenerationConfig,
    quality_report: dict[
        str,
        Any,
    ],
) -> dict[str, Any]:
    """Write generated tables and a reproducibility manifest."""

    output_root = Path(config.output.root)

    csv_root = output_root / "csv"

    parquet_root = output_root / "parquet"

    metadata_root = output_root / "metadata"

    output_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    if config.output.clean_existing:
        for generated_folder in (
            csv_root,
            parquet_root,
            metadata_root,
        ):
            if generated_folder.exists():
                shutil.rmtree(generated_folder)

    if config.output.write_csv:
        csv_root.mkdir(
            parents=True,
            exist_ok=True,
        )

    if config.output.write_parquet:
        parquet_root.mkdir(
            parents=True,
            exist_ok=True,
        )

    metadata_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    files: dict[
        str,
        list[dict[str, Any]],
    ] = {}

    for (
        table_name,
        frame,
    ) in tables.items():
        files[table_name] = []

        if config.output.write_csv:
            csv_path = csv_root / f"{table_name}.csv"

            frame.to_csv(
                csv_path,
                index=False,
                date_format=("%Y-%m-%dT%H:%M:%S"),
            )

            files[table_name].append(
                {
                    "format": "csv",
                    "path": (csv_path.as_posix()),
                    "bytes": (csv_path.stat().st_size),
                    "sha256": _sha256(csv_path),
                }
            )

        if config.output.write_parquet:
            parquet_path = parquet_root / f"{table_name}.parquet"

            frame.to_parquet(
                parquet_path,
                index=False,
                engine="pyarrow",
                compression=(config.output.parquet_compression),
            )

            files[table_name].append(
                {
                    "format": "parquet",
                    "path": (parquet_path.as_posix()),
                    "bytes": (parquet_path.stat().st_size),
                    "sha256": _sha256(parquet_path),
                }
            )

    manifest = {
        "project": "GrowthSphere",
        "stage": 2,
        "generated_at_utc": (datetime.now(UTC).isoformat()),
        "seed": config.seed,
        "generation_window": {
            "start_date": (config.start_date.isoformat()),
            "end_date": (config.end_date.isoformat()),
        },
        "locale": config.locale,
        "country_code": (config.country_code),
        "currency": config.currency,
        "quality_report": (quality_report),
        "tables": {
            name: {
                "rows": int(len(frame)),
                "columns": int(len(frame.columns)),
                "schema": (_serialisable_schema(frame)),
                "files": files[name],
            }
            for name, frame in tables.items()
        },
    }

    manifest_path = metadata_root / "manifest.json"

    manifest_path.write_text(
        json.dumps(
            manifest,
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )

    quality_path = metadata_root / "quality_report.json"

    quality_path.write_text(
        json.dumps(
            quality_report,
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )

    return manifest
