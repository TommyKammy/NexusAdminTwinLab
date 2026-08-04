from __future__ import annotations

import argparse
import json
import math
import statistics
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from nexus_admin_twin_lab.db import Database
from nexus_admin_twin_lab.scenario import ScenarioService
from nexus_admin_twin_lab.settings import Settings
from nexus_admin_twin_lab.workflow import LicenseCapacitySentinel

ROOT = Path(__file__).resolve().parents[1]


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(len(ordered) * fraction) - 1))
    return ordered[index]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a local UC-01 performance smoke test")
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--max-p95-seconds", type=float, default=5.0)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts" / "performance")
    args = parser.parse_args()
    if args.iterations < 2:
        raise SystemExit("iterations must be at least 2")

    with tempfile.TemporaryDirectory(prefix="atl-benchmark-") as temp:
        data_dir = Path(temp)
        settings = Settings(
            environment="benchmark",
            database_url=f"sqlite:///{data_dir / 'benchmark.db'}",
            data_dir=data_dir,
            evidence_dir=data_dir / "evidence",
            scenario_dir=ROOT / "scenarios",
            auto_seed=False,
            retry_base_seconds=0,
        )
        database = Database(settings.database_url)
        database.create_all()
        durations: list[float] = []
        try:
            with database.session() as session:
                ScenarioService(settings.scenario_dir).activate(session, "license-normal", force=True)
                for index in range(args.iterations):
                    started = time.perf_counter()
                    run = LicenseCapacitySentinel(session, settings).run(
                        triggered_by="benchmark",
                        scenario_name=f"license-normal-{index + 1}",
                    )
                    durations.append(time.perf_counter() - started)
                    if run.status != "succeeded":
                        raise SystemExit(f"benchmark workflow failed: {run.error}")
        finally:
            database.engine.dispose()

    p95 = percentile(durations, 0.95)
    report = {
        "schema": "nexus.admin-twin.performance/v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": "local-sqlite-synthetic",
        "iterations": args.iterations,
        "durations_seconds": durations,
        "mean_seconds": statistics.mean(durations),
        "median_seconds": statistics.median(durations),
        "min_seconds": min(durations),
        "max_seconds": max(durations),
        "p95_seconds": p95,
        "gate_seconds": args.max_p95_seconds,
        "passed": p95 <= args.max_p95_seconds,
        "note": "Smoke benchmark only; not a production capacity result.",
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "sentinel-performance.json"
    md_path = args.output_dir / "sentinel-performance.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(
        "\n".join(
            [
                "# License Capacity Sentinel Performance Smoke",
                "",
                f"- Result: {'PASS' if report['passed'] else 'FAIL'}",
                f"- Environment: {report['environment']}",
                f"- Iterations: {report['iterations']}",
                f"- Mean: {report['mean_seconds']:.4f} s",
                f"- Median: {report['median_seconds']:.4f} s",
                f"- p95: {report['p95_seconds']:.4f} s",
                f"- Smoke gate: {report['gate_seconds']:.2f} s",
                "",
                report["note"],
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"PERFORMANCE SMOKE: {'PASS' if report['passed'] else 'FAIL'} p95={p95:.4f}s")
    print(json_path)
    print(md_path)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
