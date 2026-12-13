"""Integration smoke test executed against the PostgreSQL CI service."""
import os
import uuid

import pytest
from fastapi.testclient import TestClient

if not os.getenv("DATABASE_URL", "").startswith(("postgres://", "postgresql://")):
    pytest.skip("PostgreSQL integration test requires DATABASE_URL", allow_module_level=True)

from app import app

def test_postgres_persists_user_progress_and_game_history():
    client = TestClient(app)
    email = f"pg-{uuid.uuid4().hex}@example.test"
    user = {"email": email, "password": "integration-password-123", "display_name": "PG Test"}
    created = client.post("/api/v1/auth/register", json=user)
    assert created.status_code == 200, created.text
    auth = {"Authorization": f"Bearer {created.json()['access_token']}"}

    progress = client.post("/api/v1/progress", headers=auth, json={
        "area": "Learning", "rating": 4, "note": "PostgreSQL integration record"
    })
    assert progress.status_code == 200, progress.text
    assert client.get("/api/v1/progress", headers=auth).json()["items"][0]["area"] == "Learning"

    session = client.post("/api/v1/games/sessions", headers=auth, json={
        "game_id": "memory", "score": 80, "correct": 4, "attempts": 5,
        "duration_seconds": 32, "details": {"difficulty": 2, "input_mode": "touch"}
    })
    assert session.status_code == 200, session.text
    history = client.get("/api/v1/games/sessions", headers=auth)
    assert history.status_code == 200
    assert history.json()["items"][0]["score"] == 80

    task = client.get("/api/v1/games/agent/task", headers=auth)
    assert task.status_code == 200
    assert task.json()["game_id"] in {"memory", "attention", "pattern", "choice"}
