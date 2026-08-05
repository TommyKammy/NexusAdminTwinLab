from __future__ import annotations

import runpy
from pathlib import Path

import pytest


SCRIPT = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts" / "check_ra_base_image.py")
)
inspected_index_digest = SCRIPT["inspected_index_digest"]
pinned_reference = SCRIPT["pinned_reference"]


def test_ra_monitor_parses_pinned_and_upstream_index_digests():
    digest = "sha256:" + "a" * 64
    assert pinned_reference(f"FROM python:3.13-alpine@{digest}\n") == (
        "python:3.13-alpine",
        digest,
    )
    assert inspected_index_digest(
        "Name: docker.io/library/python:3.13-alpine\n"
        "MediaType: application/vnd.oci.image.index.v1+json\n"
        f"Digest:    {digest}\n"
    ) == digest

    with pytest.raises(ValueError):
        pinned_reference("FROM python:3.13-alpine\n")
    with pytest.raises(ValueError):
        inspected_index_digest("Name: python:3.13-alpine\n")
