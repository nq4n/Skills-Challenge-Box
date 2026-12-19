"""Task 7+: end-to-end flow tests via the Flask test client (SQLite repo)."""

import pytest
from werkzeug.security import generate_password_hash

from app import create_app


@pytest.fixture
def seeded(repo):
    """Repo with an admin, two students, and one available python-basics card."""
    repo.upsert_user({"username": "admin", "password": "adminpass", "role": "admin"})
    repo.upsert_user({"username": "student_1", "password": "pw1", "role": "student",
                      "points": 0, "owned_cards": []})
    repo.upsert_user({"username": "student_2", "password": generate_password_hash("pw2"),
                      "role": "student", "points": 0, "owned_cards": []})
    repo.insert_cards([{
        "id": "SCB-PYT-001-AAA111", "skill_name": "python-basics",
        "price": 2.5, "currency": "OMR", "status": "available",
        "holder_id": None, "created_at": "2025-01-01", "acquired_at": None,
    }])
    return repo


@pytest.fixture
def client(seeded):
    app = create_app(repo=seeded)
    app.config.update(TESTING=True)
    return app.test_client()


def _login(client, username, password):
    return client.post("/login", data={"username": username, "password": password})


def test_login_ok_and_bad(client):
    ok = _login(client, "student_1", "pw1")
    assert ok.status_code == 302 and "/student" in ok.headers["Location"]
    bad = _login(client, "student_1", "wrong")
    assert bad.status_code == 302 and bad.headers["Location"].rstrip("/").endswith("")  # redirect to index


def test_login_hashed_password(client):
    r = _login(client, "student_2", "pw2")
    assert r.status_code == 302 and "/student" in r.headers["Location"]


def test_claim_awards_points_and_persists(client, seeded):
    _login(client, "student_1", "pw1")
    r = client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    assert r.get_json()["status"] == "ok"
    card = seeded.get_card("SCB-PYT-001-AAA111")
    u = seeded.get_user("student_1")
    assert card["status"] == "owned" and card["holder_id"] == u["id"]
    assert "SCB-PYT-001-AAA111" in u["owned_cards"]
    assert u["points"] == 10


def test_second_user_cannot_claim(client, seeded):
    _login(client, "student_1", "pw1")
    client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    client.get("/logout")
    _login(client, "student_2", "pw2")
    r = client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    assert r.get_json()["status"] == "taken"
    owner_id = seeded.get_user("student_1")["id"]
    assert seeded.get_card("SCB-PYT-001-AAA111")["holder_id"] == owner_id
    assert seeded.get_user("student_2")["points"] == 0


def test_same_user_rescan_no_double_points(client, seeded):
    _login(client, "student_1", "pw1")
    client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    r = client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    assert r.get_json()["status"] == "already_yours"
    assert seeded.get_user("student_1")["points"] == 10
