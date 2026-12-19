"""Loader for bilingual IT-skill content (data/skills_content.json)."""

import json
import os

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "skills_content.json")

_cache = None


def load_skills():
    """Return the list of skill dicts (cached)."""
    global _cache
    if _cache is None:
        with open(_PATH, "r", encoding="utf-8") as f:
            _cache = json.load(f)
    return _cache


def get_skill(code):
    for s in load_skills():
        if s["code"] == code:
            return s
    return None
