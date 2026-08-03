"""Command-line interface for GrowthSphere Stage 5 data quality."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from growthsphere.data_quality.config import (
    load_data_quality_config,
)
from growthsphere.data_quality.validator import (
    DataQualityValidator,
)


def build_parser() -> argparse.ArgumentParser:
    """Build the Stage 5 command-line parser."""

    parser = argparse.ArgumentParser(
        description=("Validate latest GrowthSphere raw data against contracts.")
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/data_quality.yaml"),
    )

    return parser


def main(
    argv: Sequence[str] | None = None,
) -> int:
    """Run validation and return a process-friendly exit code."""

    args = build_parser().parse_args(argv)

    config = load_data_quality_config(args.config)

    report = DataQualityValidator(config).run()

    print(
        json.dumps(
            report,
            indent=2,
            sort_keys=True,
        )
    )

    return 0 if report["status"] == "passed" else 1
