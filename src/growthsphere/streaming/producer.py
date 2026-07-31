"""Reliable Kafka event publishing for GrowthSphere."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Protocol, cast

from growthsphere.streaming.config import StreamingConfig
from growthsphere.streaming.models import EventEnvelope
from growthsphere.streaming.serialization import encode_event


class ProducerClient(Protocol):
    """Small producer interface used by production code and tests."""

    def produce(
        self,
        topic: str,
        *,
        key: bytes | None = None,
        value: bytes | None = None,
        on_delivery: Any = None,
    ) -> None: ...

    def poll(
        self,
        timeout: float,
    ) -> int: ...

    def flush(
        self,
        timeout: float | None = None,
    ) -> int: ...


@dataclass(slots=True)
class DeliveryTracker:
    """Track asynchronous delivery outcomes."""

    delivered: int = 0
    errors: list[str] = field(default_factory=list)

    def callback(
        self,
        error: Any,
        message: Any,
    ) -> None:
        """Record one Kafka delivery callback."""

        del message

        if error is not None:
            self.errors.append(str(error))
            return

        self.delivered += 1


class KafkaEventPublisher:
    """Publish event envelopes with delivery confirmation."""

    def __init__(
        self,
        config: StreamingConfig,
        producer: ProducerClient | None = None,
    ) -> None:
        """Create or accept a Kafka producer client."""

        self.config = config

        if producer is None:
            from confluent_kafka import Producer

            self.producer = cast(
                ProducerClient,
                Producer(
                    {
                        "bootstrap.servers": (config.kafka.bootstrap_server_string),
                        "client.id": (f"{config.kafka.client_id}-producer"),
                        "acks": (config.producer.acks),
                        "compression.type": (config.producer.compression_type),
                        "enable.idempotence": (config.producer.enable_idempotence),
                        "linger.ms": (config.producer.linger_ms),
                        "batch.num.messages": (config.producer.batch_num_messages),
                    }
                ),
            )

        else:
            self.producer = producer

    def publish(
        self,
        records: Iterable[tuple[str, EventEnvelope]],
    ) -> dict[str, Any]:
        """Publish records and require every delivery confirmation."""

        tracker = DeliveryTracker()
        queued = 0
        per_topic: dict[str, int] = {}

        for topic, event in records:
            encoded_value = encode_event(event)

            encoded_key = event.entity_id.encode("utf-8")

            while True:
                try:
                    self.producer.produce(
                        topic,
                        key=encoded_key,
                        value=encoded_value,
                        on_delivery=(tracker.callback),
                    )
                    break

                except BufferError:
                    self.producer.poll(0.5)

            self.producer.poll(0)

            queued += 1

            per_topic[topic] = (
                per_topic.get(
                    topic,
                    0,
                )
                + 1
            )

        remaining = self.producer.flush(30.0)

        if remaining:
            raise RuntimeError(f"Kafka producer still has {remaining} undelivered messages.")

        if tracker.errors:
            joined_errors = "; ".join(tracker.errors)

            raise RuntimeError(f"Kafka delivery failed: {joined_errors}")

        if tracker.delivered != queued:
            raise RuntimeError(
                f"Expected {queued} delivery confirmations, received {tracker.delivered}."
            )

        return {
            "queued": queued,
            "delivered": (tracker.delivered),
            "per_topic": per_topic,
        }

    def publish_raw(
        self,
        topic: str,
        key: bytes,
        value: bytes,
    ) -> None:
        """Publish one raw message for dead-letter demonstrations."""

        tracker = DeliveryTracker()

        self.producer.produce(
            topic,
            key=key,
            value=value,
            on_delivery=(tracker.callback),
        )

        remaining = self.producer.flush(30.0)

        if remaining or tracker.errors or tracker.delivered != 1:
            raise RuntimeError("Raw Kafka demonstration message was not delivered successfully.")
