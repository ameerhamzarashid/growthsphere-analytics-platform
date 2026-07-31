"""Append-only local JSONL sink for validated streaming events."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from growthsphere.streaming.models import EventEnvelope


class JsonlEventSink:
    """Persist events in partitioned append-only JSONL files."""

    def __init__(
        self,
        output_root: Path,
        run_id: str | None = None,
    ) -> None:
        """Initialise one consumer-run output directory."""

        self.output_root = output_root

        self.run_id = run_id or uuid4().hex

        self.ingestion_date = datetime.now(UTC).date().isoformat()

    @staticmethod
    def _safe_topic(
        topic: str,
    ) -> str:
        """Convert a Kafka topic into a safe directory name."""

        return topic.replace(
            ".",
            "_",
        ).replace(
            "-",
            "_",
        )

    def write(
        self,
        *,
        topic: str,
        partition: int,
        offset: int,
        kafka_timestamp_ms: int | None,
        event: EventEnvelope,
    ) -> Path:
        """Append one validated event and its Kafka metadata."""

        destination = (
            self.output_root
            / self._safe_topic(topic)
            / (f"ingestion_date={self.ingestion_date}")
            / f"run_id={self.run_id}"
            / "events.jsonl"
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        payload: dict[str, Any] = {
            "consumed_at_utc": (datetime.now(UTC).isoformat()),
            "kafka": {
                "topic": topic,
                "partition": partition,
                "offset": offset,
                "timestamp_ms": (kafka_timestamp_ms),
            },
            "event": event.model_dump(mode="json"),
        }

        with destination.open(
            "a",
            encoding="utf-8",
            newline="\n",
        ) as file_handle:
            file_handle.write(
                json.dumps(
                    payload,
                    sort_keys=True,
                )
            )

            file_handle.write("\n")

        return destination
