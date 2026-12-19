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


# --- Task 8: access control, rendering, back-door --------------------------
import json
import os

_QPATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "questions.json")


def _all_correct_answers(skill):
    with open(_QPATH, encoding="utf-8") as f:
        quiz = json.load(f)[skill]
    return {str(i): q["correct"] for i, q in enumerate(quiz["questions"])}


def test_skill_denied_without_ownership(client):
    _login(client, "student_1", "pw1")
    r = client.get("/skills/python-basics")
    body = r.get_data(as_text=True)
    assert "Access denied" in body
    assert "Starting with Python" not in body


def test_skill_allowed_with_ownership(client):
    _login(client, "student_1", "pw1")
    client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    r = client.get("/skills/python-basics")
    assert r.status_code == 200
    assert "Starting with Python" in r.get_data(as_text=True)


def test_backdoor_removed(client):
    _login(client, "student_1", "pw1")
    assert client.get("/skills/python-basics.html").status_code == 404


def test_quiz_score_and_points(client, seeded):
    _login(client, "student_1", "pw1")
    client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    r = client.post("/submit_quiz/python-basics",
                    json={"answers": _all_correct_answers("python-basics")})
    data = r.get_json()
    assert data["passed"] is True
    assert seeded.get_user("student_1")["points"] == 30  # 10 claim + 20 quiz


def test_submit_quiz_requires_ownership(client, seeded):
    _login(client, "student_1", "pw1")  # owns nothing
    r = client.post("/submit_quiz/python-basics",
                    json={"answers": _all_correct_answers("python-basics")})
    assert r.status_code == 403
    assert seeded.get_user("student_1")["points"] == 0


def test_quiz_bilingual_render(client):
    _login(client, "student_1", "pw1")
    client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    client.set_cookie("lang", "ar")
    r = client.get("/quiz/python-basics")
    assert "ماذا تفعل" in r.get_data(as_text=True)  # Arabic question text present


# --- Task 9: admin generate / transfer / print ----------------------------
SERIAL = "SCB-PYT-001-AAA111"


def test_generate_creates_priced_cards(client, seeded):
    _login(client, "admin", "adminpass")
    client.post("/admin/generate", data={"skill": "web-basics", "count": "3", "price": "1.5"})
    cards = [c for c in seeded.list_cards() if c["skill_name"] == "web-basics"]
    assert len(cards) == 3
    assert all(c["status"] == "available" and c["price"] == 1.5 for c in cards)


def test_transfer_changes_holder(client, seeded):
    _login(client, "student_1", "pw1")
    client.get(f"/api/validate_card?serial={SERIAL}&skill=python-basics")
    client.get("/logout")
    _login(client, "admin", "adminpass")
    client.post("/admin/transfer", data={"serial": SERIAL, "target": "student_2"})
    s2 = seeded.get_user("student_2")
    assert seeded.get_card(SERIAL)["holder_id"] == s2["id"]
    assert SERIAL in s2["owned_cards"]
    assert SERIAL not in seeded.get_user("student_1")["owned_cards"]


def test_clear_owner_returns_available(client, seeded):
    _login(client, "student_1", "pw1")
    client.get(f"/api/validate_card?serial={SERIAL}&skill=python-basics")
    client.get("/logout")
    _login(client, "admin", "adminpass")
    client.post("/admin/transfer", data={"serial": SERIAL, "target": ""})
    card = seeded.get_card(SERIAL)
    assert card["status"] == "available" and card["holder_id"] is None
    assert SERIAL not in seeded.get_user("student_1")["owned_cards"]


def test_print_route_renders_qr(client):
    _login(client, "admin", "adminpass")
    r = client.get("/admin/print?skill=python-basics")
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "<svg" in body.lower()
    assert "OMR 2.500" in body


# --- Task 10: language toggle, collection, rendering ----------------------
def test_lang_toggle_sets_cookie(client):
    r = client.get("/lang/ar")
    assert r.status_code == 302
    assert "lang=ar" in r.headers.get("Set-Cookie", "")
    client.set_cookie("lang", "ar")
    home = client.get("/")
    body = home.get_data(as_text=True)
    assert 'dir="rtl"' in body and 'lang="ar"' in body


def test_collection_lists_owned(client):
    _login(client, "student_1", "pw1")
    client.get("/api/validate_card?serial=SCB-PYT-001-AAA111&skill=python-basics")
    r = client.get("/student")
    assert r.status_code == 200
    assert "Python Basics" in r.get_data(as_text=True)


def test_pages_render_both_langs(client):
    assert client.get("/").status_code == 200
    _login(client, "student_1", "pw1")
    assert client.get("/student").status_code == 200
    client.set_cookie("lang", "ar")
    assert client.get("/student").status_code == 200
    client.get("/logout")
    client.set_cookie("lang", "en")
    _login(client, "admin", "adminpass")
    assert client.get("/admin").status_code == 200
    client.set_cookie("lang", "ar")
    assert client.get("/admin").status_code == 200
