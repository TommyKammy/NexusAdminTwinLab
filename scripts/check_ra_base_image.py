from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path


PINNED_FROM_PATTERN = re.compile(
    r"^FROM\s+(?P<image>python:3\.13-alpine)@(?P<digest>sha256:[0-9a-f]{64})\s*$",
    re.MULTILINE,
)
INSPECT_DIGEST_PATTERN = re.compile(
    r"^Digest:\s+(?P<digest>sha256:[0-9a-f]{64})\s*$",
    re.MULTILINE,
)


def pinned_reference(dockerfile_text: str) -> tuple[str, str]:
    match = PINNED_FROM_PATTERN.search(dockerfile_text)
    if not match:
        raise ValueError("Dockerfile must pin python:3.13-alpine by sha256 index digest")
    return match.group("image"), match.group("digest")


def inspected_index_digest(inspect_output: str) -> str:
    match = INSPECT_DIGEST_PATTERN.search(inspect_output)
    if not match:
        raise ValueError("docker buildx output did not contain an index digest")
    return match.group("digest")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Detect whether the Python base image moved beyond the approved RA baseline"
    )
    parser.add_argument("--dockerfile", type=Path, default=Path("Dockerfile"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/ra-base-image-monitor.json"))
    args = parser.parse_args()

    image, approved_digest = pinned_reference(args.dockerfile.read_text(encoding="utf-8"))
    completed = subprocess.run(
        ["docker", "buildx", "imagetools", "inspect", image],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            "unable to inspect upstream Python image: "
            + (completed.stderr.strip() or f"exit {completed.returncode}")
        )
    upstream_digest = inspected_index_digest(completed.stdout)
    unchanged = upstream_digest == approved_digest
    report = {
        "schema": "nexus.admin-twin.ra-base-image-monitor/v1",
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "risk_acceptance": "RA-2026-08-02-01",
        "owner": "repository owner / project maintainer",
        "image": image,
        "approved_index_digest": approved_digest,
        "upstream_index_digest": upstream_digest,
        "status": "PASS" if unchanged else "REVIEW_REQUIRED",
        "action": (
            "RA remains open; upstream index is unchanged."
            if unchanged
            else "Upstream index changed. Determine whether the three scoped CVEs are fixed, "
            "then expire or reapprove the RA before rebuilding."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"RA BASE IMAGE MONITOR: {report['status']}")
    print(f"- approved: {approved_digest}")
    print(f"- upstream: {upstream_digest}")
    print(f"- report: {args.output}")
    return 0 if unchanged else 2


if __name__ == "__main__":
    raise SystemExit(main())
