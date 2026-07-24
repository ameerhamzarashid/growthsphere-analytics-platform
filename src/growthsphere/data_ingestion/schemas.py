"""Minimum source schemas required by the Stage 3 ingestion framework."""

from dataclasses import dataclass


@dataclass(
    frozen=True,
    slots=True,
)
class TableSchema:
    """Required columns, primary key and empty-table policy."""

    primary_key: str
    required_columns: tuple[str, ...]
    allow_empty: bool = False


TABLE_SCHEMAS: dict[str, TableSchema] = {
    "customers": TableSchema(
        primary_key="customer_id",
        required_columns=(
            "customer_id",
            "first_name",
            "last_name",
            "email",
            "signup_date",
            "region",
            "customer_segment",
            "activity_score",
            "churn_tendency",
        ),
    ),
    "products": TableSchema(
        primary_key="product_id",
        required_columns=(
            "product_id",
            "sku",
            "product_name",
            "category",
            "subcategory",
            "list_price",
            "cost_price",
            "currency",
            "is_active",
        ),
    ),
    "campaigns": TableSchema(
        primary_key="campaign_id",
        required_columns=(
            "campaign_id",
            "campaign_name",
            "channel",
            "objective",
            "start_date",
            "end_date",
            "budget",
            "actual_spend",
        ),
    ),
    "orders": TableSchema(
        primary_key="order_id",
        required_columns=(
            "order_id",
            "customer_id",
            "order_timestamp",
            "channel",
            "order_status",
            "subtotal",
            "order_total",
            "returned_amount",
            "net_revenue",
        ),
    ),
    "order_items": TableSchema(
        primary_key="order_item_id",
        required_columns=(
            "order_item_id",
            "order_id",
            "product_id",
            "quantity",
            "unit_price",
            "line_total",
        ),
    ),
    "payments": TableSchema(
        primary_key="payment_id",
        required_columns=(
            "payment_id",
            "order_id",
            "payment_timestamp",
            "payment_method",
            "payment_status",
            "payment_amount",
            "refund_amount",
        ),
    ),
    "returns": TableSchema(
        primary_key="return_id",
        required_columns=(
            "return_id",
            "order_id",
            "order_item_id",
            "customer_id",
            "return_timestamp",
            "return_quantity",
            "return_status",
            "return_amount",
            "refunded_amount",
        ),
        allow_empty=True,
    ),
    "website_sessions": TableSchema(
        primary_key="session_id",
        required_columns=(
            "session_id",
            "session_start",
            "session_end",
            "device_type",
            "traffic_source",
            "converted",
        ),
    ),
    "digital_events": TableSchema(
        primary_key="event_id",
        required_columns=(
            "event_id",
            "session_id",
            "event_timestamp",
            "event_type",
            "page_name",
        ),
    ),
    "subscriptions": TableSchema(
        primary_key="subscription_id",
        required_columns=(
            "subscription_id",
            "customer_id",
            "plan_name",
            "start_date",
            "subscription_status",
            "monthly_fee",
            "billing_cycle",
        ),
        allow_empty=True,
    ),
    "support_cases": TableSchema(
        primary_key="case_id",
        required_columns=(
            "case_id",
            "customer_id",
            "opened_timestamp",
            "contact_channel",
            "issue_type",
            "priority",
            "case_status",
        ),
        allow_empty=True,
    ),
    "loyalty_activities": TableSchema(
        primary_key="loyalty_activity_id",
        required_columns=(
            "loyalty_activity_id",
            "customer_id",
            "activity_timestamp",
            "activity_type",
            "points_change",
            "points_value",
        ),
        allow_empty=True,
    ),
}
