"""Unit tests for GrowthSphere Stage 2 data generation."""

from pathlib import Path

import pandas as pd
from pandas.testing import assert_frame_equal

from growthsphere.data_generation.config import (
    DataGenerationConfig,
    DatasetCounts,
    OutputConfig,
)
from growthsphere.data_generation.generator import SyntheticDataGenerator
from growthsphere.data_generation.quality import validate_bundle
from growthsphere.data_generation.writer import write_tables


def build_test_config(
    output_root: Path,
) -> DataGenerationConfig:
    """Return a small deterministic configuration for tests."""

    return DataGenerationConfig(
        seed=123,
        start_date="2025-01-01",
        end_date="2025-06-30",
        counts=DatasetCounts(
            customers=120,
            products=30,
            campaigns=6,
            orders=220,
            website_sessions=300,
            subscriptions=30,
            support_cases=40,
            loyalty_activities=80,
        ),
        output=OutputConfig(
            root=output_root,
            write_csv=True,
            write_parquet=True,
            clean_existing=True,
        ),
    )


def test_generation_is_deterministic(
    tmp_path: Path,
) -> None:
    """The same seed must produce identical tables."""

    config = build_test_config(tmp_path / "deterministic")

    first = SyntheticDataGenerator(config).generate_all()

    second = SyntheticDataGenerator(config).generate_all()

    for table_name in first:
        assert_frame_equal(
            first[table_name],
            second[table_name],
        )


def test_generated_bundle_passes_quality_checks(
    tmp_path: Path,
) -> None:
    """Generated tables must satisfy relational rules."""

    config = build_test_config(tmp_path / "quality")

    tables = SyntheticDataGenerator(config).generate_all()

    report = validate_bundle(tables)

    assert report["passed"] is True
    assert report["errors"] == []
    assert report["table_count"] == 12

    assert report["row_counts"]["customers"] == 120

    assert report["row_counts"]["orders"] == 220

    assert report["row_counts"]["website_sessions"] == 300


def test_writer_creates_csv_parquet_and_metadata(
    tmp_path: Path,
) -> None:
    """Persistence must create output and metadata files."""

    output_root = tmp_path / "written"

    config = build_test_config(output_root)

    tables = SyntheticDataGenerator(config).generate_all()

    quality_report = validate_bundle(tables)

    manifest = write_tables(
        tables,
        config,
        quality_report,
    )

    assert (output_root / "csv" / "customers.csv").exists()

    assert (output_root / "parquet" / "customers.parquet").exists()

    assert (output_root / "metadata" / "manifest.json").exists()

    assert (output_root / "metadata" / "quality_report.json").exists()

    assert manifest["tables"]["customers"]["rows"] == 120

    parquet_customers = pd.read_parquet(output_root / "parquet" / "customers.parquet")

    assert len(parquet_customers) == 120
