from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from nexus_admin_twin_lab.app import create_app
from nexus_admin_twin_lab.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
SURFACES = {
    "okta": "Okta Admin Twin",
    "freshservice": "Freshservice Twin",
    "m365": "Microsoft 365 Admin Twin",
    "entra": "Microsoft Entra Admin Twin",
    "intune": "Microsoft Intune Admin Twin",
    "purview": "Microsoft Purview Twin",
    "cato": "Cato Management Twin",
}


def vendor_html(surface: str) -> str:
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


def contact_sheet(paths: list[tuple[str, Path]], output: Path) -> None:
    cards: list[Image.Image] = []
    for title, path in paths:
        image = Image.open(path).convert("RGB")
        ratio = min(640 / image.width, 410 / image.height)
        image = image.resize((int(image.width * ratio), int(image.height * ratio)))
        card = Image.new("RGB", (680, 470), "white")
        draw = ImageDraw.Draw(card)
        draw.text((20, 16), title, fill="black")
        card.paste(image, ((680 - image.width) // 2, 48))
        cards.append(card)
    cols = 2
    rows = (len(cards) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 680, rows * 470), "white")
    for index, card in enumerate(cards):
        sheet.paste(card, ((index % cols) * 680, (index // cols) * 470))
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture all public-spec administration surfaces")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts" / "screenshots")
    parser.add_argument("--contact-sheet", type=Path, default=ROOT / "artifacts" / "admin-surfaces-contact-sheet.png")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    configured = os.environ.get("ATL_CHROMIUM_PATH")
    executable = Path(configured) if configured else Path("/usr/bin/chromium")
    captures: list[tuple[str, Path]] = []

    with tempfile.TemporaryDirectory(prefix="atl-surface-capture-") as temp:
        data_dir = Path(temp)
        settings = Settings(
            environment="capture-s4",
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

            for surface, title in SURFACES.items():
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page.expose_function("atlFetch", atl_fetch)
                page.set_content(vendor_html(surface), wait_until="load")
                page.locator("#surface-status").filter(has_text="is ready").wait_for(timeout=20_000)
                output = args.output_dir / f"{surface}-admin-twin.png"
                page.screenshot(path=output, full_page=True)
                captures.append((title, output))
                page.close()
            browser.close()

    contact_sheet(captures, args.contact_sheet)
    print("ADMIN SURFACE CAPTURE: PASS")
    for title, path in captures:
        print(f"- {title}: {path}")
    print(f"- contact sheet: {args.contact_sheet}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
