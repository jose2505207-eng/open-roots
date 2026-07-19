import time

from openroots_worker.main import heartbeat_payload


def test_heartbeat_payload_shape() -> None:
    payload = heartbeat_payload(started_at=time.monotonic() - 5)
    assert payload["service"] == "openroots-worker"
    assert isinstance(payload["uptime_seconds"], float)
    assert payload["uptime_seconds"] >= 5
