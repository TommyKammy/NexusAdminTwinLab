from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "artifacts", "data", "__pycache__"}
PATTERNS = {
    "AWS access key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Bearer token": re.compile(r"Bearer\s+[A-Za-z0-9._~-]{30,}"),
    "Real corporate email": re.compile(r"[A-Za-z0-9._%+-]+@(?!example\.test)[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}
ALLOWLIST_FILES = {
    "docs/reference/Nexus_Admin_Twin_Lab_統合計画設計書_v0.2.md",
    "docs/reference/Nexus_Admin_Twin_Lab_総点検報告書_v0.2.md",
}


def main() -> int:
    findings: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_DIRS for part in path.parts):
            continue
        rel = path.relative_to(ROOT).as_posix()
        if rel in ALLOWLIST_FILES or path.suffix.lower() in {".png", ".jpg", ".zip", ".xlsx", ".db"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{rel}: {label}")
    if findings:
        print("SECRET/SYNTHETIC DATA CHECK: FAIL")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print("SECRET/SYNTHETIC DATA CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
