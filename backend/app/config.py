from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    model_provider: str
    deepseek_api_key: str | None
    deepseek_base_url: str
    deepseek_model: str
    ollama_base_url: str
    ollama_model: str
    model_timeout_seconds: float
    audit_path: Path
    frontend_dist: Path

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            model_provider=os.getenv("MODEL_PROVIDER", "offline").strip().lower(),
            deepseek_api_key=os.getenv("DEEPSEEK_API_KEY") or None,
            deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/"),
            deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
            model_timeout_seconds=float(os.getenv("MODEL_TIMEOUT_SECONDS", "30")),
            audit_path=Path(os.getenv("AUDIT_PATH", "/tmp/calder-agent-audit.jsonl")),
            frontend_dist=ROOT_DIR / "frontend" / "dist",
        )


settings = Settings.from_env()
