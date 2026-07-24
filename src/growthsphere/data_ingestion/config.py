"""Configuration models for GrowthSphere batch ingestion."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator

SUPPORTED_TABLES = (
    "customers",
    "products",
    "campaigns",
    "orders",
    "order_items",
    "payments",
    "returns",
    "website_sessions",
    "digital_events",
    "subscriptions",
    "support_cases",
    "loyalty_activities",
)


class SourceConfig(BaseModel):
    """Source-file discovery settings."""

    root: Path = Path("data/synthetic")
    format: Literal["csv", "parquet"] = "parquet"
    tables: list[str] = Field(default_factory=lambda: list(SUPPORTED_TABLES))

    @field_validator("tables")
    @classmethod
    def validate_tables(cls, tables: list[str]) -> list[str]:
        """Require unique, supported table names."""

        if not tables:
            raise ValueError("At least one source table must be configured.")

        duplicates = sorted({table for table in tables if tables.count(table) > 1})

        if duplicates:
            raise ValueError(f"Duplicate source tables are not allowed: {duplicates}")

        unsupported = sorted(set(tables).difference(SUPPORTED_TABLES))

        if unsupported:
            raise ValueError(f"Unsupported source tables: {unsupported}")

        return tables


class LandingConfig(BaseModel):
    """Raw landing-zone settings."""

    root: Path = Path("data/raw/batch")
    manifest_directory: str = "_manifests"


class ArchiveConfig(BaseModel):
    """Optional source archive settings."""

    enabled: bool = False
    root: Path = Path("data/interim/archive")


class AuditConfig(BaseModel):
    """DuckDB ingestion-audit settings."""

    database_path: Path = Path("data/interim/ingestion_audit.duckdb")

    table_name: str = "ingestion_audit"
    skip_previously_successful: bool = True

    @field_validator("table_name")
    @classmethod
    def validate_table_name(
        cls,
        table_name: str,
    ) -> str:
        """Allow a safe unquoted DuckDB identifier only."""

        is_safe = table_name.replace("_", "").isalnum() and not table_name[0].isdigit()

        if not is_safe:
            raise ValueError("audit.table_name must be a safe SQL identifier.")

        return table_name


class ExecutionConfig(BaseModel):
    """Runtime behaviour for a batch-ingestion run."""

    fail_fast: bool = False


class BatchIngestionConfig(BaseModel):
    """Validated configuration for Stage 3 batch ingestion."""

    source: SourceConfig = Field(default_factory=SourceConfig)

    landing: LandingConfig = Field(default_factory=LandingConfig)

    archive: ArchiveConfig = Field(default_factory=ArchiveConfig)

    audit: AuditConfig = Field(default_factory=AuditConfig)

    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)


def load_ingestion_config(
    path: Path,
) -> BatchIngestionConfig:
    """Load and validate a YAML ingestion configuration file."""

    if not path.exists():
        raise FileNotFoundError(f"Ingestion configuration not found: {path}")

    with path.open(
        "r",
        encoding="utf-8",
    ) as file_handle:
        raw_config = yaml.safe_load(file_handle) or {}

    return BatchIngestionConfig.model_validate(raw_config)
