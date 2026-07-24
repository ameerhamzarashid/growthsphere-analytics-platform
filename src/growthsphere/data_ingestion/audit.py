"""DuckDB-backed audit repository for batch ingestion."""

from pathlib import Path
from types import TracebackType
from typing import Any, Self

import duckdb

from growthsphere.data_ingestion.models import (
    IngestionResult,
)


class IngestionAuditRepository:
    """Persist and query audit records through one DuckDB connection."""

    def __init__(
        self,
        database_path: Path,
        table_name: str,
    ) -> None:
        """Create the database folder and initialise the audit table."""

        self.database_path = database_path
        self.table_name = table_name

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.connection = duckdb.connect(str(self.database_path))

        self._initialise()

    def __enter__(
        self,
    ) -> Self:
        """Return this open audit repository."""

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the DuckDB connection at context exit."""

        self.close()

    def close(
        self,
    ) -> None:
        """Close the persistent DuckDB connection."""

        self.connection.close()

    def _initialise(
        self,
    ) -> None:
        """Create the audit table and checksum lookup index."""

        self.connection.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                ingestion_id VARCHAR PRIMARY KEY,
                run_id VARCHAR NOT NULL,
                table_name VARCHAR NOT NULL,
                source_path VARCHAR NOT NULL,
                source_format VARCHAR NOT NULL,
                source_size_bytes BIGINT NOT NULL,
                source_modified_at_utc TIMESTAMP,
                checksum_sha256 VARCHAR NOT NULL,
                schema_fingerprint VARCHAR NOT NULL,
                row_count BIGINT NOT NULL,
                landing_path VARCHAR,
                status VARCHAR NOT NULL,
                started_at_utc TIMESTAMP NOT NULL,
                completed_at_utc TIMESTAMP NOT NULL,
                error_message VARCHAR
            )
            """
        )

        self.connection.execute(
            f"""
            CREATE INDEX IF NOT EXISTS
                idx_{self.table_name}_checksum
            ON {self.table_name} (
                table_name,
                checksum_sha256,
                status
            )
            """
        )

    def has_successful_checksum(
        self,
        table_name: str,
        checksum_sha256: str,
    ) -> bool:
        """Return whether the exact table file was already successful."""

        row = self.connection.execute(
            f"""
            SELECT COUNT(*)
            FROM {self.table_name}
            WHERE table_name = ?
              AND checksum_sha256 = ?
              AND status = 'succeeded'
            """,
            [
                table_name,
                checksum_sha256,
            ],
        ).fetchone()

        return bool(row and int(row[0]) > 0)

    def record(
        self,
        result: IngestionResult,
    ) -> None:
        """Insert one completed ingestion result."""

        self.connection.execute(
            f"""
            INSERT INTO {self.table_name} (
                ingestion_id,
                run_id,
                table_name,
                source_path,
                source_format,
                source_size_bytes,
                source_modified_at_utc,
                checksum_sha256,
                schema_fingerprint,
                row_count,
                landing_path,
                status,
                started_at_utc,
                completed_at_utc,
                error_message
            )
            VALUES (
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?
            )
            """,
            [
                result.ingestion_id,
                result.run_id,
                result.table_name,
                result.source_path.as_posix(),
                result.source_format,
                result.source_size_bytes,
                result.source_modified_at_utc,
                result.checksum_sha256,
                result.schema_fingerprint,
                result.row_count,
                (result.landing_path.as_posix() if result.landing_path else None),
                result.status.value,
                result.started_at_utc,
                result.completed_at_utc,
                result.error_message,
            ],
        )

    def status_counts(
        self,
    ) -> dict[str, int]:
        """Return counts of all audit records by status."""

        rows = self.connection.execute(
            f"""
            SELECT
                status,
                COUNT(*) AS record_count
            FROM {self.table_name}
            GROUP BY status
            ORDER BY status
            """
        ).fetchall()

        return {str(status): int(count) for status, count in rows}

    def fetch_records(
        self,
    ) -> list[dict[str, Any]]:
        """Return all audit records for diagnostics and tests."""

        cursor = self.connection.execute(
            f"""
            SELECT *
            FROM {self.table_name}
            ORDER BY
                started_at_utc,
                table_name
            """
        )

        columns = [description[0] for description in cursor.description]

        rows = cursor.fetchall()

        return [
            dict(
                zip(
                    columns,
                    row,
                    strict=True,
                )
            )
            for row in rows
        ]
