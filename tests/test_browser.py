from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from nexus_admin_twin_lab.app import create_app
from nexus_admin_twin_lab.models import WorkflowRun
from nexus_admin_twin_lab.settings import Settings


ROOT = Path(__file__).resolve().parents[1]


def _browser_html() -> str:
    static = ROOT / "src" / "nexus_admin_twin_lab" / "static"
    html = (static / "index.html").read_text(encoding="utf-8")
    css = (static / "styles.css").read_text(encoding="utf-8")
    js = (static / "app.js").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="/assets/styles.css" />', f"<style>{css}</style>")
    fetch_bridge = r"""
<script>
window.fetch = async (input, options = {}) => {
  const result = await window.atlFetch({
    path: String(input),
    method: options.method || 'GET',
    body: options.body || null,
    headers: options.headers || {}
  });
  return {
    ok: result.status >= 200 && result.status < 300,
    status: result.status,
    statusText: result.statusText,
    headers: { get: (name) => result.headers[String(name).toLowerCase()] || null },
    json: async () => result.body,
    text: async () => typeof result.body === 'string' ? result.body : JSON.stringify(result.body)
  };
};
</script>
"""
    html = html.replace('<script src="/assets/app.js" defer></script>', fetch_bridge + f"<script>{js}</script>")
    return html


@pytest.mark.browser
def test_real_chromium_runs_admin_portal(tmp_path: Path):
    """Execute the real portal HTML/JS in Chromium without weakening host URL policy.

    This CI image applies URLBlocklist=* to Chromium. The browser therefore runs the
    real UI and JavaScript while fetch calls are bridged to the real FastAPI app via
    TestClient. HTTP socket startup is covered separately in test_server_startup.py.
    """

    configured_chromium = os.environ.get("ATL_CHROMIUM_PATH")
    system_chromium = Path(configured_chromium) if configured_chromium else Path("/usr/bin/chromium")
    data_dir = tmp_path / "browser"
    settings = Settings(
        environment="browser-test",
        database_url=f"sqlite:///{data_dir / 'lab.db'}",
        data_dir=data_dir,
        evidence_dir=data_dir / "evidence",
        scenario_dir=ROOT / "scenarios",
        auto_seed=True,
        retry_base_seconds=0,
    )
    application = create_app(settings)
    application.state.db.create_all()
    with TestClient(application) as client, sync_playwright() as playwright:
        launch_options = {
            "headless": True,
            "args": ["--no-sandbox", "--disable-dev-shm-usage"],
        }
        if system_chromium.exists():
            launch_options["executable_path"] = str(system_chromium)
        browser = playwright.chromium.launch(**launch_options)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})

        def atl_fetch(request: dict) -> dict:
            headers = dict(request.get("headers") or {})
            response = client.request(
                request.get("method", "GET"),
                request["path"],
                content=request.get("body"),
                headers=headers,
            )
            try:
                body = response.json()
            except json.JSONDecodeError:
                body = response.text
            return {
                "status": response.status_code,
                "statusText": response.reason_phrase,
                "headers": {key.lower(): value for key, value in response.headers.items()},
                "body": body,
            }

        page.expose_function("atlFetch", atl_fetch)
        page.set_content(_browser_html(), wait_until="load")
        page.locator("#status-message").filter(has_text="Lab is ready").wait_for(timeout=15000)
        assert page.locator("h1").inner_text() == "License Capacity Sentinel"
        assert page.locator("#current-scenario").inner_text() == "license-normal"
        assert page.locator("#scenario-select").input_value() == "license-normal"
        assert page.locator("small").evaluate_all(
            "nodes => nodes.every(node => parseFloat(getComputedStyle(node).fontSize) >= 11)"
        )
        eyebrow_contrast = page.locator(".eyebrow").first.evaluate(
            """element => {
              const rgb = value => value.match(/[\\d.]+/g).slice(0, 3).map(Number);
              const luminance = values => {
                const channels = values.map(value => value / 255).map(
                  value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
                );
                return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
              };
              let node = element;
              let background = [255, 255, 255];
              while (node) {
                const value = getComputedStyle(node).backgroundColor;
                const parts = value.match(/[\\d.]+/g).map(Number);
                if (parts.length === 3 || parts[3] > 0) { background = parts.slice(0, 3); break; }
                node = node.parentElement;
              }
              const foregroundLuminance = luminance(rgb(getComputedStyle(element).color));
              const backgroundLuminance = luminance(background);
              return (Math.max(foregroundLuminance, backgroundLuminance) + 0.05)
                / (Math.min(foregroundLuminance, backgroundLuminance) + 0.05);
            }"""
        )
        assert eyebrow_contrast >= 4.5

        page.select_option("#scenario-select", "license-critical")
        page.click("#activate-scenario")
        confirmation = page.locator("#scenario-confirm-dialog")
        assert confirmation.is_visible()
        assert "license-normal" in confirmation.inner_text()
        assert "license-critical" in confirmation.inner_text()
        assert "30個のSynthetic DBテーブル内のデータ" in confirmation.inner_text()
        assert "Evidenceファイル自体は削除されません" in confirmation.inner_text()
        cancel = confirmation.get_by_role("button", name="キャンセル")
        assert cancel.evaluate("element => element === document.activeElement")
        cancel.click()
        assert not confirmation.is_visible()
        assert client.get("/lab/state").json()["scenario"]["name"] == "license-normal"

        page.click("#activate-scenario")
        confirmation.get_by_role("button", name="Stateをリセットして適用").click()
        page.locator("#status-message").filter(has_text="適用しました").wait_for(timeout=15000)
        assert page.locator("#scenario-select").input_value() == "license-critical"
        page.click("#run-sentinel")
        page.locator("#status-message").filter(has_text="succeeded").wait_for(timeout=15000)
        assert page.locator("#ticket-count").inner_text() == "1"
        assert "critical" in page.locator("#license-body").inner_text().lower()
        page.locator(".verify-evidence").first.click()
        page.locator("#status-message").filter(has_text="VALID").wait_for(timeout=15000)

        successful_run = next(
            run
            for run in client.get("/workflows/license-capacity-sentinel/runs").json()["runs"]
            if run["status"] == "succeeded"
        )
        decision_time = datetime.now(timezone.utc) + timedelta(seconds=1)
        with client.app.state.db.session() as session:
            session.add(
                WorkflowRun(
                    id="run-browser-already-executed",
                    workflow="license-capacity-sentinel",
                    scenario_name="license-critical",
                    status="already_executed",
                    triggered_by="browser-s4",
                    started_at=decision_time,
                    completed_at=decision_time,
                    result={
                        "summary": {
                            "executed": False,
                            "reason": "already_executed",
                            "failure": "sensitive-internal-marker",
                        },
                        "lock": {"owner_token": "legacy-owner-token"},
                        "retry_log": [{"detail": "sensitive-internal-marker"}],
                        "result_ref": successful_run["run_id"],
                    },
                    error="sensitive-internal-marker",
                )
            )
        public_decision = next(
            run
            for run in client.get("/workflows/license-capacity-sentinel/runs").json()["runs"]
            if run["run_id"] == "run-browser-already-executed"
        )
        assert "lock" not in public_decision["result"]
        assert "retry_log" not in public_decision["result"]
        assert "failure" not in public_decision["result"]["summary"]
        assert public_decision["result"]["effective_result"]["systems"]
        assert public_decision["error"] == "workflow_execution_failed"
        assert "sensitive-internal-marker" not in json.dumps(public_decision)

        reloaded = browser.new_page(viewport={"width": 1440, "height": 1000})
        reloaded.expose_function("atlFetch", atl_fetch)
        reloaded.set_content(_browser_html(), wait_until="load")
        reloaded.locator("#status-message").filter(has_text="Lab is ready").wait_for(timeout=15000)
        assert reloaded.locator("#scenario-select").input_value() == "license-critical"
        cato_row = reloaded.locator("#license-body tr").filter(has_text="cato")
        assert "critical" in cato_row.inner_text().lower()
        assert "not run" not in reloaded.locator("#license-body").inner_text().lower()

        screenshot = tmp_path / "admin-twin-lab-browser.png"
        reloaded.screenshot(path=screenshot, full_page=True)
        assert screenshot.stat().st_size > 10_000
        browser.close()
