"""Application configuration for GrowthSphere."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated GrowthSphere application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="GROWTHSPHERE_",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "GrowthSphere"

    environment: Literal[
        "development",
        "testing",
        "staging",
        "production",
    ] = "development"

    data_root: Path = Path("data")
    random_seed: int = 42
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return a cached GrowthSphere settings object."""

    return Settings()
