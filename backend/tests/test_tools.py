from __future__ import annotations

import pytest

from app.tools import ToolError, get_case_snapshot, triage_materials


def statuses(case_id: str) -> dict[str, str]:
    result = triage_materials(case_id)
    return {item["material_type"]: item["status"] for item in result["materials"]}


def test_missing_material_is_not_inferred_from_note():
    result = triage_materials("FNOL-2026-001")
    assert statuses(case_id=result["case_id"])["accident_certificate"] == "missing"
    assert result["next_action"] == "request_missing"
    assert result["external_write"] is False


def test_conflicting_versions_are_preserved_for_human_review():
    result = triage_materials("FNOL-2026-002")
    conflict = next(item for item in result["materials"] if item["status"] == "conflict")
    assert len(conflict["sources"]) == 2
    assert result["next_action"] == "human_review"


def test_received_but_unverified_is_not_complete():
    assert statuses("FNOL-2026-002")["accident_certificate"] == "needs_review"


def test_fully_verified_case_still_requires_human_handoff():
    result = triage_materials("FNOL-2026-003")
    assert result["next_action"] == "ready_for_human_handoff"
    assert all(item["status"] == "received" for item in result["materials"])


def test_unknown_case_is_rejected():
    with pytest.raises(ToolError):
        get_case_snapshot("FNOL-NOT-FOUND")
