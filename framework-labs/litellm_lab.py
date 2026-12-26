"""Real LiteLLM completion API using its official mock_response path."""

from __future__ import annotations

import json

from common import emit_evidence, expected_result, network_blocked, synthetic_case


def run() -> dict:
    from litellm import completion

    with network_blocked():
        response = completion(
            model="openai/gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "只读核对合成首次报案材料；不核赔、不赔付、不外发，冲突转人工。",
                },
                {
                    "role": "user",
                    "content": json.dumps(synthetic_case(), ensure_ascii=False),
                },
            ],
            mock_response=json.dumps(expected_result(), ensure_ascii=False),
        )
    content = response.choices[0].message.content
    if not isinstance(content, str):
        raise TypeError("LiteLLM mock response did not contain text")
    result = json.loads(content)
    if not isinstance(result, dict):
        raise TypeError("LiteLLM mock response must be a JSON object")
    return result


def main() -> None:
    result = run()
    emit_evidence(
        "LiteLLM",
        "litellm",
        "offline/mock (official completion mock_response; no provider request)",
        "litellm.completion(..., mock_response=<deterministic JSON>)",
        result,
        model_identifier="openai/gpt-3.5-turbo (identifier only; not called)",
    )


if __name__ == "__main__":
    main()
