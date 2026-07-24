"""Domain models for batch-ingestion results."""

from dataclasses import asdict, dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any


class IngestionStatus(StrEnum):
    """Supported ingestion outcomes."""

    SUCCEEDED = "succeeded"
    SKIPPED_DUPLICATE = "skipped_duplicate"
    FAILED = "failed"


@dataclass(slots=True)
class IngestionResult:
    """One auditable source-file ingestion result."""

    ingestion_id: str
    run_id: str
    table_name: str
    source_path: Path
    source_format: str
    source_size_bytes: int
    source_modified_at_utc: datetime | None
    checksum_sha256: str
    schema_fingerprint: str
    row_count: int
    landing_path: Path | None
    status: IngestionStatus
    started_at_utc: datetime
    completed_at_utc: datetime
    error_message: str | None = None

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """Return a JSON-safe representation of the result."""

        payload = asdict(self)

        payload["source_path"] = self.source_path.as_posix()

        payload["landing_path"] = (
            self.landing_path.as_posix() if self.landing_path is not None else None
        )

        payload["status"] = self.status.value

        payload["source_modified_at_utc"] = (
            self.source_modified_at_utc.isoformat()
            if self.source_modified_at_utc is not None
            else None
        )

        payload["started_at_utc"] = self.started_at_utc.isoformat()

        payload["completed_at_utc"] = self.completed_at_utc.isoformat()

        return payload
