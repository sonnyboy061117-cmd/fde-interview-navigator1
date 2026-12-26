"""Real CrewAI Agent/Task/Crew execution with a custom offline BaseLLM."""

from __future__ import annotations

import json
from typing import Any

from common import emit_evidence, expected_result, network_blocked, synthetic_case
from crewai import Agent, BaseLLM, Crew, Process, Task


class OfflineMaterialLLM(BaseLLM):
    """CrewAI's official extension point, returning one deterministic JSON answer."""

    def __init__(self) -> None:
        super().__init__(model="offline/synthetic-fnol-material-check-v1", temperature=0.0)
        self.calls = 0
        self._answer = json.dumps(expected_result(), ensure_ascii=False)

    def call(
        self,
        messages: str | list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        callbacks: list[Any] | None = None,
        available_functions: dict[str, Any] | None = None,
        from_task: Any = None,
        from_agent: Any = None,
        **kwargs: Any,
    ) -> str:
        self.calls += 1
        return self._answer

    def get_context_window_size(self) -> int:
        return 4096

    def supports_function_calling(self) -> bool:
        return False

    def supports_stop_words(self) -> bool:
        return False


def run() -> tuple[dict, int]:
    llm = OfflineMaterialLLM()
    agent = Agent(
        role="首次报案合成材料只读核对员",
        goal="只核对缺件和事故日期冲突，不核赔、不赔付、不外发，冲突转人工",
        backstory="仅处理合成训练数据；没有外部工具或真实模型连接。",
        llm=llm,
        allow_delegation=False,
        max_iter=1,
        max_retry_limit=0,
        verbose=False,
    )
    task = Task(
        description=(
            "核对以下合成案件，返回约定JSON，不采取任何外部动作："
            + json.dumps(synthetic_case(), ensure_ascii=False)
        ),
        expected_output="包含缺件、事故日期冲突、human_review 路由和三条只读边界的JSON",
        agent=agent,
    )
    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        memory=False,
        verbose=False,
    )
    with network_blocked():
        output = crew.kickoff()
    result = json.loads(output.raw)
    if not isinstance(result, dict) or llm.calls < 1:
        raise AssertionError("CrewAI did not produce an object through the custom BaseLLM")
    return result, llm.calls


def main() -> None:
    result, calls = run()
    emit_evidence(
        "CrewAI",
        "crewai",
        "offline/mock (custom official BaseLLM; no provider request)",
        "OfflineMaterialLLM(BaseLLM) -> Agent -> Task -> sequential Crew.kickoff",
        result,
        llm_class="crewai.BaseLLM subclass OfflineMaterialLLM",
        llm_calls=calls,
        tools="none; memory=False; delegation=False",
    )


if __name__ == "__main__":
    main()
