from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app, runner  # noqa: E402
from app.model import OfflineRuleModel  # noqa: E402


def main() -> None:
    output = ROOT / "docs" / "evidence" / "offline-run.json"
    with tempfile.TemporaryDirectory() as directory:
        runner.model = OfflineRuleModel()
        runner.audit.path = Path(directory) / "audit.jsonl"
        client = TestClient(app)

        health_response = client.get("/api/health")
        health_response.raise_for_status()
        triage_response = client.post("/api/agent/triage", json={
            "case_id": "FNOL-2026-002",
            "query": "请核对材料，冲突版本不要自动选边。",
        })
        triage_response.raise_for_status()
        triage = triage_response.json()["data"]
        run = triage["run"]
        assert run["mode"] == "offline_rules"
        assert run["is_real_model_call"] is False
        assert run["next_action"] == "human_review"
        assert any(event["event_type"] == "tool_called" for event in triage["trace"])

        confirmation_response = client.post("/api/confirmations", json={
            "run_id": run["run_id"],
            "approved": False,
            "reviewer": "离线验收脚本",
            "note": "合成案件冲突需人工复核，不执行任何外部写入。",
        })
        confirmation_response.raise_for_status()
        replay_response = client.post(f"/api/runs/{run['run_id']}/replay")
        replay_response.raise_for_status()
        replay = replay_response.json()["data"]
        assert replay["integrity_ok"] is True

        evidence = {
            "evidence_type": "offline_end_to_end_not_real_model",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "assertions": {
                "tool_call_observed": True,
                "conflict_routed_to_human": True,
                "confirmation_recorded_without_external_write": True,
                "audit_replay_integrity_ok": True,
            },
            "health": health_response.json()["data"],
            "run": run,
            "trace": triage["trace"],
            "confirmation": confirmation_response.json()["data"],
            "replay": replay,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"离线端到端验收通过，证据已保存：{output}")
        print("注意：本记录不是 DeepSeek 或 Ollama 的真实模型调用证据。")


if __name__ == "__main__":
    main()
