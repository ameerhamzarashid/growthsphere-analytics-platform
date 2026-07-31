"""Operational offset snapshots for the Stage 4 consumer."""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4


class CheckpointStore:
    """Persist the latest committed next offset for each topic partition."""

    def __init__(
        self,
        path: Path,
    ) -> None:
        """Load an existing checkpoint file when present."""

        self.path = path

        self.offsets: dict[
            str,
            dict[str, int],
        ] = {}

        if self.path.exists():
            raw = json.loads(self.path.read_text(encoding="utf-8"))

            stored_offsets = raw.get(
                "offsets",
                {},
            )

            self.offsets = {
                str(topic): {
                    str(partition): int(offset)
                    for (
                        partition,
                        offset,
                    ) in partitions.items()
                }
                for (
                    topic,
                    partitions,
                ) in stored_offsets.items()
            }

    def update(
        self,
        topic: str,
        partition: int,
        next_offset: int,
    ) -> None:
        """Record the next offset after a committed message."""

        topic_offsets = self.offsets.setdefault(
            topic,
            {},
        )

        topic_offsets[str(partition)] = next_offset

    def save(
        self,
    ) -> None:
        """Persist the checkpoint with a Windows-safe fallback."""

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        payload: dict[str, Any] = {
            "updated_at_utc": (datetime.now(UTC).isoformat()),
            "offsets": self.offsets,
        }

        serialised = json.dumps(
            payload,
            indent=2,
            sort_keys=True,
        )

        temporary_path = self.path.with_name(f".{self.path.name}.{uuid4().hex}.tmp")

        temporary_path.write_text(
            serialised,
            encoding="utf-8",
        )

        try:
            for attempt in range(5):
                try:
                    os.replace(
                        temporary_path,
                        self.path,
                    )

                    return

                except PermissionError:
                    if attempt == 4:
                        break

                    time.sleep(0.05 * (attempt + 1))

            self.path.write_text(
                serialised,
                encoding="utf-8",
            )

        finally:
            temporary_path.unlink(missing_ok=True)
