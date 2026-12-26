from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from .schemas import AgentRunResult, ReplayResult, TraceEvent


class AuditNotFound(LookupError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def result_checksum(result: dict[str, Any]) -> str:
    canonical = json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AuditLog:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def append(self, *, run_id: str, event_type: str, detail: dict[str, Any]) -> TraceEvent:
        with self._lock:
            sequence = len(self.events_for(run_id)) + 1
            event = TraceEvent(
                event_id=str(uuid4()),
                run_id=run_id,
                sequence=sequence,
                event_type=event_type,
                created_at=utc_now(),
                detail=detail,
            )
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(event.model_dump_json() + "\n")
            return event

    def events_for(self, run_id: str) -> list[TraceEvent]:
        if not self.path.exists():
            return []
        events: list[TraceEvent] = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                event = TraceEvent.model_validate_json(line)
                if event.run_id == run_id:
                    events.append(event)
        return sorted(events, key=lambda event: event.sequence)

    def require_events(self, run_id: str) -> list[TraceEvent]:
        events = self.events_for(run_id)
        if not events:
            raise AuditNotFound("未找到该运行记录。")
        return events

    def replay(self, run_id: str) -> ReplayResult:
        events = self.require_events(run_id)
        completed = next((event for event in events if event.event_type == "run_completed"), None)
        if completed is None:
            raise AuditNotFound("该运行尚未形成完整结果，不能回放。")
        result_data = completed.detail["result"]
        actual_checksum = result_checksum(result_data)
        confirmation = next((event.detail for event in reversed(events) if event.event_type == "human_confirmation"), None)
        return ReplayResult(
            run_id=run_id,
            integrity_ok=actual_checksum == completed.detail["result_sha256"],
            original_result=AgentRunResult.model_validate(result_data),
            events=events,
            confirmation=confirmation,
        )
