from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _read_json(url: str, timeout: float = 20) -> dict:
    deadline = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=2) as response:  # noqa: S310 - localhost integration test
                return json.loads(response.read())
        except Exception as exc:  # pragma: no cover - startup diagnostic loop
            last_error = exc
        time.sleep(0.1)
    raise RuntimeError(f"server did not become ready: {last_error}")


@pytest.mark.integration
def test_uvicorn_factory_serves_real_http_socket(tmp_path: Path):
    port = _free_port()
    data_dir = tmp_path / "server"
    data_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": str(ROOT / "src"),
            "ATL_ENVIRONMENT": "socket-test",
            "ATL_DATABASE_URL": f"sqlite:///{data_dir / 'lab.db'}",
            "ATL_DATA_DIR": str(data_dir),
            "ATL_EVIDENCE_DIR": str(data_dir / "evidence"),
            "ATL_SCENARIO_DIR": str(ROOT / "scenarios"),
            "ATL_AUTO_SEED": "true",
        }
    )
    migration = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert migration.returncode == 0, migration.stdout + migration.stderr
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "nexus_admin_twin_lab.app:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        health = _read_json(f"http://127.0.0.1:{port}/healthz")
        ready = _read_json(f"http://127.0.0.1:{port}/readyz")
        state = _read_json(f"http://127.0.0.1:{port}/lab/state")
        assert health["status"] == "ok"
        assert ready["status"] == "ready"
        assert state["scenario"]["name"] == "license-normal"
        with urlopen(f"http://127.0.0.1:{port}/ui", timeout=2) as response:  # noqa: S310
            html = response.read().decode("utf-8")
        assert "License Capacity Sentinel" in html
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        if process.returncode not in (0, -15):
            output = process.stdout.read() if process.stdout else ""
            raise AssertionError(f"uvicorn exited unexpectedly ({process.returncode}):\n{output}")
