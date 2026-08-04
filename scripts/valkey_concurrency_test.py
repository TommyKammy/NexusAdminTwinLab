from __future__ import annotations

import argparse
import asyncio
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx


async def run(base_url: str, concurrency: int) -> dict:
    gate = asyncio.Event()

    async with httpx.AsyncClient(base_url=base_url, timeout=60) as client:
        async def invoke(index: int) -> dict:
            await gate.wait()
            response = await client.post(
                "/workflows/license-capacity-sentinel/run",
                json={"triggered_by": f"m6-concurrency-{index:02d}"},
            )
            payload = response.json()
            return {
                "index": index,
                "http_status": response.status_code,
                "run_id": payload.get("run_id"),
                "workflow_status": payload.get("status"),
                "result_ref": payload.get("result", {}).get("result_ref"),
            }

        tasks = [asyncio.create_task(invoke(index)) for index in range(concurrency)]
        gate.set()
        responses = await asyncio.gather(*tasks)

    statuses = Counter(item["workflow_status"] for item in responses)
    passed = (
        statuses["succeeded"] == 1
        and sum(statuses.values()) == concurrency
        and set(statuses) <= {"succeeded", "another_execution_in_progress", "already_executed"}
        and all(item["http_status"] == 200 for item in responses)
    )
    return {
        "schema": "nexus.admin-twin.valkey-concurrency/v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "concurrency": concurrency,
        "passed": passed,
        "status_counts": dict(sorted(statuses.items())),
        "responses": sorted(responses, key=lambda item: item["index"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    report = asyncio.run(run(args.base_url.rstrip("/"), args.concurrency))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("passed", "concurrency", "status_counts")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
