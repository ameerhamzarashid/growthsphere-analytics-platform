"""Convert Stage 2 Parquet tables into deterministic Kafka events."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from uuid import NAMESPACE_URL, uuid5

import pandas as pd

from growthsphere.streaming.config import StreamingConfig
from growthsphere.streaming.models import EventEnvelope, EventType

STREAM_NAMES = ("customers", "orders", "website")


def _normalise_optional_string(value: Any) -> str | None:
    """Convert a scalar pandas missing value to None and preserve strings."""

    if bool(pd.isna(cast(Any, value))):
        return None

    return str(value)


def _to_utc_datetime(value: Any) -> datetime:
    """Convert a pandas-compatible timestamp into an aware UTC datetime."""

    timestamp = pd.Timestamp(cast(Any, value))

    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize("UTC")
    else:
        timestamp = timestamp.tz_convert("UTC")

    converted = timestamp.to_pydatetime()

    if not isinstance(converted, datetime):
        raise TypeError("Timestamp conversion did not return a datetime value.")

    return converted


def _to_float(value: Any) -> float:
    """Convert a numeric pandas scalar into a built-in float."""

    return float(cast(Any, value))


def _stable_event_id(
    event_type: EventType,
    entity_id: str,
    occurred_at: datetime,
) -> str:
    """Build a reproducible identifier for replay-safe event generation."""

    identity = f"{event_type.value}:{entity_id}:{occurred_at.isoformat()}"

    return str(
        uuid5(
            NAMESPACE_URL,
            identity,
        )
    )


def _read_table(
    source_root: Path,
    table_name: str,
) -> pd.DataFrame:
    """Read one required Stage 2 Parquet table."""

    path = source_root / f"{table_name}.parquet"

    if not path.exists():
        raise FileNotFoundError(f"Stage 2 source file not found: {path}")

    return pd.read_parquet(path)


def iter_customer_events(
    source_root: Path,
    limit: int | None = None,
) -> Iterator[EventEnvelope]:
    """Yield customer snapshot events."""

    frame = _read_table(
        source_root,
        "customers",
    )

    if limit is not None:
        frame = frame.head(limit)

    for row in frame.itertuples(index=False):
        occurred_at = _to_utc_datetime(row.signup_date)

        entity_id = str(row.customer_id)

        yield EventEnvelope(
            event_id=_stable_event_id(
                EventType.CUSTOMER_SNAPSHOT,
                entity_id,
                occurred_at,
            ),
            event_type=(EventType.CUSTOMER_SNAPSHOT),
            occurred_at=occurred_at,
            produced_at=datetime.now(UTC),
            entity_id=entity_id,
            payload={
                "customer_id": entity_id,
                "customer_segment": str(row.customer_segment),
                "region": str(row.region),
                "marketing_opt_in": bool(row.marketing_opt_in),
                "loyalty_member": bool(row.loyalty_member),
                "activity_score": _to_float(row.activity_score),
                "churn_tendency": _to_float(row.churn_tendency),
            },
        )


def iter_order_events(
    source_root: Path,
    limit: int | None = None,
) -> Iterator[EventEnvelope]:
    """Yield order creation events."""

    frame = _read_table(
        source_root,
        "orders",
    )

    if limit is not None:
        frame = frame.head(limit)

    for row in frame.itertuples(index=False):
        occurred_at = _to_utc_datetime(row.order_timestamp)

        entity_id = str(row.order_id)

        yield EventEnvelope(
            event_id=_stable_event_id(
                EventType.ORDER_CREATED,
                entity_id,
                occurred_at,
            ),
            event_type=(EventType.ORDER_CREATED),
            occurred_at=occurred_at,
            produced_at=datetime.now(UTC),
            entity_id=entity_id,
            payload={
                "order_id": entity_id,
                "customer_id": str(row.customer_id),
                "campaign_id": (_normalise_optional_string(row.campaign_id)),
                "channel": str(row.channel),
                "order_status": str(row.order_status),
                "order_total": _to_float(row.order_total),
                "returned_amount": _to_float(row.returned_amount),
                "net_revenue": _to_float(row.net_revenue),
                "currency": str(row.currency),
            },
        )


def iter_website_events(
    source_root: Path,
    limit: int | None = None,
) -> Iterator[EventEnvelope]:
    """Yield digital interaction events."""

    frame = _read_table(
        source_root,
        "digital_events",
    )

    if limit is not None:
        frame = frame.head(limit)

    for row in frame.itertuples(index=False):
        occurred_at = _to_utc_datetime(row.event_timestamp)

        entity_id = str(row.event_id)

        yield EventEnvelope(
            event_id=_stable_event_id(
                EventType.WEBSITE_INTERACTION,
                entity_id,
                occurred_at,
            ),
            event_type=(EventType.WEBSITE_INTERACTION),
            occurred_at=occurred_at,
            produced_at=datetime.now(UTC),
            entity_id=entity_id,
            payload={
                "event_id": entity_id,
                "session_id": str(row.session_id),
                "event_type": str(row.event_type),
                "product_id": (_normalise_optional_string(row.product_id)),
                "page_name": str(row.page_name),
            },
        )


def iter_stream_events(
    config: StreamingConfig,
    stream_name: str,
    limit: int | None = None,
) -> Iterator[tuple[str, EventEnvelope]]:
    """Yield topic and event pairs for one configured stream."""

    source_root = config.source.root
    topics = config.kafka.topics

    if stream_name == "customers":
        for event in iter_customer_events(
            source_root,
            limit,
        ):
            yield topics.customers, event

        return

    if stream_name == "orders":
        for event in iter_order_events(
            source_root,
            limit,
        ):
            yield topics.orders, event

        return

    if stream_name == "website":
        for event in iter_website_events(
            source_root,
            limit,
        ):
            yield topics.website, event

        return

    raise ValueError(f"Unsupported stream name: {stream_name}")
