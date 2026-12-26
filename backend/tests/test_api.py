from __future__ import annotations


def test_health_and_cases_use_unified_envelope(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["ok"] is True
    assert health.json()["data"]["real_model_configured"] is False
    cases = client.get("/api/cases").json()["data"]
    assert len(cases) == 3
    assert all(case["data_classification"] == "synthetic_training_data" for case in cases)


def test_triage_confirmation_and_replay_flow(client):
    response = client.post("/api/agent/triage", json={"case_id": "FNOL-2026-003", "query": "请核对材料"})
    assert response.status_code == 200
    data = response.json()["data"]
    run_id = data["run"]["run_id"]
    assert data["run"]["status"] == "awaiting_confirmation"
    assert any(event["event_type"] == "tool_called" for event in data["trace"])

    confirmation = client.post("/api/confirmations", json={
        "run_id": run_id,
        "approved": True,
        "reviewer": "课程测试员",
        "note": "仅确认合成案件交接",
    })
    assert confirmation.status_code == 200
    assert confirmation.json()["data"]["external_write"] is False

    replay = client.post(f"/api/runs/{run_id}/replay")
    assert replay.status_code == 200
    assert replay.json()["data"]["integrity_ok"] is True
    assert replay.json()["data"]["replay_type"] == "read_only_audit_replay"


def test_validation_and_unknown_case_errors_are_consistent(client):
    invalid = client.post("/api/agent/triage", json={"case_id": "FNOL-2026-001", "query": "x"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"

    missing = client.post("/api/agent/triage", json={"case_id": "FNOL-NOT-FOUND", "query": "请核对材料"})
    assert missing.status_code == 404
    assert missing.json()["ok"] is False
    assert missing.json()["error"]["msg"]


def test_repeated_confirmation_is_rejected(client):
    run = client.post("/api/agent/triage", json={"case_id": "FNOL-2026-001", "query": "请核对材料"}).json()["data"]["run"]
    payload = {"run_id": run["run_id"], "approved": False, "reviewer": "课程测试员", "note": "退回复核"}
    assert client.post("/api/confirmations", json=payload).status_code == 200
    repeated = client.post("/api/confirmations", json=payload)
    assert repeated.status_code == 409
    assert repeated.json()["ok"] is False
