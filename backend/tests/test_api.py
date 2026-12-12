import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as api  # noqa: E402


def test_registration_progress_report_and_account_deletion(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "test.sqlite3")
    monkeypatch.setattr(api, "SECRET", "test-only-secret-that-is-at-least-32-bytes")
    api.init_db()

    with TestClient(api.app) as client:
        registration = client.post(
            "/api/v1/auth/register",
            json={
                "email": "caregiver@example.test",
                "password": "correct-horse-battery-staple",
                "display_name": "Caregiver",
            },
        )
        assert registration.status_code == 200
        access_token = registration.json()["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}

        empty = client.get("/api/v1/progress", headers=headers)
        assert empty.status_code == 200
        assert empty.json()["items"] == []

        saved = client.post(
            "/api/v1/progress",
            headers=headers,
            json={"area": "Communication", "rating": 4, "note": "Used a new gesture."},
        )
        assert saved.status_code == 200
        assert saved.json()["saved"] is True

        report = client.get("/api/v1/progress/report", headers=headers)
        assert report.status_code == 200
        assert "1 personal check-ins" in report.json()["report"]
        assert "does not measure clinical improvement" in report.json()["report"]

        deleted = client.delete("/api/v1/account", headers=headers)
        assert deleted.status_code == 200
        assert deleted.json() == {"deleted": True}

        old_session = client.get("/api/v1/progress", headers=headers)
        assert old_session.status_code == 401


def test_login_rejects_incorrect_password(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "login.sqlite3")
    monkeypatch.setattr(api, "SECRET", "test-only-secret-that-is-at-least-32-bytes")
    api.init_db()

    with TestClient(api.app) as client:
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "person@example.test",
                "password": "correct-horse-battery-staple",
                "display_name": "Person",
            },
        )
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "person@example.test", "password": "wrong-password"},
        )
        assert response.status_code == 401
