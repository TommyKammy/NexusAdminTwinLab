from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_deployment_assets_validate():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_deployment.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "DEPLOYMENT VALIDATION: PASS" in result.stdout
