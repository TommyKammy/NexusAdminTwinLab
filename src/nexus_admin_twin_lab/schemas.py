from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class FaultCreate(BaseModel):
    provider: str
    operation: str
    effect: Literal["http_error", "timeout", "delay", "response_lost", "invalid_json"]
    phase: Literal["before", "after"] = "before"
    status_code: int | None = None
    retry_after_seconds: float | None = None
    delay_ms: int = Field(default=0, ge=0, le=300_000)
    page_number: int | None = Field(default=None, ge=1)
    remaining_triggers: int = Field(default=1, ge=1, le=10_000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class WorkflowRunRequest(BaseModel):
    triggered_by: str = "manual"


class ScenarioActivationRequest(BaseModel):
    confirmation: Literal["reset-synthetic-state"]
    expected_current_scenario: str | None


class TicketCreate(BaseModel):
    subject: str
    description: str = ""
    priority: str = "medium"
    status: str = "open"
    dedupe_key: str | None = None
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class TicketUpdate(BaseModel):
    subject: str | None = None
    description: str | None = None
    priority: str | None = None
    status: str | None = None
    custom_fields: dict[str, Any] | None = None


class TicketNoteCreate(BaseModel):
    body: str
    private: bool = True


class PermitRequest(BaseModel):
    environment: Literal["lab"] = "lab"
    provider: str
    operation: str
    target_ids: list[str] = Field(default_factory=list)
    max_attempts: int = Field(default=1, ge=1, le=10)
    expires_in_seconds: int = Field(default=300, ge=1, le=86_400)
    scenario_run_id: str | None = None


class PermitResponse(BaseModel):
    permit_id: str
    environment: str
    provider: str
    operation: str
    target_ids: list[str]
    max_attempts: int
    scenario_run_id: str | None = None
    issued_at: datetime
    expires_at: datetime


class OktaEventHookCreate(BaseModel):
    name: str
    events: dict[str, Any] = Field(default_factory=lambda: {"type": "EVENT_TYPE", "items": []})
    channel: dict[str, Any] = Field(
        default_factory=lambda: {
            "type": "HTTP",
            "version": "1.0.0",
            "config": {"uri": "twin://receiver/okta/default", "headers": []},
        }
    )


class OktaEventEmit(BaseModel):
    event_type: str
    entity_id: str | None = None
    event_data: dict[str, Any] = Field(default_factory=dict)
    duplicate_count: int = Field(default=1, ge=1, le=10)


class WebhookResponsePlanUpdate(BaseModel):
    response_plan: list[dict[str, Any]] = Field(default_factory=list)
    default_status_code: int | None = Field(default=None, ge=100, le=599)
    default_delay_ms: int | None = Field(default=None, ge=0, le=120_000)


class WorkflowSimulationRequest(BaseModel):
    event_data: dict[str, Any] = Field(
        default_factory=lambda: {"id": 1001, "subject": "Synthetic ticket", "priority": "high", "status": "open"}
    )


class GraphQLRequest(BaseModel):
    query: str
    variables: dict[str, Any] = Field(default_factory=dict)
    operationName: str | None = None


class PurviewAuditQueryCreate(BaseModel):
    displayName: str = "Synthetic Purview audit search"
    filterStartDateTime: datetime
    filterEndDateTime: datetime
    userPrincipalNameFilters: list[str] = Field(default_factory=list)
    operationFilters: list[str] = Field(default_factory=list)
    recordTypeFilters: list[str] = Field(default_factory=list)
