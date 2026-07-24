"""Tests for the GrowthSphere Stage 3 batch-ingestion framework."""

from pathlib import Path

import pandas as pd

from growthsphere.data_ingestion.audit import (
    IngestionAuditRepository,
)
from growthsphere.data_ingestion.config import (
    AuditConfig,
    BatchIngestionConfig,
    ExecutionConfig,
    LandingConfig,
    SourceConfig,
)
from growthsphere.data_ingestion.ingestor import (
    BatchIngestor,
)


def build_source_frames() -> dict[str, pd.DataFrame]:
    """Create one valid source row for every configured Stage 3 table."""

    return {
        "customers": pd.DataFrame(
            [
                {
                    "customer_id": "CUS0000001",
                    "first_name": "Ameer",
                    "last_name": "Hamza",
                    "email": ("cus0000001@example.com"),
                    "signup_date": "2025-01-01",
                    "region": "North East",
                    "customer_segment": ("mainstream"),
                    "activity_score": 1.2,
                    "churn_tendency": 0.2,
                }
            ]
        ),
        "products": pd.DataFrame(
            [
                {
                    "product_id": "PRD000001",
                    "sku": "GS-TEST-000001",
                    "product_name": ("Test Product"),
                    "category": "Electronics",
                    "subcategory": "Audio",
                    "list_price": 100.0,
                    "cost_price": 70.0,
                    "currency": "GBP",
                    "is_active": True,
                }
            ]
        ),
        "campaigns": pd.DataFrame(
            [
                {
                    "campaign_id": "CAM00001",
                    "campaign_name": ("Test Campaign"),
                    "channel": "email",
                    "objective": "retention",
                    "start_date": "2025-01-01",
                    "end_date": "2025-01-31",
                    "budget": 1000.0,
                    "actual_spend": 900.0,
                }
            ]
        ),
        "orders": pd.DataFrame(
            [
                {
                    "order_id": "ORD00000001",
                    "customer_id": "CUS0000001",
                    "order_timestamp": ("2025-01-10T10:00:00"),
                    "channel": "web",
                    "order_status": "completed",
                    "subtotal": 100.0,
                    "order_total": 120.0,
                    "returned_amount": 0.0,
                    "net_revenue": 120.0,
                }
            ]
        ),
        "order_items": pd.DataFrame(
            [
                {
                    "order_item_id": ("ITM000000001"),
                    "order_id": "ORD00000001",
                    "product_id": "PRD000001",
                    "quantity": 1,
                    "unit_price": 100.0,
                    "line_total": 100.0,
                }
            ]
        ),
        "payments": pd.DataFrame(
            [
                {
                    "payment_id": "PAY00000001",
                    "order_id": "ORD00000001",
                    "payment_timestamp": ("2025-01-10T10:02:00"),
                    "payment_method": "card",
                    "payment_status": "captured",
                    "payment_amount": 120.0,
                    "refund_amount": 0.0,
                }
            ]
        ),
        "returns": pd.DataFrame(
            [
                {
                    "return_id": "RET00000001",
                    "order_id": "ORD00000001",
                    "order_item_id": ("ITM000000001"),
                    "customer_id": "CUS0000001",
                    "return_timestamp": ("2025-01-15T10:00:00"),
                    "return_quantity": 1,
                    "return_status": "received",
                    "return_amount": 100.0,
                    "refunded_amount": 0.0,
                }
            ]
        ),
        "website_sessions": pd.DataFrame(
            [
                {
                    "session_id": ("SES000000001"),
                    "session_start": ("2025-01-10T09:45:00"),
                    "session_end": ("2025-01-10T10:03:00"),
                    "device_type": "desktop",
                    "traffic_source": "direct",
                    "converted": True,
                }
            ]
        ),
        "digital_events": pd.DataFrame(
            [
                {
                    "event_id": ("EVT0000000001"),
                    "session_id": ("SES000000001"),
                    "event_timestamp": ("2025-01-10T09:45:00"),
                    "event_type": ("session_start"),
                    "page_name": "landing",
                }
            ]
        ),
        "subscriptions": pd.DataFrame(
            [
                {
                    "subscription_id": ("SUB0000001"),
                    "customer_id": "CUS0000001",
                    "plan_name": "plus",
                    "start_date": "2025-01-01",
                    "subscription_status": ("active"),
                    "monthly_fee": 19.99,
                    "billing_cycle": "monthly",
                }
            ]
        ),
        "support_cases": pd.DataFrame(
            [
                {
                    "case_id": "CAS00000001",
                    "customer_id": "CUS0000001",
                    "opened_timestamp": ("2025-01-11T09:00:00"),
                    "contact_channel": "chat",
                    "issue_type": "delivery",
                    "priority": "medium",
                    "case_status": "resolved",
                }
            ]
        ),
        "loyalty_activities": pd.DataFrame(
            [
                {
                    "loyalty_activity_id": ("LOY000000001"),
                    "customer_id": "CUS0000001",
                    "activity_timestamp": ("2025-01-10T10:00:00"),
                    "activity_type": "earned",
                    "points_change": 120,
                    "points_value": 1.2,
                }
            ]
        ),
    }


def create_parquet_sources(
    output_root: Path,
) -> None:
    """Write a complete valid Parquet source bundle for tests."""

    parquet_root = output_root / "parquet"

    parquet_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    for (
        table_name,
        frame,
    ) in build_source_frames().items():
        frame.to_parquet(
            parquet_root / f"{table_name}.parquet",
            index=False,
        )


def build_ingestion_config(
    tmp_path: Path,
    source_root: Path,
) -> BatchIngestionConfig:
    """Return an isolated Parquet ingestion configuration."""

    return BatchIngestionConfig(
        source=SourceConfig(
            root=source_root,
            format="parquet",
        ),
        landing=LandingConfig(root=tmp_path / "raw"),
        audit=AuditConfig(database_path=(tmp_path / "audit" / "ingestion.duckdb")),
        execution=ExecutionConfig(fail_fast=False),
    )


def test_ingestion_lands_all_tables_and_records_audit(
    tmp_path: Path,
) -> None:
    """A valid source bundle should produce twelve successful landing files."""

    source_root = tmp_path / "synthetic"

    create_parquet_sources(source_root)

    config = build_ingestion_config(
        tmp_path,
        source_root,
    )

    with BatchIngestor(config) as ingestor:
        summary = ingestor.run()

    assert summary["status"] == "success"

    assert summary["status_counts"]["succeeded"] == 12

    assert summary["status_counts"]["failed"] == 0

    assert Path(summary["manifest_path"]).exists()

    for result in summary["results"]:
        assert result["status"] == "succeeded"

        assert result["row_count"] == 1

        assert result["checksum_sha256"]

        assert result["schema_fingerprint"]

        assert result["landing_path"] is not None

        assert Path(result["landing_path"]).exists()

    with IngestionAuditRepository(
        config.audit.database_path,
        config.audit.table_name,
    ) as repository:
        assert repository.status_counts() == {"succeeded": 12}


def test_second_run_skips_exact_duplicate_files(
    tmp_path: Path,
) -> None:
    """An unchanged source bundle should not be copied twice."""

    source_root = tmp_path / "synthetic"

    create_parquet_sources(source_root)

    config = build_ingestion_config(
        tmp_path,
        source_root,
    )

    with BatchIngestor(config) as ingestor:
        first_summary = ingestor.run()

        second_summary = ingestor.run()

    assert first_summary["status_counts"]["succeeded"] == 12

    assert second_summary["status"] == "success"

    assert second_summary["status_counts"]["skipped_duplicate"] == 12

    assert second_summary["status_counts"]["succeeded"] == 0

    landed_files = [
        path
        for path in (config.landing.root.rglob("*.parquet"))
        if (config.landing.manifest_directory not in path.parts)
    ]

    assert len(landed_files) == 12

    with IngestionAuditRepository(
        config.audit.database_path,
        config.audit.table_name,
    ) as repository:
        assert repository.status_counts() == {
            "skipped_duplicate": 12,
            "succeeded": 12,
        }


def test_invalid_schema_is_failed_and_not_landed(
    tmp_path: Path,
) -> None:
    """A source missing its primary key must fail before landing."""

    source_root = tmp_path / "synthetic"

    csv_root = source_root / "csv"

    csv_root.mkdir(parents=True)

    pd.DataFrame({"first_name": ["Ameer"]}).to_csv(
        csv_root / "customers.csv",
        index=False,
    )

    config = BatchIngestionConfig(
        source=SourceConfig(
            root=source_root,
            format="csv",
            tables=["customers"],
        ),
        landing=LandingConfig(root=tmp_path / "raw"),
        audit=AuditConfig(database_path=(tmp_path / "audit" / "ingestion.duckdb")),
        execution=ExecutionConfig(fail_fast=False),
    )

    with BatchIngestor(config) as ingestor:
        summary = ingestor.run()

    assert summary["status"] == "failed"

    assert summary["status_counts"]["failed"] == 1

    result = summary["results"][0]

    assert result["status"] == "failed"

    assert "missing required columns" in result["error_message"]

    assert result["landing_path"] is None

    assert list(config.landing.root.rglob("*.csv")) == []
