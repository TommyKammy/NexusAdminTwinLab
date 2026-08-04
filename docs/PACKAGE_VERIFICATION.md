# Release Package Verification

The release consists of a ZIP, an external JSON manifest, and `SHA256SUMS.txt` in `dist/`.

## Verify external hashes

```bash
cd dist
shasum -a 256 -c Nexus_Admin_Twin_Lab_Wave1_S4_v0.5.0-colima-validated-rc1_SHA256SUMS.txt
```

## Verify ZIP contents against the embedded manifest

```bash
tmpdir="$(mktemp -d)"
unzip -q Nexus_Admin_Twin_Lab_Wave1_S4_v0.5.0-colima-validated-rc1.zip -d "$tmpdir"
cd "$tmpdir/Nexus_Admin_Twin_Lab_Wave1_S4_v0.5.0-colima-validated-rc1"
python3 - <<'PY'
import hashlib, json
from pathlib import Path

root = Path('.')
manifest = json.loads((root / 'RELEASE_MANIFEST.json').read_text())
for item in manifest['files']:
    path = root / item['path']
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    assert actual == item['sha256'], item['path']
print(f"MANIFEST VERIFY: PASS ({len(manifest['files'])} files)")
PY
```

The manifest must report `version=0.5.0`, `target_level=S4`, and `live_tenant_verified=false`. Secret-bearing `.env` and `.env.colima` files must not appear in the archive.
