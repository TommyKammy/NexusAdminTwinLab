from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from nexus_admin_twin_lab.app import create_app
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
    with TestClient(create_app(settings)) as client, sync_playwright() as playwright:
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
        page.select_option("#scenario-select", "license-critical")
        page.click("#activate-scenario")
        page.locator("#status-message").filter(has_text="適用しました").wait_for(timeout=15000)
        page.click("#run-sentinel")
        page.locator("#status-message").filter(has_text="succeeded").wait_for(timeout=15000)
        assert page.locator("#ticket-count").inner_text() == "1"
        assert "critical" in page.locator("#license-body").inner_text().lower()
        page.locator(".verify-evidence").first.click()
        page.locator("#status-message").filter(has_text="VALID").wait_for(timeout=15000)
        screenshot = tmp_path / "admin-twin-lab-browser.png"
        page.screenshot(path=screenshot, full_page=True)
        assert screenshot.stat().st_size > 10_000
        browser.close()
