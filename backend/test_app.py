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


def test_google_sign_in(monkeypatch, tmp_path):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "web-client-id")
    client = load(monkeypatch, tmp_path, "test-secret-" * 4)
    module = sys.modules["app"]
    claims = {"sub": "123", "email": "g@example.com", "email_verified": True, "name": "G"}
    monkeypatch.setattr(module, "verify_google", lambda raw: claims)
    body = {"id_token": "x" * 40}
    assert client.post("/api/v1/auth/google", json=body).status_code == 200
    assert client.post("/api/v1/auth/google", json=body).status_code == 200
    password_login = {"email": "g@example.com", "password": "anything-at-all"}
    assert client.post("/api/v1/auth/login", json=password_login).status_code == 401
    client.post("/api/v1/auth/register", json=USER)
    claims.update(sub="456", email=USER["email"])
    assert client.post("/api/v1/auth/google", json=body).status_code == 409
    claims.update(email_verified=False)
    assert client.post("/api/v1/auth/google", json=body).status_code == 401


def test_config_and_login_throttle(monkeypatch, tmp_path):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "web-client-id")
    client = load(monkeypatch, tmp_path, "test-secret-" * 4)
    assert client.get("/api/v1/auth/config").json() == {"google_client_id": "web-client-id"}
    wrong = {"email": USER["email"], "password": "wrong-password"}
    codes = [client.post("/api/v1/auth/login", json=wrong).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]


def test_cognitive_game_sessions_are_private_and_task_is_assigned(monkeypatch, tmp_path):
    client = load(monkeypatch, tmp_path, "test-secret-" * 4)
    token_a = client.post("/api/v1/auth/register", json=USER).json()["access_token"]
    user_a = {"Authorization": f"Bearer {token_a}"}
    user_b_body = {**USER, "email": "second@example.com"}
    token_b = client.post("/api/v1/auth/register", json=user_b_body).json()["access_token"]
    user_b = {"Authorization": f"Bearer {token_b}"}

    assert client.get("/api/v1/games/catalog").status_code == 200
    task = client.get("/api/v1/games/task", headers=user_a).json()
    assert task["game_id"] in {"memory", "attention", "pattern", "choice"}

    session = {
        "game_id": "memory", "score": 80, "correct": 4, "attempts": 5,
        "duration_seconds": 45, "details": {"rounds": 5, "input_mode": "touch"},
    }
    saved = client.post("/api/v1/games/sessions", json=session, headers=user_a)
    assert saved.status_code == 200
    assert saved.json()["saved"] is True
    assert len(client.get("/api/v1/games/sessions", headers=user_a).json()["items"]) == 1
    assert client.get("/api/v1/games/sessions", headers=user_b).json()["items"] == []


def test_game_session_validation(monkeypatch, tmp_path):
    client = load(monkeypatch, tmp_path, "test-secret-" * 4)
    token = client.post("/api/v1/auth/register", json=USER).json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}
    invalid_game = {
        "game_id": "unknown", "score": 50, "correct": 1, "attempts": 2,
        "duration_seconds": 10, "details": {},
    }
    assert client.post("/api/v1/games/sessions", json=invalid_game, headers=auth).status_code == 422
    invalid_counts = {
        "game_id": "memory", "score": 50, "correct": 3, "attempts": 2,
        "duration_seconds": 10, "details": {},
    }
    assert client.post("/api/v1/games/sessions", json=invalid_counts, headers=auth).status_code == 422
    assert client.get("/api/v1/games/sessions").status_code == 401


def test_bounded_agent_and_adaptive_difficulty(monkeypatch, tmp_path):
    client = load(monkeypatch, tmp_path, "test-secret-" * 4)
    token = client.post("/api/v1/auth/register", json=USER).json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}

    task = client.get("/api/v1/games/agent/task", headers=auth)
    assert task.status_code == 200
    body = task.json()
    assert body["game_id"] in {"memory", "attention", "pattern", "choice"}
    assert body["title"]
    assert 1 <= body["difficulty"] <= 5
    assert body["source"] == "rules_fallback"

    for score in (90, 90):
        saved = client.post("/api/v1/games/sessions", headers=auth, json={
            "game_id": "memory", "score": score, "correct": 9, "attempts": 10,
            "duration_seconds": 40, "details": {"difficulty": 2},
        })
        assert saved.status_code == 200

    difficulty = client.get("/api/v1/games/difficulty?game_id=memory", headers=auth)
    assert difficulty.status_code == 200
    assert difficulty.json()["difficulty"] == 3
    assert client.get("/api/v1/games/difficulty?game_id=invalid", headers=auth).status_code == 422


def test_email_verification_and_password_reset(monkeypatch, tmp_path):
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_USERNAME", "sender")
    monkeypatch.setenv("SMTP_PASSWORD", "test-secret")
    monkeypatch.setenv("SMTP_FROM", "no-reply@example.test")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://api.example.test")
    client = load(monkeypatch, tmp_path, "test-secret-" * 4)
    import email_auth
    sent = []
    monkeypatch.setattr(email_auth, "_send", lambda to, subject, text_body, html_body: sent.append((to, subject, text_body)))

    registered = client.post("/api/v1/auth/register", json=USER)
    assert registered.status_code == 200
    assert registered.json()["verification_required"] is True
    assert len(sent) == 1
    verify_token = sent[0][2].split("link: ", 1)[1].splitlines()[0].split("token=", 1)[1]
    assert client.post("/api/v1/auth/login", json={"email": USER["email"], "password": USER["password"]}).status_code == 403
    assert client.get("/api/v1/auth/verify-email/confirm", params={"token": verify_token}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": USER["email"], "password": USER["password"]}).status_code == 200

    requested = client.post("/api/v1/auth/password-reset/request", json={"email": USER["email"]})
    assert requested.status_code == 200
    reset_token = sent[-1][2].split("link: ", 1)[1].splitlines()[0].split("token=", 1)[1]
    changed = client.post("/api/v1/auth/password-reset/confirm", json={"token": reset_token, "password": "new-password-123"})
    assert changed.status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": USER["email"], "password": USER["password"]}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": USER["email"], "password": "new-password-123"}).status_code == 200
