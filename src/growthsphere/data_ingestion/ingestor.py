"""Idempotent batch-ingestion orchestration for Stage 3."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Self
from uuid import uuid4

from growthsphere.data_ingestion.audit import (
    IngestionAuditRepository,
)
from growthsphere.data_ingestion.config import (
    BatchIngestionConfig,
)
from growthsphere.data_ingestion.models import (
    IngestionResult,
    IngestionStatus,
)
from growthsphere.data_ingestion.reader import (
    calculate_sha256,
    inspect_source,
)


class BatchIngestor:
    """Ingest Stage 2 files into a traceable raw landing zone."""

    def __init__(
        self,
        config: BatchIngestionConfig,
    ) -> None:
        """Initialise paths and the persistent audit repository."""

        self.config = config

        self.audit = IngestionAuditRepository(
            config.audit.database_path,
            config.audit.table_name,
        )

    def __enter__(
        self,
    ) -> Self:
        """Return this open batch ingestor."""

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the audit repository at context exit."""

        self.close()

    def close(
        self,
    ) -> None:
        """Close the persistent audit connection."""

        self.audit.close()

    def run(
        self,
        force: bool = False,
    ) -> dict[str, Any]:
        """Process every configured table and write a run manifest."""

        run_id = uuid4().hex

        results: list[IngestionResult] = []

        for table_name in self.config.source.tables:
            result = self._ingest_table(
                table_name=table_name,
                run_id=run_id,
                force=force,
            )

            results.append(result)

            if result.status is IngestionStatus.FAILED and self.config.execution.fail_fast:
                break

        summary = self._build_summary(
            run_id,
            results,
        )

        manifest_path = self._write_run_manifest(
            run_id,
            summary,
        )

        summary["manifest_path"] = manifest_path.as_posix()

        return summary

    def _source_path(
        self,
        table_name: str,
    ) -> Path:
        """Resolve one configured Stage 2 source path."""

        extension = "parquet" if self.config.source.format == "parquet" else "csv"

        return self.config.source.root / self.config.source.format / f"{table_name}.{extension}"

    def _ingest_table(
        self,
        table_name: str,
        run_id: str,
        force: bool,
    ) -> IngestionResult:
        """Validate, de-duplicate and land one source file."""

        ingestion_id = uuid4().hex
        started_at = datetime.now(UTC)

        source_path = self._source_path(table_name)

        source_format = self.config.source.format

        checksum = ""
        source_size = 0

        source_modified_at: datetime | None = None

        schema_fingerprint = ""
        row_count = 0

        landing_path: Path | None = None

        try:
            if not source_path.exists():
                raise FileNotFoundError(f"Source file not found: {source_path}")

            source_stat = source_path.stat()

            source_size = int(source_stat.st_size)

            source_modified_at = datetime.fromtimestamp(
                source_stat.st_mtime,
                tz=UTC,
            )

            checksum = calculate_sha256(source_path)

            should_skip = (
                self.config.audit.skip_previously_successful
                and not force
                and self.audit.has_successful_checksum(
                    table_name,
                    checksum,
                )
            )

            if should_skip:
                result = IngestionResult(
                    ingestion_id=(ingestion_id),
                    run_id=run_id,
                    table_name=table_name,
                    source_path=source_path,
                    source_format=(source_format),
                    source_size_bytes=(source_size),
                    source_modified_at_utc=(source_modified_at),
                    checksum_sha256=(checksum),
                    schema_fingerprint="",
                    row_count=0,
                    landing_path=None,
                    status=(IngestionStatus.SKIPPED_DUPLICATE),
                    started_at_utc=(started_at),
                    completed_at_utc=(datetime.now(UTC)),
                )

                self.audit.record(result)

                return result

            inspection = inspect_source(
                table_name,
                source_path,
                source_format,
            )

            schema_fingerprint = inspection.schema_fingerprint

            row_count = inspection.row_count

            landing_path = self._landing_path(
                table_name=table_name,
                run_id=run_id,
                source_name=(source_path.name),
                ingestion_date=(started_at.date().isoformat()),
            )

            self._atomic_copy(
                source_path,
                landing_path,
            )

            if self.config.archive.enabled:
                archive_path = self.config.archive.root / table_name / run_id / source_path.name

                self._atomic_copy(
                    source_path,
                    archive_path,
                )

            result = IngestionResult(
                ingestion_id=(ingestion_id),
                run_id=run_id,
                table_name=table_name,
                source_path=source_path,
                source_format=(source_format),
                source_size_bytes=(source_size),
                source_modified_at_utc=(source_modified_at),
                checksum_sha256=(checksum),
                schema_fingerprint=(schema_fingerprint),
                row_count=row_count,
                landing_path=(landing_path),
                status=(IngestionStatus.SUCCEEDED),
                started_at_utc=(started_at),
                completed_at_utc=(datetime.now(UTC)),
            )

        except Exception as error:
            result = IngestionResult(
                ingestion_id=(ingestion_id),
                run_id=run_id,
                table_name=table_name,
                source_path=source_path,
                source_format=(source_format),
                source_size_bytes=(source_size),
                source_modified_at_utc=(source_modified_at),
                checksum_sha256=(checksum),
                schema_fingerprint=(schema_fingerprint),
                row_count=row_count,
                landing_path=(
                    landing_path if (landing_path is not None and landing_path.exists()) else None
                ),
                status=(IngestionStatus.FAILED),
                started_at_utc=(started_at),
                completed_at_utc=(datetime.now(UTC)),
                error_message=str(error),
            )

        self.audit.record(result)

        return result

    def _landing_path(
        self,
        table_name: str,
        run_id: str,
        source_name: str,
        ingestion_date: str,
    ) -> Path:
        """Build a partitioned raw landing path."""

        return (
            self.config.landing.root
            / table_name
            / (f"ingestion_date={ingestion_date}")
            / f"run_id={run_id}"
            / source_name
        )

    @staticmethod
    def _atomic_copy(
        source_path: Path,
        destination_path: Path,
    ) -> None:
        """Copy through a temporary path before an atomic rename."""

        destination_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temporary_path = destination_path.with_name(f".{destination_path.name}.{uuid4().hex}.tmp")

        try:
            shutil.copy2(
                source_path,
                temporary_path,
            )

            temporary_path.replace(destination_path)

        finally:
            if temporary_path.exists():
                temporary_path.unlink()

    def _write_run_manifest(
        self,
        run_id: str,
        summary: dict[str, Any],
    ) -> Path:
        """Persist one JSON manifest for the complete ingestion run."""

        manifest_root = self.config.landing.root / self.config.landing.manifest_directory

        manifest_root.mkdir(
            parents=True,
            exist_ok=True,
        )

        manifest_path = manifest_root / f"{run_id}.json"

        manifest_path.write_text(
            json.dumps(
                summary,
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )

        return manifest_path

    @staticmethod
    def _build_summary(
        run_id: str,
        results: list[IngestionResult],
    ) -> dict[str, Any]:
        """Build a JSON-safe run summary."""

        status_counts = {
            status.value: sum(result.status is status for result in results)
            for status in IngestionStatus
        }

        return {
            "project": "GrowthSphere",
            "stage": 3,
            "run_id": run_id,
            "completed_at_utc": (datetime.now(UTC).isoformat()),
            "status": ("failed" if status_counts["failed"] else "success"),
            "status_counts": (status_counts),
            "results": [result.to_dict() for result in results],
        }
