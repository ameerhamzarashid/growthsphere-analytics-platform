"""Configuration models for synthetic business-data generation."""

from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator


class DatasetCounts(BaseModel):
    """Requested sizes for the generated business datasets."""

    customers: int = Field(default=3_000, ge=100)
    products: int = Field(default=200, ge=20)
    campaigns: int = Field(default=24, ge=4)
    orders: int = Field(default=12_000, ge=100)
    website_sessions: int = Field(default=18_000, ge=100)
    subscriptions: int = Field(default=700, ge=0)
    support_cases: int = Field(default=1_500, ge=0)
    loyalty_activities: int = Field(default=5_000, ge=0)


class OutputConfig(BaseModel):
    """Output settings for generated files."""

    root: Path = Path("data/synthetic")
    write_csv: bool = True
    write_parquet: bool = True
    parquet_compression: Literal[
        "snappy",
        "gzip",
        "brotli",
        "lz4",
        "zstd",
    ] = "snappy"
    clean_existing: bool = True

    @model_validator(mode="after")
    def require_output_format(self) -> "OutputConfig":
        """Require at least one persisted output format."""

        if not self.write_csv and not self.write_parquet:
            raise ValueError("At least one output format must be enabled.")

        return self


class DataGenerationConfig(BaseModel):
    """Validated configuration for a complete generation run."""

    seed: int = Field(default=42, ge=0)
    locale: str = "en_GB"
    country_code: str = "GB"
    currency: str = "GBP"
    start_date: date = date(2024, 1, 1)
    end_date: date = date(2026, 6, 30)
    counts: DatasetCounts = Field(default_factory=DatasetCounts)
    output: OutputConfig = Field(default_factory=OutputConfig)

    @model_validator(mode="after")
    def validate_date_range(self) -> "DataGenerationConfig":
        """Ensure the generation window is valid."""

        if self.end_date <= self.start_date:
            raise ValueError("end_date must be later than start_date.")

        return self


def load_generation_config(path: Path) -> DataGenerationConfig:
    """Load and validate a YAML generation configuration file."""

    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as file_handle:
        raw_config = yaml.safe_load(file_handle) or {}

    return DataGenerationConfig.model_validate(raw_config)
