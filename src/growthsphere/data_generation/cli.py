"""Command-line interface for GrowthSphere synthetic-data generation."""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path

from growthsphere.data_generation.config import load_generation_config
from growthsphere.data_generation.generator import SyntheticDataGenerator
from growthsphere.data_generation.quality import assert_valid_bundle
from growthsphere.data_generation.writer import write_tables
from growthsphere.logging_config import configure_logging
from growthsphere.settings import get_settings

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the Stage 2 command-line argument parser."""

    parser = argparse.ArgumentParser(
        description=("Generate the GrowthSphere Stage 2 synthetic datasets.")
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/data_generation.yaml"),
        help=("Path to the YAML generation configuration."),
    )

    parser.add_argument(
        "--validate-only",
        action="store_true",
        help=("Generate and validate in memory without writing files."),
    )

    return parser


def main(
    argv: Sequence[str] | None = None,
) -> int:
    """Run a deterministic generation and validation workflow."""

    settings = get_settings()

    configure_logging(settings.log_level)

    args = build_parser().parse_args(argv)

    LOGGER.info(
        "Loading generation configuration from %s",
        args.config,
    )

    config = load_generation_config(args.config)

    LOGGER.info(
        "Generating synthetic business datasets with seed %s",
        config.seed,
    )

    tables = SyntheticDataGenerator(config).generate_all()

    LOGGER.info("Running relational and financial quality checks")

    quality_report = assert_valid_bundle(tables)

    if args.validate_only:
        print(
            json.dumps(
                quality_report,
                indent=2,
                sort_keys=True,
            )
        )

        LOGGER.info("Validation-only run completed successfully")

        return 0

    manifest = write_tables(
        tables,
        config,
        quality_report,
    )

    row_counts = {
        table_name: (table_metadata["rows"])
        for (
            table_name,
            table_metadata,
        ) in manifest["tables"].items()
    }

    print(
        json.dumps(
            {
                "status": "success",
                "row_counts": (row_counts),
            },
            indent=2,
        )
    )

    LOGGER.info(
        "Synthetic datasets written to %s",
        config.output.root,
    )

    return 0
