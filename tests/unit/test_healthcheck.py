"""Tests for the GrowthSphere foundation health check."""

from growthsphere.healthcheck import build_project_status


def test_build_project_status_returns_healthy_status() -> None:
    """The project foundation should report a healthy status."""

    status = build_project_status()

    assert status["project"] == "GrowthSphere"
    assert status["version"] == "0.4.0"
    assert status["environment"] == "development"
    assert status["status"] == "healthy"
    assert status["python_package"] == "growthsphere"
    assert status["data_root_exists"] is True
    assert status["random_seed"] == 42
