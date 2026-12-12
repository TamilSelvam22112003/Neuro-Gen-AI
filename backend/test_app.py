import importlib
import sys

import pytest
from fastapi.testclient import TestClient

USER = {"email": "tester@example.com", "password": "test-password-1", "display_name": "Tester"}


def load(monkeypatch, tmp_path, secret):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.sqlite3"))
    monkeypatch.setenv("JWT_SECRET", secret)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    sys.modules.pop("app", None)
    return TestClient(importlib.import_module("app").app)


def test_app_flow(monkeypatch, tmp_path):
    client = load(monkeypatch, tmp_path, "test-secret-" * 4)
    assert client.get("/health").json()["service"] == "neuro-gen-ai-api"
    assert client.get("/api/v1/progress").status_code == 401
    token = client.post("/api/v1/auth/register", json=USER).json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/v1/auth/register", json=USER).status_code == 409
    assert client.post("/api/v1/auth/login", json=USER).status_code == 200
    entry = {"area": "Communication", "rating": 4, "note": "test"}
    assert client.post("/api/v1/progress", json=entry, headers=auth).json()["saved"]
    assert len(client.get("/api/v1/progress", headers=auth).json()["items"]) == 1
    assert "4.0/5" in client.get("/api/v1/progress/report", headers=auth).json()["report"]
    chat = client.post("/api/v1/assistant/chat", json={"message": "hello"}, headers=auth)
    assert "not configured" in chat.json()["answer"]


@pytest.mark.parametrize("attempt", [1, 2])
def test_missing_secret_saves_no_account(monkeypatch, tmp_path, attempt):
    client = load(monkeypatch, tmp_path, "")
    for _ in range(attempt):
        assert client.post("/api/v1/auth/register", json=USER).status_code == 503
