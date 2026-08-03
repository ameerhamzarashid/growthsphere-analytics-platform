"""Configuration models for GrowthSphere data-quality validation."""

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


class QualitySourceConfig(BaseModel):
    """Location and format of the latest raw batch files."""

    root: Path = Path("data/raw/batch")
    format: Literal["csv", "parquet"] = "parquet"
    tables: list[str] = Field(default_factory=lambda: list(SUPPORTED_TABLES))

    @field_validator("tables")
    @classmethod
    def validate_tables(
        cls,
        tables: list[str],
    ) -> list[str]:
        """Require unique, supported table names."""

        if not tables:
            raise ValueError("At least one table must be configured.")

        if len(tables) != len(set(tables)):
            raise ValueError("Configured table names must be unique.")

        unsupported = sorted(set(tables).difference(SUPPORTED_TABLES))

        if unsupported:
            raise ValueError(f"Unsupported tables: {unsupported}")

        return tables


class QualityReportConfig(BaseModel):
    """Output settings for machine-readable quality reports."""

    root: Path = Path("data/interim/data_quality_reports")

    fail_on_warning: bool = False


class QualityRuleConfig(BaseModel):
    """Thresholds for cross-table and financial validation."""

    financial_tolerance: float = Field(
        default=0.01,
        ge=0,
    )


class DataQualityConfig(BaseModel):
    """Validated Stage 5 data-quality configuration."""

    source: QualitySourceConfig = Field(default_factory=QualitySourceConfig)

    report: QualityReportConfig = Field(default_factory=QualityReportConfig)

    rules: QualityRuleConfig = Field(default_factory=QualityRuleConfig)


def load_data_quality_config(
    path: Path,
) -> DataQualityConfig:
    """Load and validate a YAML data-quality configuration file."""

    if not path.exists():
        raise FileNotFoundError(f"Data-quality configuration not found: {path}")

    with path.open(
        "r",
        encoding="utf-8",
    ) as file_handle:
        raw_config = yaml.safe_load(file_handle) or {}

    return DataQualityConfig.model_validate(raw_config)
