"""Foundation health check for GrowthSphere."""

import json
import logging
import platform
import sys
from pathlib import Path
from typing import Any

from growthsphere import __version__
from growthsphere.logging_config import configure_logging
from growthsphere.settings import get_settings

LOGGER = logging.getLogger(__name__)


def build_project_status() -> dict[str, Any]:
    """Build the current GrowthSphere foundation status."""

    settings = get_settings()
    data_root = Path(settings.data_root)

    return {
        "project": settings.app_name,
        "version": __version__,
        "environment": settings.environment,
        "status": "healthy",
        "python_package": "growthsphere",
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "data_root": str(data_root.resolve()),
        "data_root_exists": data_root.exists(),
        "random_seed": settings.random_seed,
    }


def main() -> None:
    """Run the GrowthSphere command-line health check."""

    settings = get_settings()
    configure_logging(settings.log_level)

    status = build_project_status()

    LOGGER.info("GrowthSphere foundation health check completed.")
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()
