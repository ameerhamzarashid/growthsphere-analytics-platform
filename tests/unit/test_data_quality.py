"""Tests for GrowthSphere Stage 5 data-quality validation."""

from pathlib import Path

import pandas as pd

from growthsphere.data_quality.config import (
    DataQualityConfig,
    QualityReportConfig,
    QualitySourceConfig,
)
from growthsphere.data_quality.validator import (
    DataQualityValidator,
)


def valid_frames() -> dict[str, pd.DataFrame]:
    """Return a complete one-row business dataset."""

    return {
        "customers": pd.DataFrame(
            [
                {
                    "customer_id": "CUS0000001",
                    "first_name": "Ameer",
                    "last_name": "Hamza",
                    "email": ("cus0000001@example.com"),
                    "phone": "0000000000",
                    "date_of_birth": ("1995-01-01"),
                    "signup_date": ("2025-01-01"),
                    "region": "North East",
                    "postcode": "NE1 1AA",
                    "country_code": "GB",
                    "customer_segment": ("mainstream"),
                    "income_band": "40k_60k",
                    "preferred_channel": "web",
                    "marketing_opt_in": True,
                    "loyalty_member": True,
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
                    "category": ("Electronics"),
                    "subcategory": "Audio",
                    "brand": "Aster",
                    "list_price": 100.0,
                    "cost_price": 70.0,
                    "currency": "GBP",
                    "return_probability": 0.1,
                    "launch_date": ("2025-01-01"),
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
                    "target_segment": ("mainstream"),
                    "start_date": ("2025-01-01"),
                    "end_date": ("2025-01-31"),
                    "budget": 1000.0,
                    "actual_spend": 900.0,
                    "discount_rate": 0.0,
                    "currency": "GBP",
                    "status": "completed",
                }
            ]
        ),
        "orders": pd.DataFrame(
            [
                {
                    "order_id": "ORD00000001",
                    "customer_id": ("CUS0000001"),
                    "campaign_id": None,
                    "order_timestamp": ("2025-01-10T10:00:00"),
                    "channel": "web",
                    "order_status": ("completed"),
                    "subtotal": 100.0,
                    "discount_amount": 0.0,
                    "shipping_amount": 0.0,
                    "tax_amount": 20.0,
                    "order_total": 120.0,
                    "returned_amount": 0.0,
                    "net_revenue": 120.0,
                    "currency": "GBP",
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
                    "gross_line_amount": 100.0,
                    "line_discount_amount": 0.0,
                    "line_total": 100.0,
                    "currency": "GBP",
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
                    "payment_status": ("captured"),
                    "payment_amount": 120.0,
                    "refund_amount": 0.0,
                    "currency": "GBP",
                    "transaction_reference": ("TXN-1"),
                }
            ]
        ),
        "returns": pd.DataFrame(
            [
                {
                    "return_id": "RET00000001",
                    "order_id": "ORD00000001",
                    "order_item_id": ("ITM000000001"),
                    "customer_id": ("CUS0000001"),
                    "return_timestamp": ("2025-01-15T10:00:00"),
                    "return_quantity": 1,
                    "return_reason": ("changed_mind"),
                    "return_status": ("received"),
                    "return_amount": 100.0,
                    "refunded_amount": 0.0,
                    "currency": "GBP",
                }
            ]
        ),
        "website_sessions": pd.DataFrame(
            [
                {
                    "session_id": ("SES000000001"),
                    "customer_id": ("CUS0000001"),
                    "order_id": "ORD00000001",
                    "session_start": ("2025-01-10T09:45:00"),
                    "session_end": ("2025-01-10T10:03:00"),
                    "device_type": "desktop",
                    "traffic_source": "direct",
                    "region": "North East",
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
                    "product_id": None,
                    "page_name": "landing",
                }
            ]
        ),
        "subscriptions": pd.DataFrame(
            [
                {
                    "subscription_id": ("SUB0000001"),
                    "customer_id": ("CUS0000001"),
                    "plan_name": "plus",
                    "start_date": ("2025-01-01"),
                    "end_date": None,
                    "subscription_status": ("active"),
                    "monthly_fee": 19.99,
                    "billing_cycle": ("monthly"),
                    "currency": "GBP",
                }
            ]
        ),
        "support_cases": pd.DataFrame(
            [
                {
                    "case_id": "CAS00000001",
                    "customer_id": ("CUS0000001"),
                    "order_id": "ORD00000001",
                    "opened_timestamp": ("2025-01-11T09:00:00"),
                    "closed_timestamp": ("2025-01-11T12:00:00"),
                    "contact_channel": "chat",
                    "issue_type": "delivery",
                    "priority": "medium",
                    "case_status": ("resolved"),
                    "resolution_hours": 3.0,
                    "satisfaction_score": 5,
                }
            ]
        ),
        "loyalty_activities": pd.DataFrame(
            [
                {
                    "loyalty_activity_id": ("LOY000000001"),
                    "customer_id": ("CUS0000001"),
                    "order_id": "ORD00000001",
                    "activity_timestamp": ("2025-01-10T10:00:00"),
                    "activity_type": "earned",
                    "points_change": 120,
                    "points_value": 1.2,
                    "currency": "GBP",
                }
            ]
        ),
    }


def write_sources(
    root: Path,
    frames: dict[
        str,
        pd.DataFrame,
    ],
) -> None:
    """Write frames in the Stage 3 partitioned landing structure."""

    for (
        table_name,
        frame,
    ) in frames.items():
        destination = (
            root / table_name / ("ingestion_date=2025-01-01") / "run_id=test" / f"{table_name}.csv"
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        frame.to_csv(
            destination,
            index=False,
        )


def build_config(
    tmp_path: Path,
) -> DataQualityConfig:
    """Return an isolated CSV validation configuration."""

    return DataQualityConfig(
        source=QualitySourceConfig(
            root=tmp_path / "raw",
            format="csv",
        ),
        report=QualityReportConfig(
            root=tmp_path / "reports",
        ),
    )


def test_valid_bundle_passes_and_writes_report(
    tmp_path: Path,
) -> None:
    """A valid relational bundle should pass every contract."""

    write_sources(
        tmp_path / "raw",
        valid_frames(),
    )

    report = DataQualityValidator(build_config(tmp_path)).run()

    assert report["status"] == "passed"

    assert report["summary"]["errors"] == 0

    assert report["summary"]["tables_checked"] == 12

    assert Path(report["report_path"]).exists()

    assert (tmp_path / "reports" / "latest.json").exists()


def test_duplicate_primary_key_fails(
    tmp_path: Path,
) -> None:
    """Duplicate business keys must fail the table contract."""

    frames = valid_frames()

    frames["customers"] = pd.concat(
        [
            frames["customers"],
            frames["customers"],
        ],
        ignore_index=True,
    )

    write_sources(
        tmp_path / "raw",
        frames,
    )

    report = DataQualityValidator(build_config(tmp_path)).run()

    assert report["status"] == "failed"

    assert any(issue["code"] == "DUPLICATE_PRIMARY_KEY" for issue in report["issues"])


def test_missing_foreign_key_fails(
    tmp_path: Path,
) -> None:
    """Unknown parent references must fail relational validation."""

    frames = valid_frames()

    frames["orders"].loc[
        0,
        "customer_id",
    ] = "CUS9999999"

    write_sources(
        tmp_path / "raw",
        frames,
    )

    report = DataQualityValidator(build_config(tmp_path)).run()

    assert report["status"] == "failed"

    assert any(
        issue["code"] == "MISSING_FOREIGN_KEY" and issue["table"] == "orders"
        for issue in report["issues"]
    )
