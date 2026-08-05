from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from nexus_admin_twin_lab.app import create_app
from nexus_admin_twin_lab.settings import Settings

ROOT = Path(__file__).resolve().parents[1]


def browser_html() -> str:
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
    return html.replace(
        '<script src="/assets/app.js" defer></script>',
        fetch_bridge + f"<script>{js}</script>",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture the real Admin Twin Lab UI in Chromium")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "admin-twin-lab-ui.png")
    parser.add_argument("--scenario", default="license-critical")
    args = parser.parse_args()

    configured_chromium = os.environ.get("ATL_CHROMIUM_PATH")
    system_chromium = Path(configured_chromium) if configured_chromium else Path("/usr/bin/chromium")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="atl-capture-") as temp:
        data_dir = Path(temp)
        settings = Settings(
            environment="capture",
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
            page = browser.new_page(viewport={"width": 1440, "height": 1100}, device_scale_factor=1)

            def atl_fetch(request: dict) -> dict:
                response = client.request(
                    request.get("method", "GET"),
                    request["path"],
                    content=request.get("body"),
                    headers=dict(request.get("headers") or {}),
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
            page.set_content(browser_html(), wait_until="load")
            page.locator("#status-message").filter(has_text="Lab is ready").wait_for(timeout=15000)
            page.select_option("#scenario-select", args.scenario)
            page.click("#activate-scenario")
            page.locator("#scenario-confirm-dialog").get_by_role(
                "button", name="Stateをリセットして適用"
            ).click()
            page.locator("#status-message").filter(has_text="適用しました").wait_for(timeout=15000)
            page.click("#run-sentinel")
            page.locator("#status-message").filter(has_text="succeeded").wait_for(timeout=15000)
            page.screenshot(path=args.output, full_page=True)
            browser.close()

    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
