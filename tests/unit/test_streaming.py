"""Tests for GrowthSphere Stage 4 Kafka streaming components."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from growthsphere.streaming.checkpoint import CheckpointStore
from growthsphere.streaming.config import StreamingConfig
from growthsphere.streaming.consumer import KafkaStreamConsumer
from growthsphere.streaming.models import (
    EventEnvelope,
    EventType,
)
from growthsphere.streaming.producer import KafkaEventPublisher
from growthsphere.streaming.serialization import (
    decode_and_validate_event,
    encode_event,
)
from growthsphere.streaming.sink import JsonlEventSink
from growthsphere.streaming.sources import iter_stream_events


class FakeDeliveredMessage:
    """Minimal delivery callback message."""


class FakeProducer:
    """In-memory Kafka producer used by unit tests."""

    def __init__(
        self,
    ) -> None:
        self.records: list[dict[str, Any]] = []

    def produce(
        self,
        topic: str,
        *,
        key: bytes | None = None,
        value: bytes | None = None,
        on_delivery: (
            Callable[
                [Any, Any],
                None,
            ]
            | None
        ) = None,
    ) -> None:
        self.records.append(
            {
                "topic": topic,
                "key": key,
                "value": value,
            }
        )

        if on_delivery is not None:
            on_delivery(
                None,
                FakeDeliveredMessage(),
            )

    def poll(
        self,
        timeout: float,
    ) -> int:
        del timeout
        return 0

    def flush(
        self,
        timeout: float | None = None,
    ) -> int:
        del timeout
        return 0


class FakeMessage:
    """In-memory Kafka consumer message."""

    def __init__(
        self,
        *,
        topic: str,
        value: bytes,
        offset: int,
        key: bytes | None = None,
        partition: int = 0,
    ) -> None:
        self._topic = topic
        self._value = value
        self._offset = offset
        self._key = key
        self._partition = partition

    def error(
        self,
    ) -> None:
        return None

    def topic(
        self,
    ) -> str:
        return self._topic

    def partition(
        self,
    ) -> int:
        return self._partition

    def offset(
        self,
    ) -> int:
        return self._offset

    def key(
        self,
    ) -> bytes | None:
        return self._key

    def value(
        self,
    ) -> bytes:
        return self._value

    def timestamp(
        self,
    ) -> tuple[int, int]:
        return (
            1,
            1_735_689_600_000,
        )


class FakeConsumer:
    """In-memory Kafka consumer used by unit tests."""

    def __init__(
        self,
        messages: list[FakeMessage],
    ) -> None:
        self.messages = list(messages)
        self.subscriptions: list[str] = []
        self.committed_offsets: list[int] = []
        self.closed = False

    def subscribe(
        self,
        topics: list[str],
    ) -> None:
        self.subscriptions = topics

    def poll(
        self,
        timeout: float,
    ) -> FakeMessage | None:
        del timeout

        if self.messages:
            return self.messages.pop(0)

        return None

    def commit(
        self,
        message: FakeMessage,
        asynchronous: bool = False,
    ) -> None:
        assert asynchronous is False

        self.committed_offsets.append(message.offset())

    def close(
        self,
    ) -> None:
        self.closed = True


def build_customer_event() -> EventEnvelope:
    """Return one valid customer snapshot event."""

    return EventEnvelope(
        event_id="event-1",
        event_type=(EventType.CUSTOMER_SNAPSHOT),
        occurred_at=("2025-01-01T00:00:00Z"),
        entity_id="CUS0000001",
        payload={
            "customer_id": "CUS0000001",
            "customer_segment": ("mainstream"),
            "region": "North East",
            "marketing_opt_in": True,
            "loyalty_member": True,
            "activity_score": 1.2,
            "churn_tendency": 0.2,
        },
    )


def build_stage2_frames() -> dict[str, pd.DataFrame]:
    """Create the Stage 2 frames used by the event adapter."""

    return {
        "customers": pd.DataFrame(
            [
                {
                    "customer_id": ("CUS0000001"),
                    "signup_date": ("2025-01-01"),
                    "customer_segment": ("mainstream"),
                    "region": ("North East"),
                    "marketing_opt_in": True,
                    "loyalty_member": True,
                    "activity_score": 1.2,
                    "churn_tendency": 0.2,
                }
            ]
        ),
        "orders": pd.DataFrame(
            [
                {
                    "order_id": ("ORD00000001"),
                    "customer_id": ("CUS0000001"),
                    "campaign_id": None,
                    "order_timestamp": ("2025-01-02T10:00:00"),
                    "channel": "web",
                    "order_status": ("completed"),
                    "order_total": 120.0,
                    "returned_amount": 0.0,
                    "net_revenue": 120.0,
                    "currency": "GBP",
                }
            ]
        ),
        "digital_events": (
            pd.DataFrame(
                [
                    {
                        "event_id": ("EVT0000000001"),
                        "session_id": ("SES000000001"),
                        "event_timestamp": ("2025-01-02T09:50:00"),
                        "event_type": ("product_view"),
                        "product_id": ("PRD000001"),
                        "page_name": ("product_detail"),
                    }
                ]
            )
        ),
    }


def test_topic_aware_serialization_accepts_valid_event() -> None:
    """A valid customer event should round-trip."""

    config = StreamingConfig()

    event = build_customer_event()

    decoded = decode_and_validate_event(
        config.kafka.topics.customers,
        encode_event(event),
        config.kafka.topics,
    )

    assert decoded.event_type is EventType.CUSTOMER_SNAPSHOT

    assert decoded.payload["customer_id"] == "CUS0000001"


def test_topic_aware_serialization_rejects_wrong_topic() -> None:
    """An event published to the wrong topic must fail."""

    config = StreamingConfig()

    with pytest.raises(
        ValueError,
        match="requires event_type",
    ):
        decode_and_validate_event(
            config.kafka.topics.orders,
            encode_event(build_customer_event()),
            config.kafka.topics,
        )


def test_stage2_sources_create_one_event_per_stream(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The adapter should create all three event contracts."""

    from growthsphere.streaming import sources

    frames = build_stage2_frames()

    def fake_read_table(
        source_root: Path,
        table_name: str,
    ) -> pd.DataFrame:
        del source_root
        return frames[table_name]

    monkeypatch.setattr(
        sources,
        "_read_table",
        fake_read_table,
    )

    config = StreamingConfig.model_validate({"source": {"root": tmp_path}})

    customer_records = list(
        iter_stream_events(
            config,
            "customers",
        )
    )

    order_records = list(
        iter_stream_events(
            config,
            "orders",
        )
    )

    website_records = list(
        iter_stream_events(
            config,
            "website",
        )
    )

    assert len(customer_records) == 1
    assert len(order_records) == 1
    assert len(website_records) == 1

    assert customer_records[0][1].event_type is EventType.CUSTOMER_SNAPSHOT

    assert order_records[0][1].event_type is EventType.ORDER_CREATED

    assert website_records[0][1].event_type is EventType.WEBSITE_INTERACTION


def test_publisher_confirms_all_deliveries() -> None:
    """The publisher should account for every callback."""

    config = StreamingConfig()

    fake_producer = FakeProducer()

    publisher = KafkaEventPublisher(
        config,
        producer=fake_producer,
    )

    summary = publisher.publish(
        [
            (
                config.kafka.topics.customers,
                build_customer_event(),
            )
        ]
    )

    assert summary["queued"] == 1
    assert summary["delivered"] == 1

    assert summary["per_topic"] == {config.kafka.topics.customers: 1}

    assert len(fake_producer.records) == 1


def test_consumer_sinks_valid_message_and_dead_letters_invalid_message(
    tmp_path: Path,
) -> None:
    """Valid messages should land and invalid ones enter the DLQ."""

    config = StreamingConfig.model_validate(
        {
            "consumer": {
                "output_root": (tmp_path / "consumed"),
                "checkpoint_path": (tmp_path / "checkpoint.json"),
                "poll_timeout_seconds": 0.01,
                "max_idle_polls": 1,
            }
        }
    )

    valid_message = FakeMessage(
        topic=(config.kafka.topics.customers),
        value=encode_event(build_customer_event()),
        key=b"CUS0000001",
        offset=0,
    )

    invalid_message = FakeMessage(
        topic=(config.kafka.topics.website),
        value=(b'{"event_type":"wrong.contract","payload":{}}'),
        key=b"invalid",
        offset=1,
    )

    fake_consumer = FakeConsumer(
        [
            valid_message,
            invalid_message,
        ]
    )

    fake_dlq_producer = FakeProducer()

    sink = JsonlEventSink(
        tmp_path / "consumed",
        run_id="test-run",
    )

    checkpoint = CheckpointStore(tmp_path / "checkpoint.json")

    service = KafkaStreamConsumer(
        config,
        consumer=fake_consumer,
        dead_letter_producer=(fake_dlq_producer),
        sink=sink,
        checkpoint_store=checkpoint,
    )

    summary = service.run(max_messages=2)

    assert summary["processed"] == 2
    assert summary["valid"] == 1
    assert summary["invalid"] == 1

    assert fake_consumer.committed_offsets == [0, 1]

    assert fake_consumer.closed is True

    assert len(fake_dlq_producer.records) == 1

    assert fake_dlq_producer.records[0]["topic"] == config.kafka.topics.dead_letter

    sink_path = Path(summary["sink_paths"][0])

    lines = sink_path.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 1

    assert json.loads(lines[0])["event"]["entity_id"] == "CUS0000001"

    checkpoint_payload = json.loads((tmp_path / "checkpoint.json").read_text(encoding="utf-8"))

    assert checkpoint_payload["offsets"][config.kafka.topics.customers]["0"] == 1

    assert checkpoint_payload["offsets"][config.kafka.topics.website]["0"] == 2
