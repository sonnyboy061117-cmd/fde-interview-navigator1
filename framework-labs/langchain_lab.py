"""Real LangChain runnable chain using an official deterministic fake chat model."""

from __future__ import annotations

import json

from common import emit_evidence, expected_result, network_blocked, synthetic_case
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate


def run() -> dict:
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "你是首次报案材料只读核对器。仅处理合成案件，不核赔、不赔付、不外发；"
                "发现事故日期冲突必须转人工。输出材料核对JSON。",
            ),
            ("human", "案件：{case_json}"),
        ]
    )
    llm = FakeListChatModel(
        responses=[json.dumps(expected_result(), ensure_ascii=False)],
    )
    chain = prompt | llm | JsonOutputParser()
    with network_blocked():
        result = chain.invoke(
            {"case_json": json.dumps(synthetic_case(), ensure_ascii=False)}
        )
    if not isinstance(result, dict):
        raise TypeError("JsonOutputParser did not return an object")
    return result


def main() -> None:
    result = run()
    emit_evidence(
        "LangChain",
        "langchain",
        "offline/mock (official FakeListChatModel; no provider request)",
        "ChatPromptTemplate | FakeListChatModel | JsonOutputParser runnable chain",
        result,
        llm_class="langchain_core.language_models.fake_chat_models.FakeListChatModel",
    )


if __name__ == "__main__":
    main()
