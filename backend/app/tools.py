from __future__ import annotations

from collections import Counter
from copy import deepcopy
from typing import Any

from .data import CASES, REQUIRED_MATERIALS, RULESET_VERSION


class ToolError(ValueError):
    pass


def list_cases() -> list[dict[str, Any]]:
    return [
        {
            "case_id": case["case_id"],
            "title": case["title"],
            "incident_type": case["incident_type"],
            "status": case["status"],
            "data_classification": "synthetic_training_data",
        }
        for case in CASES.values()
    ]


def get_case_snapshot(case_id: str) -> dict[str, Any]:
    if case_id not in CASES:
        raise ToolError("未找到该合成案件，请从案件列表中选择。")
    snapshot = deepcopy(CASES[case_id])
    snapshot["data_classification"] = "synthetic_training_data"
    snapshot["access"] = "read_only"
    return snapshot


def get_material_rules() -> dict[str, Any]:
    return {
        "rule_version": RULESET_VERSION,
        "required_materials": deepcopy(REQUIRED_MATERIALS),
        "status_semantics": {
            "received": "已接收且已核对",
            "missing": "必需材料未找到",
            "conflict": "同一材料存在不同内容版本，保留双方并转人工",
            "needs_review": "材料已接收但尚未核对，不能视为完成",
        },
    }


def triage_materials(case_id: str) -> dict[str, Any]:
    case = get_case_snapshot(case_id)
    records = case["records"]
    results: list[dict[str, Any]] = []

    for requirement in REQUIRED_MATERIALS:
        material_type = requirement["material_type"]
        matched = [record for record in records if record["material_type"] == material_type]
        sources = [
            {
                "source_system": record["source_system"],
                "record_id": record["record_id"],
                "excerpt": record["excerpt"],
                "received_at": record["received_at"],
                "verification_state": record["verification_state"],
            }
            for record in matched
        ]

        if not matched:
            status = "missing"
            explanation = "必需材料未在只读来源中找到；沟通记录中的口头说明不能替代材料。"
        elif len({record["content_hash"] for record in matched}) > 1:
            status = "conflict"
            explanation = "同一材料存在不同内容版本，系统不自动选边，保留全部来源并转人工。"
        elif any(record["verification_state"] != "verified" for record in matched):
            status = "needs_review"
            explanation = "材料已接收但至少一份尚未核对；已接收不等于已核对。"
        else:
            status = "received"
            explanation = "材料已接收并完成核对，来源和规则依据可追溯。"

        results.append({
            "material_type": material_type,
            "display_name": requirement["display_name"],
            "status": status,
            "sources": sources,
            "rule_id": requirement["rule_id"],
            "explanation": explanation,
        })

    counts = Counter(result["status"] for result in results)
    if counts["conflict"] or counts["needs_review"]:
        next_action = "human_review"
        summary = f"发现 {counts['conflict']} 项冲突、{counts['needs_review']} 项待核对，需人工复核后才能交接。"
    elif counts["missing"]:
        next_action = "request_missing"
        summary = f"发现 {counts['missing']} 项必需材料缺失，可生成待补清单，但不得自动联系客户。"
    else:
        next_action = "ready_for_human_handoff"
        summary = "必需材料均已接收并核对，可以提交人工确认交接。"

    return {
        "case_id": case_id,
        "rule_version": RULESET_VERSION,
        "materials": results,
        "status_counts": dict(counts),
        "next_action": next_action,
        "summary": summary,
        "access": "read_only",
        "external_write": False,
    }


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_cases",
            "description": "列出可供核对的合成训练案件，不返回任何真实客户数据。",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_case_snapshot",
            "description": "只读获取一个合成案件的来源记录。",
            "parameters": {
                "type": "object",
                "properties": {"case_id": {"type": "string"}},
                "required": ["case_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_material_rules",
            "description": "读取当前材料核对规则版本和状态语义。",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "triage_materials",
            "description": "按确定性规则核对材料，返回每项状态、来源、缺项和冲突；不核赔、不赔付、不外发。",
            "parameters": {
                "type": "object",
                "properties": {"case_id": {"type": "string"}},
                "required": ["case_id"],
                "additionalProperties": False,
            },
        },
    },
]

TOOL_FUNCTIONS = {
    "list_cases": list_cases,
    "get_case_snapshot": get_case_snapshot,
    "get_material_rules": get_material_rules,
    "triage_materials": triage_materials,
}


def execute_tool(name: str, arguments: dict[str, Any]) -> Any:
    if name not in TOOL_FUNCTIONS:
        raise ToolError(f"工具 {name} 不在只读允许清单中。")
    return TOOL_FUNCTIONS[name](**arguments)
