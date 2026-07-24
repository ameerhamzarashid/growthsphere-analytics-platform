"""Command-line interface for GrowthSphere Stage 3 batch ingestion."""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path

from growthsphere.data_ingestion.config import (
    load_ingestion_config,
)
from growthsphere.data_ingestion.ingestor import (
    BatchIngestor,
)
from growthsphere.logging_config import (
    configure_logging,
)
from growthsphere.settings import (
    get_settings,
)

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the Stage 3 command-line argument parser."""

    parser = argparse.ArgumentParser(
        description=("Ingest Stage 2 files into the GrowthSphere raw landing zone.")
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/ingestion.yaml"),
        help=("Path to the YAML ingestion configuration."),
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help=("Ingest files even when their checksum was already successful."),
    )

    return parser


def main(
    argv: Sequence[str] | None = None,
) -> int:
    """Run a complete Stage 3 batch-ingestion workflow."""

    settings = get_settings()

    configure_logging(settings.log_level)

    args = build_parser().parse_args(argv)

    LOGGER.info(
        "Loading batch-ingestion configuration from %s",
        args.config,
    )

    config = load_ingestion_config(args.config)

    LOGGER.info(
        "Starting %s ingestion for %s configured tables",
        config.source.format,
        len(config.source.tables),
    )

    with BatchIngestor(config) as ingestor:
        summary = ingestor.run(force=args.force)

    print(
        json.dumps(
            summary,
            indent=2,
            sort_keys=True,
        )
    )

    if summary["status"] == "failed":
        LOGGER.error("Batch ingestion completed with failures")

        return 1

    LOGGER.info("Batch ingestion completed successfully")

    return 0
