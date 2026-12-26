from __future__ import annotations

import json

import httpx

from app.model import OpenAICompatibleModel


def test_openai_compatible_model_sends_tools_and_parses_tool_call():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["authorization"] = request.headers.get("Authorization")
        seen["payload"] = json.loads(request.content)
        return httpx.Response(200, json={
            "id": "chatcmpl-test",
            "choices": [{"message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "call-1",
                    "type": "function",
                    "function": {"name": "triage_materials", "arguments": '{"case_id":"FNOL-2026-001"}'},
                }],
            }}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 5},
        })

    client = httpx.Client(transport=httpx.MockTransport(handler))
    model = OpenAICompatibleModel(
        name="deepseek-chat",
        mode="deepseek",
        base_url="https://api.deepseek.com",
        api_key="test-only-not-a-real-key",
        timeout=1,
        client=client,
    )
    reply = model.chat([{"role": "user", "content": "test"}], [])

    assert seen["url"] == "https://api.deepseek.com/chat/completions"
    assert seen["authorization"] == "Bearer test-only-not-a-real-key"
    assert seen["payload"]["tool_choice"] == "auto"
    assert reply.request_id == "chatcmpl-test"
    assert reply.tool_calls[0].arguments["case_id"] == "FNOL-2026-001"
    assert reply.usage["prompt_tokens"] == 20
