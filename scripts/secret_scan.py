from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path


PATTERNS = {
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "aws-access-key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "github-token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,255}\b|\bgithub_pat_[A-Za-z0-9_]{40,255}\b"),
    "openai-key": re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
    "slack-token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
}


def tracked_files(root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True
    )
    return [root / item.decode() for item in result.stdout.split(b"\0") if item]


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan tracked text files for high-confidence secret formats")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    findings: list[dict[str, object]] = []
    scanned = 0
    for path in tracked_files(root):
        # The scanner source necessarily contains the detection signatures.
        if path.resolve() == Path(__file__).resolve():
            continue
        if not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        scanned += 1
        for line_number, line in enumerate(lines, start=1):
            for rule, pattern in PATTERNS.items():
                if pattern.search(line):
                    findings.append(
                        {
                            "file": str(path.relative_to(root)),
                            "line": line_number,
                            "rule": rule,
                        }
                    )
    ignored_env = subprocess.run(
        ["git", "check-ignore", "-q", ".env.colima"], cwd=root
    ).returncode == 0
    tracked_env = subprocess.run(
        ["git", "ls-files", "--error-unmatch", ".env.colima"],
        cwd=root,
        capture_output=True,
    ).returncode == 0
    report = {
        "result": "PASS" if not findings and ignored_env and not tracked_env else "FAIL",
        "tracked_text_files_scanned": scanned,
        "findings": findings,
        "env_colima_ignored": ignored_env,
        "env_colima_tracked": tracked_env,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"SECRET SCAN: {report['result']}")
    print(f"- tracked text files: {scanned}")
    print(f"- findings: {len(findings)}")
    print(f"- .env.colima ignored: {ignored_env}")
    print(f"- .env.colima tracked: {tracked_env}")
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
