"""Regression tests for Windows-safe streaming checkpoints."""

import json
from pathlib import Path

import pytest

from growthsphere.streaming import checkpoint
from growthsphere.streaming.checkpoint import CheckpointStore


def test_checkpoint_can_be_saved_repeatedly(
    tmp_path: Path,
) -> None:
    """A checkpoint file should be safely overwritten many times."""

    path = tmp_path / "streaming_checkpoint.json"

    store = CheckpointStore(path)

    store.update(
        "growthsphere.customer-events.v1",
        0,
        1,
    )

    store.save()

    store.update(
        "growthsphere.customer-events.v1",
        0,
        2,
    )

    store.save()

    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["offsets"]["growthsphere.customer-events.v1"]["0"] == 2


def test_checkpoint_uses_direct_write_when_replace_is_blocked(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A Windows sharing violation should use the fallback."""

    path = tmp_path / "streaming_checkpoint.json"

    store = CheckpointStore(path)

    store.update(
        "growthsphere.order-events.v1",
        2,
        15,
    )

    def blocked_replace(
        source: object,
        destination: object,
    ) -> None:
        del source, destination

        raise PermissionError("Simulated Windows file-sharing violation")

    monkeypatch.setattr(
        checkpoint.os,
        "replace",
        blocked_replace,
    )

    store.save()

    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["offsets"]["growthsphere.order-events.v1"]["2"] == 15
