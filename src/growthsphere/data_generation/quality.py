"""Relational and business-rule checks for generated datasets."""

from collections.abc import Mapping
from typing import Any

import pandas as pd

REQUIRED_TABLES = {
    "customers",
    "products",
    "campaigns",
    "orders",
    "order_items",
    "payments",
    "returns",
    "website_sessions",
    "digital_events",
    "subscriptions",
    "support_cases",
    "loyalty_activities",
}


def _missing_references(
    child: pd.DataFrame,
    child_column: str,
    parent: pd.DataFrame,
    parent_column: str,
) -> int:
    """Count child values that do not exist in the parent table."""

    child_values = child[child_column].dropna()

    parent_values = set(parent[parent_column].dropna())

    return int((~child_values.isin(parent_values)).sum())


def validate_bundle(
    tables: Mapping[
        str,
        pd.DataFrame,
    ],
) -> dict[str, Any]:
    """Validate generated tables and return a quality report."""

    errors: list[str] = []
    warnings: list[str] = []

    missing_tables = REQUIRED_TABLES.difference(tables)

    if missing_tables:
        errors.append(f"Missing required tables: {sorted(missing_tables)}")

        return {
            "passed": False,
            "errors": errors,
            "warnings": warnings,
        }

    primary_keys = {
        "customers": "customer_id",
        "products": "product_id",
        "campaigns": "campaign_id",
        "orders": "order_id",
        "order_items": "order_item_id",
        "payments": "payment_id",
        "returns": "return_id",
        "website_sessions": "session_id",
        "digital_events": "event_id",
        "subscriptions": "subscription_id",
        "support_cases": "case_id",
        "loyalty_activities": ("loyalty_activity_id"),
    }

    for (
        table_name,
        primary_key,
    ) in primary_keys.items():
        frame = tables[table_name]

        if primary_key not in frame.columns:
            errors.append(f"{table_name} is missing primary key {primary_key}.")
            continue

        if frame[primary_key].isna().any():
            errors.append(f"{table_name}.{primary_key} contains null values.")

        duplicate_count = int(frame[primary_key].duplicated().sum())

        if duplicate_count:
            errors.append(f"{table_name}.{primary_key} contains {duplicate_count} duplicates.")

    relationships = [
        (
            "orders",
            "customer_id",
            "customers",
            "customer_id",
        ),
        (
            "orders",
            "campaign_id",
            "campaigns",
            "campaign_id",
        ),
        (
            "order_items",
            "order_id",
            "orders",
            "order_id",
        ),
        (
            "order_items",
            "product_id",
            "products",
            "product_id",
        ),
        (
            "payments",
            "order_id",
            "orders",
            "order_id",
        ),
        (
            "returns",
            "order_id",
            "orders",
            "order_id",
        ),
        (
            "returns",
            "order_item_id",
            "order_items",
            "order_item_id",
        ),
        (
            "returns",
            "customer_id",
            "customers",
            "customer_id",
        ),
        (
            "website_sessions",
            "customer_id",
            "customers",
            "customer_id",
        ),
        (
            "website_sessions",
            "order_id",
            "orders",
            "order_id",
        ),
        (
            "digital_events",
            "session_id",
            "website_sessions",
            "session_id",
        ),
        (
            "digital_events",
            "product_id",
            "products",
            "product_id",
        ),
        (
            "subscriptions",
            "customer_id",
            "customers",
            "customer_id",
        ),
        (
            "support_cases",
            "customer_id",
            "customers",
            "customer_id",
        ),
        (
            "support_cases",
            "order_id",
            "orders",
            "order_id",
        ),
        (
            "loyalty_activities",
            "customer_id",
            "customers",
            "customer_id",
        ),
        (
            "loyalty_activities",
            "order_id",
            "orders",
            "order_id",
        ),
    ]

    for (
        child_name,
        child_column,
        parent_name,
        parent_column,
    ) in relationships:
        missing_count = _missing_references(
            tables[child_name],
            child_column,
            tables[parent_name],
            parent_column,
        )

        if missing_count:
            errors.append(
                f"{child_name}."
                f"{child_column} has "
                f"{missing_count} missing "
                "references to "
                f"{parent_name}."
                f"{parent_column}."
            )

    order_items = tables["order_items"]

    orders = tables["orders"]

    item_totals = order_items.groupby(
        "order_id",
        as_index=False,
    ).agg(
        calculated_subtotal=(
            "line_total",
            "sum",
        )
    )

    reconciled = orders.merge(
        item_totals,
        on="order_id",
        how="left",
    )

    subtotal_difference = (
        reconciled["subtotal"] - reconciled["calculated_subtotal"].fillna(0.0)
    ).abs()

    reconciliation_failures = int((subtotal_difference > 0.01).sum())

    if reconciliation_failures:
        errors.append(f"{reconciliation_failures} orders do not reconcile to order items.")

    expected_total = (
        orders["subtotal"]
        - orders["discount_amount"]
        + orders["shipping_amount"]
        + orders["tax_amount"]
    ).round(2)

    total_failures = int(((orders["order_total"] - expected_total).abs() > 0.01).sum())

    if total_failures:
        errors.append(f"{total_failures} order totals fail the financial formula.")

    payments = tables["payments"]

    if payments["order_id"].duplicated().any():
        errors.append("Payments contain more than one record for an order.")

    payment_reconciliation = payments.merge(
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
        (
            (
                payment_reconciliation["refund_amount"] - payment_reconciliation["returned_amount"]
            ).abs()
            > 0.01
        ).sum()
    )

    if refund_failures:
        errors.append(f"{refund_failures} payment refunds do not reconcile to returned amounts.")

    if (orders["order_total"] < 0).any():
        errors.append("Orders contain negative order totals.")

    if (order_items["quantity"] <= 0).any():
        errors.append("Order items contain non-positive quantities.")

    if (tables["returns"]["return_amount"] < 0).any():
        errors.append("Returns contain negative return amounts.")

    converted_sessions = tables["website_sessions"].query("converted == True")

    if converted_sessions["order_id"].isna().any():
        errors.append("Converted website sessions must reference an order.")

    purchase_events = tables["digital_events"].query("event_type == 'purchase'")

    if len(purchase_events) != len(converted_sessions):
        warnings.append("Purchase-event count does not exactly equal converted-session count.")

    return {
        "passed": not errors,
        "errors": errors,
        "warnings": warnings,
        "table_count": len(tables),
        "row_counts": {name: int(len(frame)) for name, frame in tables.items()},
    }


def assert_valid_bundle(
    tables: Mapping[
        str,
        pd.DataFrame,
    ],
) -> dict[str, Any]:
    """Validate a bundle and raise a detailed error when checks fail."""

    report = validate_bundle(tables)

    if not report["passed"]:
        formatted_errors = "\n".join(f"- {error}" for error in report["errors"])

        raise ValueError(f"Synthetic data validation failed:\n{formatted_errors}")

    return report
