from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from .config import Settings


class ModelError(RuntimeError):
    pass


@dataclass
class ToolInvocation:
    call_id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ModelReply:
    assistant_message: dict[str, Any]
    content: str | None
    tool_calls: list[ToolInvocation]
    request_id: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)


class ChatModel(Protocol):
    name: str
    mode: str
    is_real_model: bool

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ModelReply:
        ...


class OpenAICompatibleModel:
    def __init__(self, *, name: str, mode: str, base_url: str, api_key: str | None, timeout: float, client: httpx.Client | None = None):
        self.name = name
        self.mode = mode
        self.is_real_model = True
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._client = client or httpx.Client(timeout=timeout)

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ModelReply:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.name,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0,
            "stream": False,
        }
        try:
            response = self._client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            response.raise_for_status()
            body = response.json()
            message = body["choices"][0]["message"]
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise ModelError("模型服务未返回有效的 OpenAI 兼容响应。") from exc

        invocations: list[ToolInvocation] = []
        for call in message.get("tool_calls") or []:
            try:
                arguments = json.loads(call["function"].get("arguments") or "{}")
                if not isinstance(arguments, dict):
                    raise ValueError("tool arguments must be an object")
                invocations.append(ToolInvocation(
                    call_id=call["id"],
                    name=call["function"]["name"],
                    arguments=arguments,
                ))
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ModelError("模型返回了无法解析的工具调用。") from exc

        return ModelReply(
            assistant_message=message,
            content=message.get("content"),
            tool_calls=invocations,
            request_id=body.get("id"),
            usage=body.get("usage") or {},
        )


class OfflineRuleModel:
    """离线验收夹具：只模拟工具选择协议，输出始终标注为非真实模型。"""

    name = "offline-rules-v1"
    mode = "offline_rules"
    is_real_model = False

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ModelReply:
        if messages[-1]["role"] == "tool":
            tool_message = messages[-1]
            triage = json.loads(tool_message["content"])
            content = json.dumps({
                "summary": triage["summary"],
                "next_action": triage["next_action"],
            }, ensure_ascii=False)
            return ModelReply(
                assistant_message={"role": "assistant", "content": content},
                content=content,
                tool_calls=[],
                request_id="offline-fixture",
            )

        try:
            request = json.loads(messages[-1]["content"])
            case_id = request["case_id"]
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            raise ModelError("离线夹具无法解析案件输入。") from exc
        call = {
            "id": "offline-call-triage",
            "type": "function",
            "function": {
                "name": "triage_materials",
                "arguments": json.dumps({"case_id": case_id}, ensure_ascii=False),
            },
        }
        return ModelReply(
            assistant_message={"role": "assistant", "content": None, "tool_calls": [call]},
            content=None,
            tool_calls=[ToolInvocation("offline-call-triage", "triage_materials", {"case_id": case_id})],
            request_id="offline-fixture",
        )


def create_model(settings: Settings) -> ChatModel:
    if settings.model_provider == "offline":
        return OfflineRuleModel()
    if settings.model_provider == "deepseek":
        if not settings.deepseek_api_key:
            raise RuntimeError("MODEL_PROVIDER=deepseek 时必须通过环境变量 DEEPSEEK_API_KEY 提供密钥。")
        return OpenAICompatibleModel(
            name=settings.deepseek_model,
            mode="deepseek",
            base_url=settings.deepseek_base_url,
            api_key=settings.deepseek_api_key,
            timeout=settings.model_timeout_seconds,
        )
    if settings.model_provider == "ollama":
        return OpenAICompatibleModel(
            name=settings.ollama_model,
            mode="ollama",
            base_url=settings.ollama_base_url,
            api_key=None,
            timeout=settings.model_timeout_seconds,
        )
    raise RuntimeError("MODEL_PROVIDER 仅支持 offline、deepseek 或 ollama。")
