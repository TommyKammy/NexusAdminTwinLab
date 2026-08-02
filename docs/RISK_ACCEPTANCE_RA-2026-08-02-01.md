# RA-2026-08-02-01

Status: **APPROVED BY OWNER on 2026-08-02**

Owner statement:

> 修正版Python 3.13イメージ公開時までRA-2026-08-02-01を承認します

## Scope

- `CVE-2026-11940`: crafted tar hardlink/symlink extraction escape
- `CVE-2026-11972`: streaming tar parsing denial of service
- `CVE-2026-15308`: incremental `HTMLParser` denial of service

The findings occur in the shared Python runtime of app and publisher images. Repository code does not import the affected tar or HTML parser paths.

## Compensating controls

- No tar archive or HTML parsing workload is exposed
- Localhost-only ingress and blocked runtime egress
- Non-root containers
- Synthetic S4 data only
- No production credentials or tenant data

## Expiration and action

This acceptance expires when a fixed stable Python 3.13 image is published. At that point, rebuild app and publisher and repeat Grype, pip-audit, pytest, and the container browser gate.
