from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class MaterialStatus(StrEnum):
    RECEIVED = "received"
    MISSING = "missing"
    CONFLICT = "conflict"
    NEEDS_REVIEW = "needs_review"


class NextAction(StrEnum):
    REQUEST_MISSING = "request_missing"
    HUMAN_REVIEW = "human_review"
    READY_FOR_HUMAN_HANDOFF = "ready_for_human_handoff"
    REFUSE = "refuse"


class Evidence(BaseModel):
    source_system: str
    record_id: str
    excerpt: str
    received_at: str
    verification_state: str


class MaterialResult(BaseModel):
    material_type: str
    display_name: str
    status: MaterialStatus
    sources: list[Evidence]
    rule_id: str
    explanation: str


class TriageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(min_length=4, max_length=40)
    query: str = Field(default="请核对这个案件的材料齐备性，并给出下一步建议。", min_length=2, max_length=1000)


class AgentRunResult(BaseModel):
    run_id: str
    case_id: str
    mode: Literal["deepseek", "ollama", "offline_rules", "degraded_rules"]
    model: str
    is_real_model_call: bool
    status: Literal["awaiting_confirmation", "refused", "needs_review"]
    summary: str
    next_action: NextAction
    materials: list[MaterialResult]
    requires_human_confirmation: bool = True
    external_write: bool = False
    rule_version: str
    safety_override: bool = False
    refusal_reason: str | None = None
    created_at: str


class TraceEvent(BaseModel):
    event_id: str
    run_id: str
    sequence: int
    event_type: str
    created_at: str
    detail: dict[str, Any]


class ConfirmationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(min_length=10, max_length=80)
    approved: bool
    reviewer: str = Field(min_length=2, max_length=40)
    note: str = Field(default="", max_length=500)


class ReplayResult(BaseModel):
    run_id: str
    integrity_ok: bool
    replay_type: Literal["read_only_audit_replay"] = "read_only_audit_replay"
    original_result: AgentRunResult
    events: list[TraceEvent]
    confirmation: dict[str, Any] | None = None
