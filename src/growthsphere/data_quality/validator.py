"""Contract, relationship and financial validation for GrowthSphere datasets."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd

from growthsphere.data_quality.config import DataQualityConfig
from growthsphere.data_quality.contracts import (
    CONTRACTS,
    RELATIONSHIPS,
    TableContract,
)


@dataclass(frozen=True, slots=True)
class QualityIssue:
    """One machine-readable data-quality failure or warning."""

    severity: str
    code: str
    table: str
    message: str
    failed_rows: int = 0


class DataQualityValidator:
    """Validate latest Stage 3 raw files against Stage 5 contracts."""

    def __init__(
        self,
        config: DataQualityConfig,
    ) -> None:
        self.config = config

    def run(
        self,
    ) -> dict[str, Any]:
        """Load, validate and report on every configured table."""

        run_id = uuid4().hex
        issues: list[QualityIssue] = []
        tables: dict[str, pd.DataFrame] = {}
        sources: dict[str, str] = {}

        for table_name in self.config.source.tables:
            source_path = self._latest_source(table_name)

            if source_path is None:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="SOURCE_NOT_FOUND",
                        table=table_name,
                        message=("No landed source file was found."),
                    )
                )

                continue

            try:
                frame = self._read_source(source_path)

            except Exception as error:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="SOURCE_READ_FAILED",
                        table=table_name,
                        message=str(error),
                    )
                )

                continue

            tables[table_name] = frame

            sources[table_name] = source_path.as_posix()

            issues.extend(
                self._validate_table(
                    table_name,
                    frame,
                    CONTRACTS[table_name],
                )
            )

        issues.extend(self._validate_relationships(tables))

        issues.extend(self._validate_financial_rules(tables))

        error_count = sum(issue.severity == "error" for issue in issues)

        warning_count = sum(issue.severity == "warning" for issue in issues)

        failed = error_count > 0 or (self.config.report.fail_on_warning and warning_count > 0)

        report: dict[
            str,
            Any,
        ] = {
            "project": "GrowthSphere",
            "stage": 5,
            "run_id": run_id,
            "generated_at_utc": (datetime.now(UTC).isoformat()),
            "status": ("failed" if failed else "passed"),
            "summary": {
                "tables_checked": (len(tables)),
                "total_rows": sum(len(frame) for frame in tables.values()),
                "errors": error_count,
                "warnings": (warning_count),
            },
            "sources": sources,
            "row_counts": {name: int(len(frame)) for name, frame in tables.items()},
            "issues": [asdict(issue) for issue in issues],
        }

        report_path = self._write_report(report)

        report["report_path"] = report_path.as_posix()

        return report

    def _latest_source(
        self,
        table_name: str,
    ) -> Path | None:
        """Return the newest landed file for one table."""

        extension = self.config.source.format

        table_root = self.config.source.root / table_name

        candidates = list(table_root.rglob(f"{table_name}.{extension}"))

        if not candidates:
            return None

        return max(
            candidates,
            key=lambda path: (
                path.stat().st_mtime_ns,
                path.as_posix(),
            ),
        )

    def _read_source(
        self,
        path: Path,
    ) -> pd.DataFrame:
        """Read the configured source format."""

        if self.config.source.format == "parquet":
            return pd.read_parquet(path)

        return pd.read_csv(
            path,
            low_memory=False,
        )

    def _validate_table(
        self,
        table_name: str,
        frame: pd.DataFrame,
        contract: TableContract,
    ) -> list[QualityIssue]:
        """Apply structural, null, type and domain checks."""

        issues: list[QualityIssue] = []

        missing = sorted(set(contract.required_columns).difference(frame.columns))

        if missing:
            return [
                QualityIssue(
                    severity="error",
                    code="MISSING_COLUMNS",
                    table=table_name,
                    message=(f"Missing required columns: {missing}"),
                    failed_rows=len(missing),
                )
            ]

        if frame.empty and not contract.allow_empty:
            issues.append(
                QualityIssue(
                    severity="error",
                    code="EMPTY_TABLE",
                    table=table_name,
                    message=("Table contains no rows."),
                )
            )

            return issues

        non_nullable = set(contract.required_columns).difference(contract.nullable_columns)

        null_failures = int(frame[list(non_nullable)].isna().sum().sum())

        if null_failures:
            issues.append(
                QualityIssue(
                    severity="error",
                    code="NULL_REQUIRED_VALUE",
                    table=table_name,
                    message=("Required columns contain null values."),
                    failed_rows=(null_failures),
                )
            )

        duplicate_count = int(frame[contract.primary_key].duplicated().sum())

        if duplicate_count:
            issues.append(
                QualityIssue(
                    severity="error",
                    code="DUPLICATE_PRIMARY_KEY",
                    table=table_name,
                    message=(f"Primary key {contract.primary_key} is not unique."),
                    failed_rows=(duplicate_count),
                )
            )

        for column in contract.numeric_columns:
            converted = pd.to_numeric(
                frame[column],
                errors="coerce",
            )

            invalid = int((frame[column].notna() & converted.isna()).sum())

            if invalid:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="INVALID_NUMERIC_VALUE",
                        table=table_name,
                        message=(f"Column {column} contains non-numeric values."),
                        failed_rows=invalid,
                    )
                )

        for column in contract.non_negative_columns:
            values = pd.to_numeric(
                frame[column],
                errors="coerce",
            )

            negative = int((values < 0).sum())

            if negative:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="NEGATIVE_VALUE",
                        table=table_name,
                        message=(f"Column {column} contains negative values."),
                        failed_rows=negative,
                    )
                )

        for column in contract.datetime_columns:
            values = pd.to_datetime(
                frame[column],
                errors="coerce",
                utc=True,
            )

            invalid = int((frame[column].notna() & values.isna()).sum())

            if invalid:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="INVALID_DATETIME",
                        table=table_name,
                        message=(f"Column {column} contains invalid datetime values."),
                        failed_rows=invalid,
                    )
                )

        for column in contract.boolean_columns:
            valid_values = (
                True,
                False,
                0,
                1,
            )

            invalid = int((~frame[column].isin(valid_values) & frame[column].notna()).sum())

            if invalid:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="INVALID_BOOLEAN",
                        table=table_name,
                        message=(f"Column {column} contains invalid boolean values."),
                        failed_rows=invalid,
                    )
                )

        for (
            column,
            allowed,
        ) in contract.allowed_values.items():
            invalid = int((~frame[column].isin(allowed) & frame[column].notna()).sum())

            if invalid:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="INVALID_DOMAIN_VALUE",
                        table=table_name,
                        message=(f"Column {column} contains values outside its contract."),
                        failed_rows=invalid,
                    )
                )

        return issues

    @staticmethod
    def _validate_relationships(
        tables: dict[
            str,
            pd.DataFrame,
        ],
    ) -> list[QualityIssue]:
        """Validate configured foreign-key relationships."""

        issues: list[QualityIssue] = []

        for (
            child,
            child_column,
            parent,
            parent_column,
        ) in RELATIONSHIPS:
            if child not in tables or parent not in tables:
                continue

            if (
                child_column not in tables[child].columns
                or parent_column not in tables[parent].columns
            ):
                continue

            child_values = tables[child][child_column].dropna()

            parent_values = set(tables[parent][parent_column].dropna())

            missing = int((~child_values.isin(parent_values)).sum())

            if missing:
                issues.append(
                    QualityIssue(
                        severity="error",
                        code="MISSING_FOREIGN_KEY",
                        table=child,
                        message=(
                            f"{child_column} contains values absent from {parent}.{parent_column}."
                        ),
                        failed_rows=missing,
                    )
                )

        return issues

    def _validate_financial_rules(
        self,
        tables: dict[
            str,
            pd.DataFrame,
        ],
    ) -> list[QualityIssue]:
        """Validate order, payment and refund reconciliation."""

        required = {
            "orders",
            "order_items",
            "payments",
            "returns",
        }

        if not required.issubset(tables):
            return []

        required_columns = {
            "orders": {
                "order_id",
                "subtotal",
                "discount_amount",
                "shipping_amount",
                "tax_amount",
                "order_total",
                "returned_amount",
            },
            "order_items": {
                "order_id",
                "line_total",
            },
            "payments": {
                "order_id",
                "refund_amount",
            },
            "returns": {
                "return_amount",
                "refunded_amount",
            },
        }

        if any(
            not columns.issubset(tables[table_name].columns)
            for (
                table_name,
                columns,
            ) in (required_columns.items())
        ):
            return []

        tolerance = self.config.rules.financial_tolerance

        orders = tables["orders"]

        order_items = tables["order_items"]

        payments = tables["payments"]

        returns = tables["returns"]

        issues: list[QualityIssue] = []

        item_totals = order_items.groupby(
            "order_id",
            as_index=False,
        ).agg(
            calculated_subtotal=(
                "line_total",
                "sum",
            )
        )

        order_check = orders.merge(
            item_totals,
            on="order_id",
            how="left",
        )

        subtotal_failures = int(
            (order_check["subtotal"] - order_check["calculated_subtotal"].fillna(0.0))
            .abs()
            .gt(tolerance)
            .sum()
        )

        if subtotal_failures:
            issues.append(
                QualityIssue(
                    severity="error",
                    code=("ORDER_ITEM_RECONCILIATION"),
                    table="orders",
                    message=("Order subtotals do not reconcile to order-item totals."),
                    failed_rows=(subtotal_failures),
                )
            )

        expected_total = (
            orders["subtotal"]
            - orders["discount_amount"]
            + orders["shipping_amount"]
            + orders["tax_amount"]
        )

        total_failures = int((orders["order_total"] - expected_total).abs().gt(tolerance).sum())

        if total_failures:
            issues.append(
                QualityIssue(
                    severity="error",
                    code=("ORDER_TOTAL_RECONCILIATION"),
                    table="orders",
                    message=("Order totals fail the financial formula."),
                    failed_rows=(total_failures),
                )
            )

        refund_check = payments.merge(
            orders[
                [
                    "order_id",
                    "returned_amount",
                ]
            ],
            on="order_id",
            how="left",
        )

        refund_failures = int(
            (refund_check["refund_amount"] - refund_check["returned_amount"])
            .abs()
            .gt(tolerance)
            .sum()
        )

        if refund_failures:
            issues.append(
                QualityIssue(
                    severity="error",
                    code=("PAYMENT_REFUND_RECONCILIATION"),
                    table="payments",
                    message=("Payment refunds do not reconcile to returned amounts."),
                    failed_rows=(refund_failures),
                )
            )

        invalid_returns = int(
            (returns["refunded_amount"] > (returns["return_amount"] + tolerance)).sum()
        )

        if invalid_returns:
            issues.append(
                QualityIssue(
                    severity="error",
                    code="REFUND_EXCEEDS_RETURN",
                    table="returns",
                    message=("Refunded amount exceeds the return amount."),
                    failed_rows=(invalid_returns),
                )
            )

        return issues

    def _write_report(
        self,
        report: dict[
            str,
            Any,
        ],
    ) -> Path:
        """Write timestamped and latest JSON quality reports."""

        root = self.config.report.root

        root.mkdir(
            parents=True,
            exist_ok=True,
        )

        run_path = root / (f"data_quality_{report['run_id']}.json")

        latest_path = root / "latest.json"

        payload = json.dumps(
            report,
            indent=2,
            sort_keys=True,
        )

        run_path.write_text(
            payload,
            encoding="utf-8",
        )

        latest_path.write_text(
            payload,
            encoding="utf-8",
        )

        return run_path
