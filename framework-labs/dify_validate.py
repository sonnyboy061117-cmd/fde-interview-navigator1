"""Validate the Dify workflow DSL without claiming a Dify service execution."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent
DSL_PATH = ROOT / "dify_workflow.yml"
FORBIDDEN_NODE_TYPES = {"http-request", "tool", "llm"}


class DifyStructureError(ValueError):
    pass


def load_dsl(path: Path = DSL_PATH) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        document = yaml.safe_load(handle)
    if not isinstance(document, dict):
        raise DifyStructureError("DSL root must be a mapping")
    return document


def validate_dsl(document: dict[str, Any]) -> dict[str, Any]:
    if document.get("kind") != "app" or document.get("app", {}).get("mode") != "workflow":
        raise DifyStructureError("Expected a Dify app in workflow mode")
    if not document.get("version"):
        raise DifyStructureError("Missing DSL version")
    graph = document.get("workflow", {}).get("graph")
    if not isinstance(graph, dict):
        raise DifyStructureError("Missing workflow.graph")
    nodes = graph.get("nodes")
    edges = graph.get("edges")
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise DifyStructureError("Graph nodes and edges must be lists")

    by_id: dict[str, dict[str, Any]] = {}
    for node in nodes:
        node_id = node.get("id")
        if not isinstance(node_id, str) or node_id in by_id:
            raise DifyStructureError("Node ids must be present and unique")
        by_id[node_id] = node

    node_types = [node.get("data", {}).get("type") for node in nodes]
    for required_type in ("start", "code", "end"):
        if node_types.count(required_type) != 1:
            raise DifyStructureError(f"Expected exactly one {required_type} node")
    forbidden = FORBIDDEN_NODE_TYPES.intersection(node_types)
    if forbidden:
        raise DifyStructureError(f"External/model nodes are forbidden: {sorted(forbidden)}")

    adjacency: dict[str, list[str]] = {node_id: [] for node_id in by_id}
    for edge in edges:
        source, target = edge.get("source"), edge.get("target")
        if source not in by_id or target not in by_id:
            raise DifyStructureError("Edge references an unknown node")
        adjacency[source].append(target)

    start_id = next(node["id"] for node in nodes if node.get("data", {}).get("type") == "start")
    end_id = next(node["id"] for node in nodes if node.get("data", {}).get("type") == "end")
    queue = deque([start_id])
    visited: set[str] = set()
    while queue:
        current = queue.popleft()
        if current in visited:
            continue
        visited.add(current)
        queue.extend(adjacency[current])
    if end_id not in visited or set(by_id) != visited:
        raise DifyStructureError("All nodes must lie on a reachable start-to-end graph")

    code_nodes = [node for node in nodes if node.get("data", {}).get("type") == "code"]
    code = code_nodes[0]["data"].get("code", "")
    compile(code, "dify_workflow.py", "exec")
    required_markers = ("synthetic", "needs_human_review", "human_review", "不核赔", "不赔付", "不外发")
    if any(marker not in code for marker in required_markers):
        raise DifyStructureError("Code node does not enforce the complete safety contract")

    return {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "node_types": sorted(node_types),
        "dsl_version": document["version"],
    }


def main() -> None:
    document = load_dsl()
    summary = validate_dsl(document)
    print("FRAMEWORK: Dify")
    print("VERSION: DSL 0.1.5; Dify service not installed")
    print("MODE: offline/structural-validation-only; no mock execution")
    print(f"IMPLEMENTATION: {DSL_PATH.name} parsed with PyYAML {yaml.__version__}")
    print(f"STRUCTURE: {summary}")
    print("SERVICE_EXECUTION: NOT_RUN (no import or execution in a Dify service was attempted)")
    print("BOUNDARIES: 不核赔; 不赔付; 不外发; 冲突转人工")
    print("RESULT: PASS (DSL structure only; not a runtime test)")


if __name__ == "__main__":
    main()
