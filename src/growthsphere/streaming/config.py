"""Configuration models for GrowthSphere Kafka streaming."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator


class TopicConfig(BaseModel):
    """Kafka topic names and local development topology."""

    customers: str = "growthsphere.customer-events.v1"
    orders: str = "growthsphere.order-events.v1"
    website: str = "growthsphere.website-events.v1"
    dead_letter: str = "growthsphere.dead-letter.v1"
    partitions: int = Field(default=3, ge=1)
    replication_factor: int = Field(default=1, ge=1)

    def business_topics(self) -> tuple[str, str, str]:
        """Return the three validated business-event topics."""

        return (
            self.customers,
            self.orders,
            self.website,
        )

    def all_topics(self) -> tuple[str, str, str, str]:
        """Return business topics plus the dead-letter topic."""

        return (*self.business_topics(), self.dead_letter)


class KafkaConnectionConfig(BaseModel):
    """Kafka broker and topic settings."""

    bootstrap_servers: list[str] = Field(default_factory=lambda: ["localhost:9092"])
    client_id: str = "growthsphere-stage4"
    request_timeout_seconds: int = Field(default=15, ge=1)
    topics: TopicConfig = Field(default_factory=TopicConfig)

    @field_validator("bootstrap_servers")
    @classmethod
    def validate_bootstrap_servers(
        cls,
        servers: list[str],
    ) -> list[str]:
        """Require at least one non-empty Kafka bootstrap address."""

        cleaned = [server.strip() for server in servers if server.strip()]

        if not cleaned:
            raise ValueError("At least one Kafka bootstrap server is required.")

        return cleaned

    @property
    def bootstrap_server_string(self) -> str:
        """Return the comma-separated format required by the Kafka client."""

        return ",".join(self.bootstrap_servers)


class StreamingSourceConfig(BaseModel):
    """Stage 2 source location for event replay."""

    root: Path = Path("data/synthetic/parquet")


class ProducerConfig(BaseModel):
    """Reliable Kafka producer settings."""

    acks: Literal["all", "1", "0"] = "all"
    compression_type: Literal[
        "none",
        "gzip",
        "snappy",
        "lz4",
        "zstd",
    ] = "snappy"
    enable_idempotence: bool = True
    linger_ms: int = Field(default=10, ge=0)
    batch_num_messages: int = Field(default=10_000, ge=1)


class ConsumerConfig(BaseModel):
    """Kafka consumer and local streaming-sink settings."""

    group_id: str = "growthsphere-stage4-consumer"
    auto_offset_reset: Literal[
        "earliest",
        "latest",
    ] = "earliest"
    poll_timeout_seconds: float = Field(default=1.0, gt=0)
    max_idle_polls: int = Field(default=10, ge=1)
    output_root: Path = Path("data/streaming/consumed")
    checkpoint_path: Path = Path("data/interim/streaming_checkpoint.json")


class StreamingConfig(BaseModel):
    """Validated Stage 4 streaming configuration."""

    kafka: KafkaConnectionConfig = Field(default_factory=KafkaConnectionConfig)
    source: StreamingSourceConfig = Field(default_factory=StreamingSourceConfig)
    producer: ProducerConfig = Field(default_factory=ProducerConfig)
    consumer: ConsumerConfig = Field(default_factory=ConsumerConfig)


def load_streaming_config(
    path: Path,
) -> StreamingConfig:
    """Load and validate the Stage 4 YAML configuration."""

    if not path.exists():
        raise FileNotFoundError(f"Streaming configuration not found: {path}")

    with path.open(
        "r",
        encoding="utf-8",
    ) as file_handle:
        raw_config = yaml.safe_load(file_handle) or {}

    return StreamingConfig.model_validate(raw_config)
