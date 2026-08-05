from __future__ import annotations

import argparse
import json
import traceback
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import Page, sync_playwright


SURFACES = {
    "okta": ("/okta-admin", "Okta Admin Twin"),
    "freshservice": ("/freshservice", "Freshservice Twin"),
    "m365": ("/m365-admin", "Microsoft 365 Admin Twin"),
    "entra": ("/entra-admin", "Microsoft Entra Admin Twin"),
    "intune": ("/intune-admin", "Microsoft Intune Admin Twin"),
    "purview": ("/purview", "Microsoft Purview Twin"),
    "cato": ("/cato", "Cato Management Twin"),
}

INTERACTIONS = {
    "okta": ["Groups", "Applications", "System Log", "Event Hooks"],
    "freshservice": ["Tickets", "Workflow Automator", "Webhook deliveries"],
    "m365": ["Active users", "Licenses", "Service health", "Message center"],
    "entra": ["Users", "Risky sign-ins", "Audit logs"],
    "intune": ["All devices", "Compliance", "Audit logs"],
    "cato": ["Topology", "Experience Monitoring", "Events", "Audit Trail"],
}


def _attach_diagnostics(page: Page, console_errors: list[dict], page_errors: list[dict]) -> None:
    page.on(
        "console",
        lambda message: console_errors.append(
            {"url": page.url, "type": message.type, "text": message.text}
        )
        if message.type == "error"
        else None,
    )
    page.on(
        "pageerror",
        lambda error: page_errors.append({"url": page.url, "error": str(error)}),
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")
    output_dir = args.output_dir
    screenshots_dir = output_dir / "screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "schema": "nexus.admin-twin.container-browser/v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "passed": False,
        "surfaces": {},
        "lab_control": {},
        "console_errors": [],
        "page_errors": [],
        "error": None,
    }

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
        try:
            lab_page = context.new_page()
            _attach_diagnostics(lab_page, report["console_errors"], report["page_errors"])
            lab_page.goto(f"{base_url}/ui", wait_until="networkidle")
            lab_page.locator("#status-message").filter(has_text="Lab is ready").wait_for(timeout=20_000)
            lab_page.select_option("#scenario-select", "license-critical")
            lab_page.click("#activate-scenario")
            confirmation = lab_page.locator("#scenario-confirm-dialog")
            confirmation.wait_for(state="visible")
            assert "30個のSynthetic DBテーブル" in confirmation.inner_text()
            confirmation.get_by_role("button", name="Stateをリセットして適用").click()
            lab_page.locator("#status-message").filter(has_text="適用しました").wait_for(timeout=20_000)

            fault = lab_page.evaluate(
                """async () => {
                  const created = await fetch('/lab/faults', {
                    method: 'POST', headers: {'Content-Type':'application/json'},
                    body: JSON.stringify({provider:'okta', operation:'m7.browser.probe',
                      effect:'delay', phase:'before', delay_ms:1, remaining_triggers:1})
                  });
                  const createdBody = await created.json();
                  const listed = await fetch('/lab/faults').then(r => r.json());
                  const cleared = await fetch('/lab/faults', {method:'DELETE'}).then(r => r.json());
                  return {created_status: created.status, fault_id: createdBody.fault_id,
                    listed_count: listed.faults.length, deleted: cleared.deleted};
                }"""
            )
            assert fault["created_status"] == 201
            assert fault["listed_count"] >= 1
            assert fault["deleted"] >= 1

            lab_page.click("#run-sentinel")
            lab_page.locator("#status-message").filter(has_text="succeeded").wait_for(timeout=30_000)
            ticket_count = int(lab_page.locator("#ticket-count").inner_text())
            assert ticket_count == 1
            assert "critical" in lab_page.locator("#license-body").inner_text().lower()
            lab_page.locator(".verify-evidence").first.click()
            lab_page.locator("#status-message").filter(has_text="VALID").wait_for(timeout=20_000)
            lab_page.reload(wait_until="networkidle")
            lab_page.locator("#status-message").filter(has_text="Lab is ready").wait_for(timeout=20_000)
            assert "not run" not in lab_page.locator("#license-body").inner_text().lower()
            assert "critical" in lab_page.locator("#license-body").inner_text().lower()
            api_tickets = lab_page.evaluate("fetch('/api/v2/tickets').then(r => r.json())")
            assert len(api_tickets["tickets"]) == ticket_count
            lab_screenshot = screenshots_dir / "lab-control.png"
            lab_page.screenshot(path=lab_screenshot, full_page=True)
            assert lab_screenshot.stat().st_size > 10_000
            report["lab_control"] = {
                "scenario": "license-critical",
                "workflow_status": "succeeded",
                "ticket_count_ui": ticket_count,
                "ticket_count_api": len(api_tickets["tickets"]),
                "fault_round_trip": fault,
                "evidence_status": "VALID",
                "screenshot": str(lab_screenshot),
            }

            for surface, (path, title) in SURFACES.items():
                page = context.new_page()
                _attach_diagnostics(page, report["console_errors"], report["page_errors"])
                page.goto(f"{base_url}{path}", wait_until="networkidle")
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                assert page.locator("#vendor-name").inner_text() == title
                assert page.locator("body").get_attribute("data-surface") == surface
                assert page.locator("#surface-content").inner_text().strip()
                assert page.locator("#source-summary").inner_text().strip()
                assert page.locator("html").get_attribute("lang") == "en"
                assert page.locator("#surface-content button.presentation-only").count() >= 1
                assert page.locator("#surface-content button.presentation-only:enabled").count() == 0

                for item in INTERACTIONS.get(surface, []):
                    page.locator("#vendor-nav").get_by_role("button", name=item, exact=True).click()
                    page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                    assert page.locator("#surface-title").inner_text() == item
                    assert page.locator("#surface-content").inner_text().strip()

                page.locator("#show-gaps").click()
                page.locator("#gaps-dialog").wait_for(state="visible")
                assert len(page.locator("#gaps-content").inner_text().strip()) > 40
                page.locator("#gaps-dialog .dialog-close").click()

                if surface == "okta":
                    page.locator("#vendor-nav").get_by_role("button", name="People", exact=True).click()
                    page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                    assert page.locator("#surface-content tbody tr").count() == 25
                    page.locator(".directory-next").click()
                    page.locator("#surface-content tbody").filter(has_text="user00026").wait_for(timeout=20_000)
                    page.locator(".directory-previous").click()
                    page.locator("#surface-content tbody").filter(has_text="user00001").wait_for(timeout=20_000)
                    page.locator('[data-server-list="okta"]').fill("user00777")
                    page.locator("#surface-content tbody").filter(has_text="user00777").wait_for(timeout=20_000)
                elif surface == "freshservice":
                    page.locator("#vendor-nav").get_by_role("button", name="Tickets", exact=True).click()
                    page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                    assert page.locator("#surface-content").get_by_text("Cato", exact=False).count() >= 1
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
                elif surface == "purview":
                    page.locator("#run-purview-query").click()
                    page.locator("#purview-result").filter(has_text="succeeded").wait_for(timeout=20_000)
                    assert "record(s)" in page.locator("#purview-result").inner_text()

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
                    page.set_viewport_size({"width": 1440, "height": 1000})

                screenshot = screenshots_dir / f"{surface}.png"
                page.screenshot(path=screenshot, full_page=True)
                assert screenshot.stat().st_size > 10_000
                report["surfaces"][surface] = {
                    "path": path,
                    "title": title,
                    "interactions": INTERACTIONS.get(surface, []),
                    "screenshot": str(screenshot),
                    "screenshot_bytes": screenshot.stat().st_size,
                }
                page.close()

            assert not report["console_errors"]
            assert not report["page_errors"]
            report["passed"] = True
        except Exception as exc:
            report["error"] = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
        finally:
            context.tracing.stop(path=output_dir / "trace.zip")
            browser.close()

    (output_dir / "browser-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "passed": report["passed"],
                "surface_count": len(report["surfaces"]),
                "console_errors": len(report["console_errors"]),
                "page_errors": len(report["page_errors"]),
                "error": report["error"].splitlines()[0] if report["error"] else None,
            }
        )
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
