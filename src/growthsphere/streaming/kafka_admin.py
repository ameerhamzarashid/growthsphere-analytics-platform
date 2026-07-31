"""Kafka topic administration for the Stage 4 local environment."""

from __future__ import annotations

from typing import Any

from growthsphere.streaming.config import StreamingConfig


def build_topic_definitions(
    config: StreamingConfig,
) -> list[Any]:
    """Build topic definitions for all business and dead-letter topics."""

    from confluent_kafka.admin import NewTopic

    topics = config.kafka.topics

    return [
        NewTopic(
            topic,
            num_partitions=(topics.partitions),
            replication_factor=(topics.replication_factor),
        )
        for topic in topics.all_topics()
    ]


def ensure_topics(
    config: StreamingConfig,
) -> dict[str, str]:
    """Create missing topics and report created or existing status."""

    from confluent_kafka import KafkaException
    from confluent_kafka.admin import AdminClient

    admin = AdminClient(
        {
            "bootstrap.servers": (config.kafka.bootstrap_server_string),
            "client.id": (f"{config.kafka.client_id}-admin"),
            "socket.timeout.ms": (config.kafka.request_timeout_seconds * 1000),
        }
    )

    futures = admin.create_topics(
        build_topic_definitions(config),
        request_timeout=(config.kafka.request_timeout_seconds),
    )

    results: dict[str, str] = {}

    for (
        topic_name,
        future,
    ) in futures.items():
        try:
            future.result(timeout=(config.kafka.request_timeout_seconds))

            results[topic_name] = "created"

        except KafkaException as error:
            error_text = str(error)

            if "TOPIC_ALREADY_EXISTS" in error_text:
                results[topic_name] = "existing"

            else:
                raise RuntimeError(f"Unable to create Kafka topic {topic_name}: {error}") from error

        except Exception as error:
            raise RuntimeError(f"Unable to create Kafka topic {topic_name}: {error}") from error

    return results


def topic_names(
    config: StreamingConfig,
) -> list[str]:
    """Return topic names in deterministic display order."""

    return list(config.kafka.topics.all_topics())


def build_admin_summary(
    config: StreamingConfig,
    statuses: dict[str, str],
) -> dict[str, Any]:
    """Return a JSON-safe topic administration summary."""

    return {
        "bootstrap_servers": (config.kafka.bootstrap_servers),
        "topics": [
            {
                "name": topic,
                "status": statuses[topic],
                "partitions": (config.kafka.topics.partitions),
                "replication_factor": (config.kafka.topics.replication_factor),
            }
            for topic in topic_names(config)
        ],
    }
