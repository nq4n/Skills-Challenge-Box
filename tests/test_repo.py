"""Task 1: pluggable Repository / SQLite backend round-trip tests."""


def _student(username="student_1"):
    return {
        "username": username,
        "password": "pw",
        "role": "student",
        "owned_cards": ["SCB-PYT-001-AB12CD"],
        "points": 30,
        "skill_progress": {"python-basics": {"read": True}},
    }


def _card(serial="SCB-PYT-001-AB12CD", skill="python-basics"):
    return {
        "id": serial,
        "skill_name": skill,
        "price": 2.5,
        "currency": "OMR",
        "status": "available",
        "holder_id": None,
        "created_at": "2025-01-01",
        "acquired_at": None,
    }


def test_get_user_none(repo):
    assert repo.get_user("nobody") is None


def test_upsert_and_get_user_roundtrip(repo):
    repo.upsert_user(_student())
    u = repo.get_user("student_1")
    assert u["role"] == "student"
    # JSON fields decode back to Python structures
    assert u["owned_cards"] == ["SCB-PYT-001-AB12CD"]
    assert u["skill_progress"]["python-basics"]["read"] is True
    # id is assigned and get_user_by_id matches
    assert repo.get_user_by_id(u["id"])["username"] == "student_1"


def test_update_user_points(repo):
    repo.upsert_user(_student())
    repo.update_user("student_1", {"points": 50, "owned_cards": ["a", "b"]})
    u = repo.get_user("student_1")
    assert u["points"] == 50
    assert u["owned_cards"] == ["a", "b"]


def test_insert_and_get_card(repo):
    repo.insert_cards([_card()])
    c = repo.get_card("SCB-PYT-001-AB12CD")
    assert c["skill_name"] == "python-basics"
    assert c["status"] == "available"
    assert c["holder_id"] is None
    assert c["price"] == 2.5


def test_update_card_holder(repo):
    repo.insert_cards([_card()])
    repo.update_card("SCB-PYT-001-AB12CD", {"holder_id": 7, "status": "owned"})
    c = repo.get_card("SCB-PYT-001-AB12CD")
    assert c["holder_id"] == 7
    assert c["status"] == "owned"


def test_list_cards_order_newest_first(repo):
    repo.insert_cards([
        _card(serial="SCB-PYT-001-OLD000", skill="python-basics"),
        _card(serial="SCB-WEB-001-NEW000", skill="web-basics"),
    ])
    # make the second card newer
    repo.update_card("SCB-WEB-001-NEW000", {"created_at": "2025-06-01"})
    repo.update_card("SCB-PYT-001-OLD000", {"created_at": "2025-01-01"})
    cards = repo.list_cards()
    assert [c["id"] for c in cards][0] == "SCB-WEB-001-NEW000"
