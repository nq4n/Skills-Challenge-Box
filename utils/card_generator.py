import random
import string
from datetime import datetime


def generate_serial(skill_code, batch_num=1):
    """Generate a unique, unguessable serial for a skill card.

    Format: SCB-XXX-000-RRRRRR
    - SCB: Skills Challenge Box prefix
    - XXX: first 3 letters of the skill code, uppercase
    - 000: batch number (001-999)
    - RRRRRR: 6 random alphanumeric characters (prevents guessing/cloning)
    """
    skill_prefix = skill_code[:3].upper()
    batch = str(batch_num).zfill(3)
    chars = string.ascii_uppercase + string.digits
    random_suffix = "".join(random.choices(chars, k=6))
    return f"SCB-{skill_prefix}-{batch}-{random_suffix}"


def create_card(skill_name, price, currency="OMR", serial=None):
    """Create a new (available) card record."""
    if not serial:
        serial = generate_serial(skill_name)
    return {
        "id": serial,
        "skill_name": skill_name,
        "price": price,
        "currency": currency,
        "status": "available",
        "holder_id": None,
        "created_at": datetime.now().strftime("%Y-%m-%d"),
        "acquired_at": None,
    }


def batch_generate_cards(skill_name, count=5, price=0.0, currency="OMR"):
    """Generate `count` available cards for a skill at the given price."""
    cards = []
    for i in range(count):
        serial = generate_serial(skill_name, i + 1)
        cards.append(create_card(skill_name, price=price, currency=currency, serial=serial))
    return cards
