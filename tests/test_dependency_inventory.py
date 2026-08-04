from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_project_dependency_ranges_are_satisfied(tmp_path: Path):
    output = tmp_path / "dependency-inventory.json"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "check_project_dependencies.py"),
            "--extras",
            "dev,browser",
            "--output",
            str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["passed"] is True
    assert report["failures"] == []
