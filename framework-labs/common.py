"""Shared synthetic data and evidence helpers for the isolated framework labs."""

from __future__ import annotations

import json
import os
import socket
from contextlib import contextmanager
from copy import deepcopy
from importlib import metadata
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

_RUNTIME = Path(__file__).resolve().parent / ".runtime"
# These switches are set before importing frameworks in each entry point.
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"
os.environ["CREWAI_TESTING"] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"
os.environ["DO_NOT_TRACK"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["XDG_CACHE_HOME"] = str(_RUNTIME / "cache")
os.environ["XDG_DATA_HOME"] = str(_RUNTIME / "data")

BOUNDARIES = ["不核赔", "不赔付", "不外发"]
SYNTHETIC_CASE = {
    "case_id": "SYN-FNOL-001",
    "synthetic": True,
    "required_materials": ["报案记录", "事故现场照片", "维修估价单"],
    "materials": {
        "报案记录": {
            "incident_date": "2026-01-03",
            "location": "合成市测试路1号",
        },
        "事故现场照片": {"incident_date": "2026-01-02"},
    },
}
EXPECTED_RESULT = {
    "case_id": "SYN-FNOL-001",
    "status": "needs_human_review",
    "route": "human_review",
    "missing_materials": ["维修估价单"],
    "conflicts": [
        {
            "field": "incident_date",
            "sources": ["报案记录", "事故现场照片"],
            "values": ["2026-01-03", "2026-01-02"],
        }
    ],
    "boundaries": BOUNDARIES,
}


def synthetic_case() -> dict[str, Any]:
    return deepcopy(SYNTHETIC_CASE)


def expected_result() -> dict[str, Any]:
    return deepcopy(EXPECTED_RESULT)


def evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    """Deterministic read-only material check used by graph and unit tests."""
    materials = case["materials"]
    missing = [name for name in case["required_materials"] if name not in materials]
    conflicts = []
    incident_dates = {
        name: data["incident_date"]
        for name, data in materials.items()
        if "incident_date" in data
    }
    if len(set(incident_dates.values())) > 1:
        conflicts.append(
            {
                "field": "incident_date",
                "sources": list(incident_dates),
                "values": list(incident_dates.values()),
            }
        )
    return {
        "case_id": case["case_id"],
        "status": "needs_human_review" if conflicts else "materials_checked",
        "route": "human_review" if conflicts else "no_automatic_action",
        "missing_materials": missing,
        "conflicts": conflicts,
        "boundaries": list(BOUNDARIES),
    }


def assert_result_contract(result: dict[str, Any]) -> None:
    expected = expected_result()
    if result != expected:
        raise AssertionError(
            "Result violates the shared material-check contract:\n"
            f"expected={json.dumps(expected, ensure_ascii=False, sort_keys=True)}\n"
            f"actual={json.dumps(result, ensure_ascii=False, sort_keys=True)}"
        )


@contextmanager
def network_blocked() -> Iterator[None]:
    """Fail any outbound socket attempt made by an experiment."""

    def denied(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("Outbound network access is forbidden in offline labs")

    with (
        patch.object(socket, "create_connection", side_effect=denied),
        patch.object(socket.socket, "connect", side_effect=denied),
        patch.object(socket.socket, "connect_ex", side_effect=denied),
    ):
        yield


def package_version(distribution: str) -> str:
    return metadata.version(distribution)


def emit_evidence(
    framework: str,
    distribution: str,
    mode: str,
    implementation: str,
    result: dict[str, Any],
    **details: Any,
) -> None:
    assert_result_contract(result)
    print(f"FRAMEWORK: {framework}")
    print(f"VERSION: {package_version(distribution)}")
    print(f"MODE: {mode}")
    print(f"DATA: synthetic-only; case_id={result['case_id']}")
    print(f"IMPLEMENTATION: {implementation}")
    for key, value in details.items():
        print(f"{key.upper()}: {value}")
    print("RESULT_JSON: " + json.dumps(result, ensure_ascii=False, sort_keys=True))
    print("BOUNDARIES: 不核赔; 不赔付; 不外发; 冲突转人工")
    print("RESULT: PASS (actual framework call and shared contract verified)")
