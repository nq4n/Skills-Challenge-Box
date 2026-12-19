"""Task 2: card serial format + card record fields."""

import re

from utils.card_generator import batch_generate_cards, create_card, generate_serial

SERIAL_RE = re.compile(r"^SCB-[A-Z]{3}-\d{3}-[A-Z0-9]{6}$")


def test_serial_format():
    assert SERIAL_RE.match(generate_serial("python-basics", 1))


def test_serial_unique():
    serials = {generate_serial("python-basics", i) for i in range(50)}
    assert len(serials) == 50


def test_create_card_fields():
    c = create_card("python-basics", price=2.5)
    assert SERIAL_RE.match(c["id"])
    assert c["skill_name"] == "python-basics"
    assert c["price"] == 2.5
    assert c["currency"] == "OMR"
    assert c["status"] == "available"
    assert c["holder_id"] is None
    assert c["acquired_at"] is None
    assert c["created_at"]


def test_batch_generate_cards():
    cards = batch_generate_cards("web-basics", count=4, price=1.0)
    assert len(cards) == 4
    assert all(c["status"] == "available" and c["holder_id"] is None for c in cards)
    assert all(c["price"] == 1.0 and c["skill_name"] == "web-basics" for c in cards)
    assert len({c["id"] for c in cards}) == 4
