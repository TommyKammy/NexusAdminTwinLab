from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from nexus_admin_twin_lab import __version__

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PREFIX = f"Nexus_Admin_Twin_Lab_Wave1_S4_v{__version__}-colima-validated-rc1"
EXCLUDED_PARTS = {".git", ".venv", "__pycache__", ".pytest_cache", "dist"}
EXCLUDED_NAMES = {".coverage", ".env", ".env.colima", "RELEASE_MANIFEST.json"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def should_include(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if not path.is_file():
        return False
    if any(part in EXCLUDED_PARTS or part.endswith(".egg-info") for part in rel.parts):
        return False
    if path.name in EXCLUDED_NAMES or path.name.startswith(".coverage") or path.suffix == ".pyc":
        return False
    if path.name.startswith(".env") and not path.name.endswith(".example"):
        return False
    if rel.parts and rel.parts[0] == "data":
        return len(rel.parts) >= 2 and rel.parts[1] == "fixtures"
    return True


def included_files() -> list[Path]:
    return [path for path in sorted(ROOT.rglob("*")) if should_include(path)]


def git_commit() -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    return result.stdout.strip() or None


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    archive = DIST / f"{PREFIX}.zip"
    manifest_path = DIST / f"{PREFIX}_MANIFEST.json"
    files = included_files()
    manifest = {
        "schema": "nexus.admin-twin.release-manifest/v1",
        "artifact": "Nexus Admin Twin Lab Wave 1 Public-Spec S4",
        "version": __version__,
        "release_qualifier": "colima-validated-rc1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "git_commit": git_commit(),
        "compatibility_mode": "public-spec",
        "target_level": "S4",
        "live_tenant_verified": False,
        "file_count": len(files),
        "files": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in files
        ],
    }
    payload = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    manifest_path.write_text(payload, encoding="utf-8")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as output:
        for path in files:
            output.write(path, arcname=f"{PREFIX}/{path.relative_to(ROOT)}")
        output.writestr(f"{PREFIX}/RELEASE_MANIFEST.json", payload)

    sums = DIST / f"{PREFIX}_SHA256SUMS.txt"
    sums.write_text(
        f"{sha256(archive)}  {archive.name}\n"
        f"{sha256(manifest_path)}  {manifest_path.name}\n",
        encoding="utf-8",
    )
    print(f"PACKAGE RELEASE: PASS")
    print(f"- files: {len(files)}")
    print(f"- archive: {archive}")
    print(f"- manifest: {manifest_path}")
    print(f"- sums: {sums}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
