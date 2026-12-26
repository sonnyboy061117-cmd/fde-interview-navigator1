from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.agent import AgentRunner  # noqa: E402
from app.audit import AuditLog  # noqa: E402
from app.config import settings  # noqa: E402
from app.model import create_model  # noqa: E402


def main() -> None:
    if settings.model_provider not in {"deepseek", "ollama"}:
        raise SystemExit("请先在 .env 中设置 MODEL_PROVIDER=deepseek 或 ollama；离线模式不会生成真实模型证据。")

    audit_path = Path(tempfile_path())
    runner = AgentRunner(model=create_model(settings), audit=AuditLog(audit_path))
    outcome = runner.run(case_id="FNOL-2026-001", query="请核对首次报案材料，并列出缺失项和来源依据。")
    run = outcome["run"]
    if run.mode == "degraded_rules" or not run.is_real_model_call:
        raise SystemExit("真实模型运行未完成，未生成成功证据。请查看服务配置、模型工具调用支持和网络状态。")

    evidence = {
        "evidence_type": "real_model_smoke",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "provider": settings.model_provider,
        "run": run.model_dump(mode="json"),
        "trace": [event.model_dump(mode="json") for event in outcome["trace"]],
        "privacy": "仅使用仓库合成案件；未记录 API 密钥或 Authorization 请求头。",
    }
    output = ROOT / "docs" / "evidence" / "real-model-run.json"
    output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"真实模型冒烟运行成功，证据已保存：{output}")


def tempfile_path() -> str:
    import tempfile
    return tempfile.NamedTemporaryFile(prefix="calder-real-model-", suffix=".jsonl", delete=False).name


if __name__ == "__main__":
    main()
