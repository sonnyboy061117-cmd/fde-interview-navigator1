from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .agent import AgentRunner, ConfirmationError
from .audit import AuditLog, AuditNotFound
from .config import settings
from .data import RULESET_VERSION
from .model import create_model
from .schemas import ConfirmationRequest, TriageRequest
from .tools import ToolError, get_material_rules, list_cases

app = FastAPI(
    title="卡尔德保险首次报案材料核对智能体",
    version="2.0.0",
    description="合成数据、只读工具、模型编排、人工确认与审计回放。",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
runner = AgentRunner(model=create_model(settings), audit=AuditLog(settings.audit_path))


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data, "error": None}


@app.exception_handler(HTTPException)
def http_error_handler(_: Request, exc: HTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "请求未完成。"
    return JSONResponse(status_code=exc.status_code, content={"ok": False, "data": None, "error": {"code": "HTTP_ERROR", "msg": message}})


@app.exception_handler(RequestValidationError)
def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    location = ".".join(str(part) for part in first.get("loc", []))
    message = f"输入校验失败：{location} {first.get('msg', '')}".strip()
    return JSONResponse(status_code=422, content={"ok": False, "data": None, "error": {"code": "VALIDATION_ERROR", "msg": message}})


@app.get("/api/health")
def health() -> dict[str, Any]:
    return ok({
        "service": "calder-fnol-agent",
        "version": app.version,
        "model_provider": runner.model.mode,
        "model": runner.model.name,
        "real_model_configured": runner.model.is_real_model,
        "rule_version": RULESET_VERSION,
        "data_classification": "synthetic_training_data",
        "read_only": True,
    })


@app.get("/api/cases")
def cases() -> dict[str, Any]:
    return ok(list_cases())


@app.get("/api/rules")
def rules() -> dict[str, Any]:
    return ok(get_material_rules())


@app.post("/api/agent/triage")
def triage(request: TriageRequest) -> dict[str, Any]:
    try:
        result = runner.run(case_id=request.case_id, query=request.query)
    except ToolError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ok({
        "run": result["run"].model_dump(mode="json"),
        "trace": [event.model_dump(mode="json") for event in result["trace"]],
    })


@app.get("/api/runs/{run_id}")
def run_trace(run_id: str) -> dict[str, Any]:
    try:
        events = runner.audit.require_events(run_id)
    except AuditNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ok([event.model_dump(mode="json") for event in events])


@app.post("/api/runs/{run_id}/replay")
def replay(run_id: str) -> dict[str, Any]:
    try:
        result = runner.audit.replay(run_id)
    except AuditNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ok(result.model_dump(mode="json"))


@app.post("/api/confirmations")
def confirm(request: ConfirmationRequest) -> dict[str, Any]:
    try:
        result = runner.confirm(request)
    except AuditNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConfirmationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return ok(result)


if settings.frontend_dist.exists():
    app.mount("/", StaticFiles(directory=settings.frontend_dist, html=True), name="frontend")
else:
    @app.get("/")
    def root() -> dict[str, Any]:
        return ok({"message": "后端已启动；前端开发服务请运行 npm run dev。", "docs": "/docs"})
