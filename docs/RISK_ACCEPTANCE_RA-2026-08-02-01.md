# RA-2026-08-02-01

Status: **APPROVED BY OWNER on 2026-08-02**

Owner statement:

> 修正版Python 3.13イメージ公開時までRA-2026-08-02-01を承認します

## Scope

- `CVE-2026-11940`: crafted tar hardlink/symlink extraction escape
- `CVE-2026-11972`: streaming tar parsing denial of service
- `CVE-2026-15308`: incremental `HTMLParser` denial of service

The findings occur in the shared Python runtime of app and publisher images. Repository code does not import the affected tar or HTML parser paths.

## Approved runtime baseline

- Image tag: `python:3.13-alpine`
- Multi-platform index digest: `sha256:399babc8b49529dabfd9c922f2b5eea81d611e4512e3ed250d75bd2e7683f4b0`
- linux/arm64 manifest digest: `sha256:0515d7a37d0febc8bd7d88b4879b8598f4e1a1aae16307c733fd34f36be18f15`
- Runtime version: Python `3.13.14`
- Last checked: 2026-08-05

The Dockerfile pins the index digest so an unrelated rebuild cannot silently change the accepted runtime.

## Compensating controls

- No tar archive or HTML parsing workload is exposed
- Localhost-only ingress and blocked runtime egress
- Non-root containers
- Synthetic S4 data only
- No production credentials or tenant data

## Expiration and action

This acceptance expires when a fixed stable Python 3.13 image is published. At that point, rebuild app and publisher and repeat Grype, pip-audit, pytest, and the container browser gate.

The repository owner／project maintainer is accountable for this check. GitHub Actions runs
`.github/workflows/ra-base-image-monitor.yml` every Monday at 00:17 UTC and can also be run
manually before each release or UAT security checkpoint. It executes:

```bash
python scripts/check_ra_base_image.py
```

An unchanged digest is `PASS`. Any upstream digest change is `REVIEW_REQUIRED` and fails the
scheduled workflow so the repository owner is notified. First confirm whether the stable 3.13
runtime fixes the three scoped CVEs. Update the Dockerfile digest only together with recorded
Grype, pip-audit, pytest, and container-browser evidence. A fixed stable image immediately
expires this acceptance.
