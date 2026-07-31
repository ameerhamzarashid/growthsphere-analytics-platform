"""Typed event contracts for GrowthSphere streaming."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class EventType(StrEnum):
    """Supported Stage 4 business-event types."""

    CUSTOMER_SNAPSHOT = "customer.snapshot"
    ORDER_CREATED = "order.created"
    WEBSITE_INTERACTION = "website.interaction"


class CustomerEventPayload(BaseModel):
    """Customer features required by downstream streaming use cases."""

    model_config = ConfigDict(extra="forbid")

    customer_id: str
    customer_segment: str
    region: str
    marketing_opt_in: bool
    loyalty_member: bool
    activity_score: float
    churn_tendency: float


class OrderEventPayload(BaseModel):
    """Order fields required by real-time revenue and anomaly processing."""

    model_config = ConfigDict(extra="forbid")

    order_id: str
    customer_id: str
    campaign_id: str | None = None
    channel: str
    order_status: str
    order_total: float
    returned_amount: float
    net_revenue: float
    currency: str


class WebsiteEventPayload(BaseModel):
    """Digital interaction fields required by funnel processing."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    session_id: str
    event_type: str
    product_id: str | None = None
    page_name: str


class EventEnvelope(BaseModel):
    """Versioned Kafka event envelope shared by all business topics."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    event_id: str = Field(min_length=1)
    event_type: EventType
    occurred_at: datetime
    produced_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    source_system: Literal["growthsphere.synthetic"] = "growthsphere.synthetic"
    entity_id: str = Field(min_length=1)
    payload: dict[str, Any]


class DeadLetterRecord(BaseModel):
    """Failure record published when a message cannot be validated."""

    model_config = ConfigDict(extra="forbid")

    failed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    source_topic: str
    source_partition: int
    source_offset: int
    message_key: str | None = None
    original_value: str
    error_type: str
    error_message: str
