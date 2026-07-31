"""Validated Kafka consumption with dead-letter handling and checkpoints."""

from __future__ import annotations

from typing import Any, Protocol, cast

from growthsphere.streaming.checkpoint import CheckpointStore
from growthsphere.streaming.config import StreamingConfig
from growthsphere.streaming.models import DeadLetterRecord
from growthsphere.streaming.serialization import decode_and_validate_event
from growthsphere.streaming.sink import JsonlEventSink


class MessageClient(Protocol):
    """Kafka message methods used by the consumer service."""

    def error(
        self,
    ) -> Any: ...

    def topic(
        self,
    ) -> str: ...

    def partition(
        self,
    ) -> int: ...

    def offset(
        self,
    ) -> int: ...

    def key(
        self,
    ) -> bytes | None: ...

    def value(
        self,
    ) -> bytes | None: ...

    def timestamp(
        self,
    ) -> tuple[int, int]: ...


class ConsumerClient(Protocol):
    """Small consumer interface used by production code and tests."""

    def subscribe(
        self,
        topics: list[str],
    ) -> None: ...

    def poll(
        self,
        timeout: float,
    ) -> MessageClient | None: ...

    def commit(
        self,
        message: MessageClient,
        asynchronous: bool = False,
    ) -> Any: ...

    def close(
        self,
    ) -> None: ...


class DeadLetterProducerClient(Protocol):
    """Producer operations required for dead-letter publication."""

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


class KafkaStreamConsumer:
    """Consume, validate, sink and commit Kafka events."""

    def __init__(
        self,
        config: StreamingConfig,
        *,
        group_id: str | None = None,
        consumer: ConsumerClient | None = None,
        dead_letter_producer: (DeadLetterProducerClient | None) = None,
        sink: JsonlEventSink | None = None,
        checkpoint_store: (CheckpointStore | None) = None,
    ) -> None:
        """Create or accept Kafka clients and persistence components."""

        self.config = config

        resolved_group_id = group_id or config.consumer.group_id

        if consumer is None:
            from confluent_kafka import Consumer

            self.consumer = cast(
                ConsumerClient,
                Consumer(
                    {
                        "bootstrap.servers": (config.kafka.bootstrap_server_string),
                        "client.id": (f"{config.kafka.client_id}-consumer"),
                        "group.id": (resolved_group_id),
                        "auto.offset.reset": (config.consumer.auto_offset_reset),
                        "enable.auto.commit": False,
                        "enable.auto.offset.store": False,
                    }
                ),
            )

        else:
            self.consumer = consumer

        if dead_letter_producer is None:
            from confluent_kafka import Producer

            self.dead_letter_producer = cast(
                DeadLetterProducerClient,
                Producer(
                    {
                        "bootstrap.servers": (config.kafka.bootstrap_server_string),
                        "client.id": (f"{config.kafka.client_id}-dead-letter"),
                        "acks": "all",
                        "enable.idempotence": True,
                    }
                ),
            )

        else:
            self.dead_letter_producer = dead_letter_producer

        self.sink = sink or JsonlEventSink(config.consumer.output_root)

        self.checkpoint_store = checkpoint_store or CheckpointStore(config.consumer.checkpoint_path)

    def run(
        self,
        *,
        max_messages: int = 0,
        max_idle_polls: int | None = None,
    ) -> dict[str, Any]:
        """Consume until the message or idle-poll limit is reached."""

        topics = list(self.config.kafka.topics.business_topics())

        self.consumer.subscribe(topics)

        resolved_idle_limit = max_idle_polls or self.config.consumer.max_idle_polls

        processed = 0
        valid = 0
        invalid = 0
        idle_polls = 0

        sink_paths: set[str] = set()

        try:
            while True:
                if max_messages > 0 and processed >= max_messages:
                    break

                message = self.consumer.poll(self.config.consumer.poll_timeout_seconds)

                if message is None:
                    idle_polls += 1

                    if idle_polls >= resolved_idle_limit:
                        break

                    continue

                idle_polls = 0

                message_error = message.error()

                if message_error is not None:
                    if self._is_partition_eof(message_error):
                        continue

                    raise RuntimeError(f"Kafka consumer error: {message_error}")

                topic = message.topic()
                partition = message.partition()
                offset = message.offset()

                raw_value = message.value() or b""

                raw_key = message.key()

                (
                    timestamp_type,
                    timestamp_ms,
                ) = message.timestamp()

                resolved_timestamp = (
                    timestamp_ms if (timestamp_type >= 0 and timestamp_ms >= 0) else None
                )

                try:
                    event = decode_and_validate_event(
                        topic,
                        raw_value,
                        self.config.kafka.topics,
                    )

                    sink_path = self.sink.write(
                        topic=topic,
                        partition=partition,
                        offset=offset,
                        kafka_timestamp_ms=(resolved_timestamp),
                        event=event,
                    )

                    sink_paths.add(sink_path.as_posix())

                    valid += 1

                except Exception as error:
                    self._publish_dead_letter(
                        topic=topic,
                        partition=partition,
                        offset=offset,
                        raw_key=raw_key,
                        raw_value=raw_value,
                        error=error,
                    )

                    invalid += 1

                self.consumer.commit(
                    message=message,
                    asynchronous=False,
                )

                self.checkpoint_store.update(
                    topic,
                    partition,
                    offset + 1,
                )

                self.checkpoint_store.save()

                processed += 1

        finally:
            remaining = self.dead_letter_producer.flush(30.0)

            self.consumer.close()

        if remaining:
            raise RuntimeError(f"Dead-letter producer still has {remaining} undelivered messages.")

        return {
            "processed": processed,
            "valid": valid,
            "invalid": invalid,
            "idle_polls": idle_polls,
            "sink_paths": sorted(sink_paths),
            "checkpoint_path": (self.checkpoint_store.path.as_posix()),
        }

    @staticmethod
    def _is_partition_eof(
        error: Any,
    ) -> bool:
        """Return whether an error represents partition end-of-file."""

        if not hasattr(
            error,
            "code",
        ):
            return False

        from confluent_kafka import KafkaError

        return bool(error.code() == KafkaError._PARTITION_EOF)

    def _publish_dead_letter(
        self,
        *,
        topic: str,
        partition: int,
        offset: int,
        raw_key: bytes | None,
        raw_value: bytes,
        error: Exception,
    ) -> None:
        """Publish one invalid source message to the dead-letter topic."""

        record = DeadLetterRecord(
            source_topic=topic,
            source_partition=partition,
            source_offset=offset,
            message_key=(
                raw_key.decode(
                    "utf-8",
                    errors="replace",
                )
                if raw_key is not None
                else None
            ),
            original_value=(
                raw_value.decode(
                    "utf-8",
                    errors="replace",
                )
            ),
            error_type=(type(error).__name__),
            error_message=str(error),
        )

        delivery_errors: list[str] = []

        def delivery_callback(
            delivery_error: Any,
            message: Any,
        ) -> None:
            del message

            if delivery_error is not None:
                delivery_errors.append(str(delivery_error))

        self.dead_letter_producer.produce(
            self.config.kafka.topics.dead_letter,
            key=raw_key,
            value=(record.model_dump_json().encode("utf-8")),
            on_delivery=(delivery_callback),
        )

        self.dead_letter_producer.poll(0)

        remaining = self.dead_letter_producer.flush(30.0)

        if remaining or delivery_errors:
            details = "; ".join(delivery_errors) or (f"{remaining} undelivered messages")

            raise RuntimeError(f"Dead-letter publication failed: {details}")
