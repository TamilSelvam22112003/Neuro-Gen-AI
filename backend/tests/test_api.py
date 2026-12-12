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
                "email": "caregiver@example.com",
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
                "email": "person@example.com",
                "password": "correct-horse-battery-staple",
                "display_name": "Person",
            },
        )
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "person@example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401


def test_authentication_and_user_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "isolation.sqlite3")
    monkeypatch.setattr(api, "SECRET", "test-only-secret-that-is-at-least-32-bytes")
    api.init_db()

    with TestClient(api.app) as client:
        assert client.get("/api/v1/progress").status_code == 401
        assert client.get(
            "/api/v1/progress",
            headers={"Authorization": "Bearer not.a.valid.token"},
        ).status_code == 401

        tokens = []
        for email in ("first@example.com", "second@example.com"):
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": email,
                    "password": "correct-horse-battery-staple",
                    "display_name": "Caregiver",
                },
            )
            assert response.status_code == 200
            tokens.append(response.json()["access_token"])

        first_headers = {"Authorization": f"Bearer {tokens[0]}"}
        second_headers = {"Authorization": f"Bearer {tokens[1]}"}
        created = client.post(
            "/api/v1/progress",
            headers=first_headers,
            json={"area": "Movement", "rating": 5, "note": "Private entry"},
        )
        assert created.status_code == 200

        first_items = client.get("/api/v1/progress", headers=first_headers).json()["items"]
        second_items = client.get("/api/v1/progress", headers=second_headers).json()["items"]
        assert len(first_items) == 1
        assert first_items[0]["note"] == "Private entry"
        assert second_items == []


def test_progress_rejects_out_of_range_rating(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "validation.sqlite3")
    monkeypatch.setattr(api, "SECRET", "test-only-secret-that-is-at-least-32-bytes")
    api.init_db()

    with TestClient(api.app) as client:
        registration = client.post(
            "/api/v1/auth/register",
            json={
                "email": "rating@example.com",
                "password": "correct-horse-battery-staple",
                "display_name": "Caregiver",
            },
        )
        headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}
        invalid = client.post(
            "/api/v1/progress",
            headers=headers,
            json={"area": "Movement", "rating": 6, "note": ""},
        )
        assert invalid.status_code == 422
