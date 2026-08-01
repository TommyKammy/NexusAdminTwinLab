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


def _vendor_html(surface: str) -> str:
    static = ROOT / "src" / "nexus_admin_twin_lab" / "static"
    html = (static / "vendor.html").read_text(encoding="utf-8").replace("__SURFACE__", surface)
    css = (static / "vendor.css").read_text(encoding="utf-8")
    js = (static / "vendor.js").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="/assets/vendor.css" />', f"<style>{css}</style>")
    bridge = r'''
<script>
window.fetch = async (input, options = {}) => {
  const result = await window.atlFetch({path:String(input),method:options.method||'GET',body:options.body||null,headers:options.headers||{}});
  return {ok:result.status>=200&&result.status<300,status:result.status,statusText:result.statusText,headers:{get:(name)=>result.headers[String(name).toLowerCase()]||null},json:async()=>result.body,text:async()=>typeof result.body==='string'?result.body:JSON.stringify(result.body)};
};
</script>
'''
    return html.replace('<script src="/assets/vendor.js" defer></script>', bridge + f"<script>{js}</script>")


@pytest.mark.browser
def test_real_chromium_runs_all_public_spec_admin_surfaces(tmp_path: Path):
    data_dir = tmp_path / "vendor-browser"
    settings = Settings(
        environment="browser-s4",
        database_url=f"sqlite:///{data_dir / 'lab.db'}",
        data_dir=data_dir,
        evidence_dir=data_dir / "evidence",
        scenario_dir=ROOT / "scenarios",
        contract_dir=ROOT / "contracts",
        compatibility_mode="public-spec",
        live_conformance_required=False,
        auto_seed=True,
        retry_base_seconds=0,
    )
    configured = os.environ.get("ATL_CHROMIUM_PATH")
    executable = Path(configured) if configured else Path("/usr/bin/chromium")
    with TestClient(create_app(settings)) as client, sync_playwright() as playwright:
        options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        if executable.exists():
            options["executable_path"] = str(executable)
        browser = playwright.chromium.launch(**options)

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

        # Give Freshservice a real synthetic ticket so list/detail-oriented UI paths are meaningful.
        client.post("/lab/scenarios/license-critical/activate", json={}).raise_for_status()
        client.post(
            "/workflows/license-capacity-sentinel/run",
            json={"triggered_by": "browser-s4"},
        ).raise_for_status()

        expected = {
            "okta": "Okta Admin Twin",
            "freshservice": "Freshservice Twin",
            "m365": "Microsoft 365 Admin Twin",
            "entra": "Microsoft Entra Admin Twin",
            "intune": "Microsoft Intune Admin Twin",
            "purview": "Microsoft Purview Twin",
            "cato": "Cato Management Twin",
        }
        interactions = {
            "okta": ["Groups", "Applications", "System Log", "Event Hooks"],
            "freshservice": ["Tickets", "Workflow Automator", "Webhook deliveries"],
            "m365": ["Active users", "Licenses", "Service health", "Message center"],
            "entra": ["Users", "Risky sign-ins", "Audit logs"],
            "intune": ["All devices", "Compliance", "Audit logs"],
            "cato": ["Topology", "Experience Monitoring", "Events", "Audit Trail"],
        }
        for surface, title in expected.items():
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.expose_function("atlFetch", atl_fetch)
            page.set_content(_vendor_html(surface), wait_until="load")
            page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
            assert page.locator("#vendor-name").inner_text() == title
            assert page.locator("#surface-content").inner_text().strip()
            assert page.locator("#source-summary").inner_text().strip()
            assert page.locator("body").get_attribute("data-surface") == surface

            # Product-specific navigation is not a static mock: each representative menu
            # must load state-backed content through the same FastAPI runtime.
            for item in interactions.get(surface, []):
                page.locator("#vendor-nav").get_by_role("button", name=item, exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                assert page.locator("#surface-title").inner_text() == item
                assert page.locator("#surface-content").inner_text().strip()

            # Known gaps are part of the surfaced compatibility contract.
            page.locator("#show-gaps").click()
            page.locator("#gaps-dialog").wait_for(state="visible")
            assert len(page.locator("#gaps-content").inner_text().strip()) > 40
            page.locator("#gaps-dialog .dialog-close").click()
            page.locator("#gaps-dialog").wait_for(state="hidden")

            if surface == "okta":
                page.locator("#vendor-nav").get_by_role("button", name="People", exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                page.locator("#global-search").fill("user00001")
                assert page.locator("#surface-content tbody tr:visible").count() >= 1
                page.locator("#global-search").fill("")
            elif surface == "freshservice":
                page.locator("#vendor-nav").get_by_role("button", name="Tickets", exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                assert page.locator("#surface-content").get_by_text("Cato", exact=False).count() >= 1
            elif surface == "purview":
                page.locator("#run-purview-query").click()
                page.locator("#purview-result").filter(has_text="succeeded").wait_for(timeout=20_000)
                assert "record(s)" in page.locator("#purview-result").inner_text()

            screenshot = tmp_path / f"{surface}-admin-twin.png"
            page.screenshot(path=screenshot, full_page=True)
            assert screenshot.stat().st_size > 10_000
            page.close()
        browser.close()
