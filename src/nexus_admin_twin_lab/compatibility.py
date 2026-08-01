from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml


OFFICIAL_DOMAINS = {
    "developer.okta.com",
    "help.okta.com",
    "api.freshservice.com",
    "support.freshservice.com",
    "learn.microsoft.com",
    "github.com",
    "support.catonetworks.com",
}


@dataclass(slots=True)
class CompatibilityCheck:
    check_id: str
    passed: bool
    actual: Any
    expected: Any


class CompatibilityCatalog:
    """Loads the public specification corpus used as the offline source of truth.

    The catalog deliberately distinguishes public-spec evidence from a live tenant
    verification. A public-spec S4 result means that the implementation contract and
    behavior are corroborated by multiple official public sources; it does not claim
    byte-for-byte equivalence with any particular customer tenant.
    """

    def __init__(self, contract_dir: Path):
        self.contract_dir = contract_dir
        self.register_path = contract_dir / "source-register.yaml"

    def load(self) -> dict[str, Any]:
        data = yaml.safe_load(self.register_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("source register root must be an object")
        return data

    def surface_manifest(self) -> dict[str, Any]:
        data = self.load()
        return {
            "schema": "nexus.admin-twin.compatibility-manifest/v1",
            "mode": data.get("mode", "public-spec"),
            "captured_at": data.get("captured_at"),
            "live_tenant_verified": bool(data.get("live_tenant_verified", False)),
            "target_level": "S4",
            "providers": {
                "okta": {
                    "surface": "/okta-admin",
                    "profile": "/contracts/okta/profiles/public-spec-v1.yaml",
                    "known_gaps": "/compatibility/okta/known-gaps",
                },
                "freshservice": {
                    "surface": "/freshservice",
                    "profile": "/contracts/freshservice/profiles/public-spec-v1.yaml",
                    "known_gaps": "/compatibility/freshservice/known-gaps",
                },
                "microsoft": {
                    "surfaces": ["/m365-admin", "/entra-admin", "/intune-admin", "/purview"],
                    "profile": "/contracts/microsoft/profiles/public-spec-v1.yaml",
                    "known_gaps": "/compatibility/microsoft/known-gaps",
                },
                "cato": {
                    "surface": "/cato",
                    "profile": "/contracts/cato/profiles/public-spec-v1.yaml",
                    "known_gaps": "/compatibility/cato/known-gaps",
                },
            },
        }

    def evaluate_s4(self) -> dict[str, Any]:
        data = self.load()
        sources = data.get("sources", {})
        capabilities = data.get("capabilities", {})
        checks: list[CompatibilityCheck] = []

        checks.append(
            CompatibilityCheck(
                "mode.public-spec",
                data.get("mode") == "public-spec",
                data.get("mode"),
                "public-spec",
            )
        )
        checks.append(
            CompatibilityCheck(
                "live-tenant-not-required",
                data.get("live_tenant_verified") is False,
                data.get("live_tenant_verified"),
                False,
            )
        )

        register_captured_at = data.get("captured_at")
        for source_id, source in sources.items():
            host = urlparse(str(source.get("url", ""))).hostname
            official = source.get("authority") == "official-vendor" and host in OFFICIAL_DOMAINS
            if host == "github.com":
                official = official and str(source.get("url", "")).startswith(
                    "https://github.com/microsoftgraph/"
                )
            checks.extend(
                [
                    CompatibilityCheck(
                        f"source.official:{source_id}",
                        official,
                        {"authority": source.get("authority"), "host": host},
                        "official vendor domain",
                    ),
                    CompatibilityCheck(
                        f"source.captured-at:{source_id}",
                        bool(source.get("captured_at"))
                        and source.get("captured_at") == register_captured_at,
                        source.get("captured_at"),
                        register_captured_at,
                    ),
                    CompatibilityCheck(
                        f"source.supports:{source_id}",
                        bool(source.get("supports")),
                        source.get("supports"),
                        "non-empty",
                    ),
                ]
            )

        for capability_id, capability in capabilities.items():
            refs = capability.get("corroborated_by", [])
            unique_refs = list(dict.fromkeys(refs))
            known = all(ref in sources for ref in unique_refs)
            providers = {
                sources[ref].get("provider") for ref in unique_refs if ref in sources
            }
            target = capability.get("target_level")
            checks.extend(
                [
                    CompatibilityCheck(
                        f"capability.sources-known:{capability_id}", known, known, True
                    ),
                    CompatibilityCheck(
                        f"capability.corroboration:{capability_id}",
                        len(unique_refs) >= 2,
                        len(unique_refs),
                        ">=2 official sources",
                    ),
                    CompatibilityCheck(
                        f"capability.provider-coherent:{capability_id}",
                        len(providers) == 1,
                        sorted(str(item) for item in providers),
                        "one provider",
                    ),
                    CompatibilityCheck(
                        f"capability.target:{capability_id}", target == "S4", target, "S4"
                    ),
                    CompatibilityCheck(
                        f"capability.implementation:{capability_id}",
                        bool(capability.get("implementation")),
                        capability.get("implementation"),
                        "non-empty",
                    ),
                ]
            )

        required_files = [
            self.contract_dir / "okta" / "profiles" / "public-spec-v1.yaml",
            self.contract_dir / "freshservice" / "profiles" / "public-spec-v1.yaml",
            self.contract_dir / "microsoft" / "profiles" / "public-spec-v1.yaml",
            self.contract_dir / "cato" / "profiles" / "public-spec-v1.yaml",
            self.contract_dir / "okta" / "examples" / "event-hook.json",
            self.contract_dir / "freshservice" / "examples" / "ticket.json",
            self.contract_dir / "microsoft" / "examples" / "graph-page.json",
            self.contract_dir / "cato" / "examples" / "account-snapshot.json",
        ]
        for path in required_files:
            checks.append(
                CompatibilityCheck(
                    f"corpus.file:{path.relative_to(self.contract_dir)}",
                    path.is_file(),
                    path.is_file(),
                    True,
                )
            )

        for provider in ("okta", "freshservice", "microsoft", "cato"):
            provider_dir = self.contract_dir / provider
            manifest_path = provider_dir / "corpus-manifest.yaml"
            gap_path = provider_dir / "known-gaps.md"
            checks.extend(
                [
                    CompatibilityCheck(
                        f"corpus.manifest:{provider}",
                        manifest_path.is_file(),
                        manifest_path.is_file(),
                        True,
                    ),
                    CompatibilityCheck(
                        f"corpus.known-gaps:{provider}",
                        gap_path.is_file() and bool(gap_path.read_text(encoding="utf-8").strip()),
                        gap_path.is_file(),
                        True,
                    ),
                ]
            )
            if not manifest_path.is_file():
                continue
            manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
            manifest_source_ids = manifest.get("source_ids", [])
            checks.extend(
                [
                    CompatibilityCheck(
                        f"corpus.manifest-mode:{provider}",
                        manifest.get("mode") == "public-spec",
                        manifest.get("mode"),
                        "public-spec",
                    ),
                    CompatibilityCheck(
                        f"corpus.manifest-level:{provider}",
                        manifest.get("target_level") == "S4",
                        manifest.get("target_level"),
                        "S4",
                    ),
                    CompatibilityCheck(
                        f"corpus.manifest-captured-at:{provider}",
                        manifest.get("captured_at") == register_captured_at,
                        manifest.get("captured_at"),
                        register_captured_at,
                    ),
                    CompatibilityCheck(
                        f"corpus.manifest-live-false:{provider}",
                        manifest.get("live_tenant_verified") is False,
                        manifest.get("live_tenant_verified"),
                        False,
                    ),
                    CompatibilityCheck(
                        f"corpus.manifest-sources:{provider}",
                        bool(manifest_source_ids)
                        and all(source_id in sources for source_id in manifest_source_ids),
                        manifest_source_ids,
                        "non-empty known source IDs",
                    ),
                ]
            )
            profile_path = provider_dir / str(manifest.get("profile", ""))
            declared_gap_path = provider_dir / str(manifest.get("known_gaps", ""))
            checks.extend(
                [
                    CompatibilityCheck(
                        f"corpus.profile:{provider}",
                        profile_path.is_file(),
                        profile_path.is_file(),
                        True,
                    ),
                    CompatibilityCheck(
                        f"corpus.declared-known-gaps:{provider}",
                        declared_gap_path.is_file(),
                        declared_gap_path.is_file(),
                        True,
                    ),
                ]
            )
            for index, artifact in enumerate(manifest.get("artifacts", [])):
                artifact_path = (provider_dir / str(artifact.get("path", ""))).resolve()
                artifact_sources = artifact.get("source_ids", [])
                checks.extend(
                    [
                        CompatibilityCheck(
                            f"corpus.artifact-file:{provider}:{index}",
                            artifact_path.is_file(),
                            str(artifact_path),
                            "existing file",
                        ),
                        CompatibilityCheck(
                            f"corpus.artifact-captured-at:{provider}:{index}",
                            artifact.get("captured_at") == register_captured_at,
                            artifact.get("captured_at"),
                            register_captured_at,
                        ),
                        CompatibilityCheck(
                            f"corpus.artifact-sources:{provider}:{index}",
                            len(set(artifact_sources)) >= 2
                            and all(source_id in sources for source_id in artifact_sources),
                            artifact_sources,
                            ">=2 known official sources",
                        ),
                        CompatibilityCheck(
                            f"corpus.artifact-synthetic-values:{provider}:{index}",
                            artifact.get("synthetic_values") is True,
                            artifact.get("synthetic_values"),
                            True,
                        ),
                    ]
                )

        return {
            "schema": "nexus.admin-twin.s4-evaluation/v1",
            "mode": "public-spec",
            "target_level": "S4",
            "live_tenant_verified": False,
            "passed": all(item.passed for item in checks),
            "source_count": len(sources),
            "capability_count": len(capabilities),
            "checks": [
                {
                    "id": item.check_id,
                    "passed": item.passed,
                    "actual": item.actual,
                    "expected": item.expected,
                }
                for item in checks
            ],
        }
