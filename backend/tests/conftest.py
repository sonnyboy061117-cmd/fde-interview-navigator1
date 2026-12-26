from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import main
from app.model import OfflineRuleModel


@pytest.fixture(autouse=True)
def isolated_runtime(tmp_path, monkeypatch):
    monkeypatch.setattr(main.runner, "model", OfflineRuleModel())
    monkeypatch.setattr(main.runner.audit, "path", tmp_path / "audit.jsonl")


@pytest.fixture
def client():
    return TestClient(main.app)
