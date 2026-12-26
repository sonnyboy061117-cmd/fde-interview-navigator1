"""Real LangGraph state graph with deterministic material-check nodes."""

from __future__ import annotations

from typing import Any, TypedDict

from common import emit_evidence, evaluate_case, network_blocked, synthetic_case
from langgraph.graph import END, START, StateGraph


class ReviewState(TypedDict, total=False):
    case: dict[str, Any]
    result: dict[str, Any]


def check_materials(state: ReviewState) -> ReviewState:
    return {"result": evaluate_case(state["case"])}


def conflict_route(state: ReviewState) -> str:
    return "human_review" if state["result"]["conflicts"] else "finish"


def human_review(state: ReviewState) -> ReviewState:
    return {}


def finish(state: ReviewState) -> ReviewState:
    return {}


def run() -> dict:
    graph = StateGraph(ReviewState)
    graph.add_node("check_materials", check_materials)
    graph.add_node("human_review", human_review)
    graph.add_node("finish", finish)
    graph.add_edge(START, "check_materials")
    graph.add_conditional_edges(
        "check_materials",
        conflict_route,
        {"human_review": "human_review", "finish": "finish"},
    )
    graph.add_edge("human_review", END)
    graph.add_edge("finish", END)
    compiled = graph.compile()
    with network_blocked():
        output = compiled.invoke({"case": synthetic_case()})
    return output["result"]


def main() -> None:
    result = run()
    emit_evidence(
        "LangGraph",
        "langgraph",
        "offline/mock-lab (deterministic nodes; no LLM configured)",
        "StateGraph: START -> check_materials -> conditional human_review -> END",
        result,
        route=result["route"],
    )


if __name__ == "__main__":
    main()
