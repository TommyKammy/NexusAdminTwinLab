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
    application = create_app(settings)
    application.state.db.create_all()
    with TestClient(application) as client, sync_playwright() as playwright:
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
        client.post(
            "/lab/scenarios/license-critical/activate",
            json={
                "confirmation": "reset-synthetic-state",
                "expected_current_scenario": "license-normal",
            },
        ).raise_for_status()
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
            browser_errors: list[str] = []
            page.on("console", lambda message: browser_errors.append(message.text) if message.type == "error" else None)
            page.on("pageerror", lambda error: browser_errors.append(str(error)))
            page.expose_function("atlFetch", atl_fetch)
            page.set_content(_vendor_html(surface), wait_until="load")
            page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
            assert page.locator("#vendor-name").inner_text() == title
            assert page.locator("#surface-content").inner_text().strip()
            assert page.locator("#source-summary").inner_text().strip()
            assert page.locator("body").get_attribute("data-surface") == surface
            assert page.locator("html").get_attribute("lang") == "en"
            assert page.locator(".spec-banner [lang='ja']").count() == 1
            assert page.locator("#surface-status").evaluate(
                "element => getComputedStyle(element).position"
            ) != "fixed"
            contrast_script = """element => {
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
            for selector in (".nav-item.active", ".context-help", ".vendor-footer a:first-child"):
                ratio = page.locator(selector).first.evaluate(contrast_script)
                assert ratio >= 4.5, f"{surface} {selector} contrast is {ratio:.2f}:1"
            small_visible_text = page.locator("body *").evaluate_all(
                "nodes => nodes.filter(node => node.getClientRects().length "
                "&& node.textContent.trim() && parseFloat(getComputedStyle(node).fontSize) < 11).length"
            )
            assert small_visible_text == 0
            assert page.locator("#surface-content button.presentation-only").count() >= 1
            assert page.locator("#surface-content button.presentation-only:enabled").count() == 0
            if surface == "intune":
                assert page.locator("#surface-cards .surface-card").count() == 3
                assert "Needs review" in page.locator("#surface-cards").inner_text()
                last_sync_values = page.locator("#surface-content tbody tr td:last-child").all_inner_texts()
                assert len(set(last_sync_values)) == len(last_sync_values)
                assert all(value.endswith("UTC") for value in last_sync_values)

            # Product-specific navigation is not a static mock: each representative menu
            # must load state-backed content through the same FastAPI runtime.
            for item in interactions.get(surface, []):
                page.locator("#vendor-nav").get_by_role("button", name=item, exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                assert page.locator("#surface-title").inner_text() == item
                assert page.locator("#surface-content").inner_text().strip()
                if surface == "okta" and item == "Event Hooks":
                    button = page.locator("#emit-okta-event")
                    assert button.is_enabled()
                    deliveries_before = len(
                        client.get("/lab/webhook-deliveries?provider=okta").json()["deliveries"]
                    )
                    button.click()
                    page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                    deliveries_after = len(
                        client.get("/lab/webhook-deliveries?provider=okta").json()["deliveries"]
                    )
                    assert deliveries_after == deliveries_before + 1
                    page.evaluate(
                        """() => {
                          const baseFetch = window.fetch;
                          window.__atlBaseFetch = baseFetch;
                          window.fetch = async (input, options = {}) => {
                            if (String(input).includes('/lab/webhooks/okta/emit')) {
                              return {
                                ok: false,
                                status: 500,
                                statusText: 'Synthetic failure',
                                headers: {get: () => null},
                                json: async () => ({detail: 'Synthetic command failure'}),
                                text: async () => 'Synthetic command failure',
                              };
                            }
                            return baseFetch(input, options);
                          };
                        }"""
                    )
                    failed_button = page.locator("#emit-okta-event")
                    failed_button.click()
                    page.locator("#surface-status.error").filter(
                        has_text="Synthetic command failure"
                    ).wait_for(timeout=20_000)
                    assert failed_button.is_enabled()
                    page.evaluate("window.fetch = window.__atlBaseFetch")
                if surface == "freshservice" and item == "Workflow Automator":
                    button = page.locator("#simulate-fs-workflow")
                    assert button.is_enabled()
                    deliveries_before = len(
                        client.get("/lab/webhook-deliveries?provider=freshservice").json()["deliveries"]
                    )
                    button.click()
                    page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                    deliveries_after = len(
                        client.get("/lab/webhook-deliveries?provider=freshservice").json()["deliveries"]
                    )
                    assert deliveries_after == deliveries_before + 3

            # Known gaps are part of the surfaced compatibility contract.
            page.locator("#show-gaps").click()
            page.locator("#gaps-dialog").wait_for(state="visible")
            assert len(page.locator("#gaps-content").inner_text().strip()) > 40
            page.locator("#gaps-dialog .dialog-close").click()
            page.locator("#gaps-dialog").wait_for(state="hidden")

            if surface == "okta":
                page.locator("#vendor-nav").get_by_role("button", name="People", exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                assert page.locator("#surface-content tbody tr").count() == 25
                assert page.locator(".list-toolbar .record-count").inner_text() == "1,200 people"
                assert "1–25 of 1,200 users" in page.locator(".directory-pagination").inner_text()
                page.evaluate(
                    """() => {
                      const next = document.querySelector('.directory-next');
                      next.click();
                      next.click();
                    }"""
                )
                page.locator("#surface-content tbody").filter(has_text="user00026").wait_for(timeout=20_000)
                assert page.locator(".page-number").inner_text() == "Page 2"
                page.locator(".directory-previous").click()
                page.locator("#surface-content tbody").filter(has_text="user00001").wait_for(timeout=20_000)
                search = page.locator('[data-server-list="okta"]')
                search.fill("user00777")
                page.locator("#surface-content tbody").filter(has_text="user00777").wait_for(timeout=20_000)
                assert page.locator("#surface-content tbody tr").count() == 1
                assert page.locator(".list-toolbar .record-count").inner_text() == "1 person"
                search.fill("missing-user")
                page.locator("#surface-content .empty").filter(has_text="No users match").wait_for(timeout=20_000)
                assert page.locator(".list-toolbar .record-count").inner_text() == "0 people"
                page.locator(".directory-clear").click()
                page.locator("#surface-content tbody").filter(has_text="user00001").wait_for(timeout=20_000)
                page.evaluate(
                    """() => {
                      const immediateFetch = window.fetch;
                      window.fetch = async (input, options = {}) => {
                        if (String(input).includes('q=user00001')) {
                          await new Promise(resolve => setTimeout(resolve, 900));
                        }
                        return immediateFetch(input, options);
                      };
                    }"""
                )
                search.fill("user00001")
                page.wait_for_timeout(300)
                search.fill("user00777")
                page.locator("#surface-content tbody").filter(has_text="user00777").wait_for(timeout=20_000)
                page.wait_for_timeout(1_000)
                assert search.input_value() == "user00777"
                assert page.locator("#surface-content tbody tr").count() == 1
                assert "user00777" in page.locator("#surface-content tbody").inner_text()
            elif surface == "freshservice":
                page.locator("#vendor-nav").get_by_role("button", name="Tickets", exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                assert page.locator("#surface-content").get_by_text("Cato", exact=False).count() >= 1
                assert page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - document.documentElement.clientWidth") <= 1
            elif surface == "m365":
                page.locator("#vendor-nav").get_by_role("button", name="Active users", exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                page.locator('[data-server-list="m365"]').fill("user00777")
                page.locator("#surface-content tbody").filter(has_text="user00777").wait_for(timeout=20_000)
            elif surface == "entra":
                page.locator("#vendor-nav").get_by_role("button", name="Users", exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                page.locator('[data-server-list="entra"]').fill("user00777")
                page.locator("#surface-content tbody").filter(has_text="user00777").wait_for(timeout=20_000)
                page.locator('[data-server-list="entra"]').fill("user00750")
                guest_row = page.locator("#surface-content tbody").filter(has_text="user00750")
                guest_row.wait_for(timeout=20_000)
                assert "Guest" in guest_row.inner_text()
            elif surface == "purview":
                page.locator("#run-purview-query").click()
                page.locator("#purview-result").filter(has_text="succeeded").wait_for(timeout=20_000)
                assert "record(s)" in page.locator("#purview-result").inner_text()
                assert page.locator("#purview-records tbody tr").count() >= 1
                assert "user00001@example.test" in page.locator("#purview-records").inner_text()

            screenshot = tmp_path / f"{surface}-admin-twin.png"
            page.screenshot(path=screenshot, full_page=True)
            assert screenshot.stat().st_size > 10_000

            if surface in {"freshservice", "entra", "intune"}:
                responsive_item = {"freshservice": "Tickets", "entra": "Users", "intune": "All devices"}[surface]
                page.locator("#vendor-nav").get_by_role("button", name=responsive_item, exact=True).click()
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                page.set_viewport_size({"width": 390, "height": 844})
                overflow = page.evaluate(
                    "Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) "
                    "- document.documentElement.clientWidth"
                )
                assert overflow <= 1, f"{surface} overflowed its 390px viewport by {overflow}px"

            assert browser_errors == []
            page.close()
        browser.close()
