from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import Header, HTTPException, Request, status

from .schemas import PermitRequest, PermitResponse


async def require_mutation_auth(
    request: Request,
    x_lab_api_key: Annotated[str | None, Header()] = None,
) -> None:
    settings = request.app.state.settings
    if settings.auth_mode == "disabled":
        return
    if not x_lab_api_key or not secrets.compare_digest(x_lab_api_key, settings.api_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid lab API key")


class PermitStore:
    """Ephemeral lab permit store.

    Production Nexus remains the authorization authority. This embedded store only
    makes permit-bound execution testable inside the isolated lab.
    """

    def __init__(self) -> None:
        self._permits: dict[str, PermitResponse] = {}

    def issue(self, request: PermitRequest) -> PermitResponse:
        issued = datetime.now(timezone.utc)
        permit = PermitResponse(
            permit_id=f"prm-{uuid4()}",
            environment=request.environment,
            provider=request.provider,
            operation=request.operation,
            target_ids=request.target_ids,
            max_attempts=request.max_attempts,
            scenario_run_id=request.scenario_run_id,
            issued_at=issued,
            expires_at=issued + timedelta(seconds=request.expires_in_seconds),
        )
        self._permits[permit.permit_id] = permit
        return permit

    def validate(
        self,
        permit_id: str,
        provider: str,
        operation: str,
        target_id: str | None = None,
        scenario_run_id: str | None = None,
    ) -> PermitResponse:
        permit = self._permits.get(permit_id)
        if not permit:
            raise HTTPException(status_code=403, detail="permit not found")
        if permit.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=403, detail="permit expired")
        if permit.environment != "lab" or permit.provider != provider or permit.operation != operation:
            raise HTTPException(status_code=403, detail="permit scope mismatch")
        if target_id and permit.target_ids and target_id not in permit.target_ids:
            raise HTTPException(status_code=403, detail="permit target mismatch")
        if scenario_run_id and permit.scenario_run_id != scenario_run_id:
            raise HTTPException(status_code=403, detail="permit scenario mismatch")
        return permit
