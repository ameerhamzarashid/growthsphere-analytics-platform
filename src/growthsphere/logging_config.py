"""Shared logging configuration for GrowthSphere."""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """Configure consistent console logging for the application."""

    resolved_level = getattr(logging, level.upper(), logging.INFO)

    logging.basicConfig(
        level=resolved_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )
