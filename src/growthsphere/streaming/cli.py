"""Command-line interface for GrowthSphere Stage 4 Kafka streaming."""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Iterator, Sequence
from itertools import chain
from pathlib import Path
from typing import Any

from growthsphere.logging_config import configure_logging
from growthsphere.settings import get_settings
from growthsphere.streaming.config import load_streaming_config
from growthsphere.streaming.consumer import KafkaStreamConsumer
from growthsphere.streaming.kafka_admin import (
    build_admin_summary,
    ensure_topics,
)
from growthsphere.streaming.producer import KafkaEventPublisher
from growthsphere.streaming.sources import (
    STREAM_NAMES,
    iter_stream_events,
)

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the Stage 4 command-line interface."""

    parser = argparse.ArgumentParser(
        description=("Run GrowthSphere Kafka topic, producer and consumer workflows.")
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/streaming.yaml"),
        help=("Path to the Stage 4 YAML configuration."),
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(
        "topics",
        help=("Create the configured Kafka topics."),
    )

    produce_parser = subparsers.add_parser(
        "produce",
        help=("Replay Stage 2 Parquet records as Kafka events."),
    )

    produce_parser.add_argument(
        "--stream",
        choices=[
            "all",
            *STREAM_NAMES,
        ],
        default="all",
    )

    produce_parser.add_argument(
        "--limit-per-stream",
        type=int,
        default=100,
        help=("Maximum events from each selected table. Use 0 for all rows."),
    )

    produce_parser.add_argument(
        "--include-invalid-demo",
        action="store_true",
        help=("Publish one malformed message to exercise dead-letter handling."),
    )

    consume_parser = subparsers.add_parser(
        "consume",
        help=("Consume, validate and persist Kafka events."),
    )

    consume_parser.add_argument(
        "--max-messages",
        type=int,
        default=0,
        help=("Stop after this many messages. Use 0 to rely on idle polls."),
    )

    consume_parser.add_argument(
        "--max-idle-polls",
        type=int,
        default=None,
    )

    consume_parser.add_argument(
        "--group-id",
        default=None,
        help=("Optional consumer-group override for repeatable demonstrations."),
    )

    return parser


def _selected_streams(
    stream: str,
) -> tuple[str, ...]:
    """Resolve the CLI stream selection."""

    if stream == "all":
        return STREAM_NAMES

    return (stream,)


def _records_for_streams(
    config: Any,
    streams: tuple[str, ...],
    limit: int | None,
) -> Iterator[Any]:
    """Chain all selected topic-event iterators."""

    iterators = [
        iter_stream_events(
            config,
            stream_name,
            limit,
        )
        for stream_name in streams
    ]

    return chain.from_iterable(iterators)


def main(
    argv: Sequence[str] | None = None,
) -> int:
    """Run one Stage 4 subcommand."""

    settings = get_settings()

    configure_logging(settings.log_level)

    args = build_parser().parse_args(argv)

    config = load_streaming_config(args.config)

    if args.command == "topics":
        statuses = ensure_topics(config)

        print(
            json.dumps(
                build_admin_summary(
                    config,
                    statuses,
                ),
                indent=2,
                sort_keys=True,
            )
        )

        return 0

    if args.command == "produce":
        streams = _selected_streams(args.stream)

        limit = None if args.limit_per_stream == 0 else args.limit_per_stream

        publisher = KafkaEventPublisher(config)

        summary = publisher.publish(
            _records_for_streams(
                config,
                streams,
                limit,
            )
        )

        if args.include_invalid_demo:
            publisher.publish_raw(
                config.kafka.topics.website,
                key=b"invalid-demo",
                value=(b'{"event_type":"wrong.contract","payload":{}}'),
            )

            summary["invalid_demo_messages"] = 1

        else:
            summary["invalid_demo_messages"] = 0

        print(
            json.dumps(
                summary,
                indent=2,
                sort_keys=True,
            )
        )

        return 0

    if args.command == "consume":
        service = KafkaStreamConsumer(
            config,
            group_id=args.group_id,
        )

        summary = service.run(
            max_messages=(args.max_messages),
            max_idle_polls=(args.max_idle_polls),
        )

        print(
            json.dumps(
                summary,
                indent=2,
                sort_keys=True,
            )
        )

        return 0

    LOGGER.error(
        "Unsupported Stage 4 command: %s",
        args.command,
    )

    return 2
