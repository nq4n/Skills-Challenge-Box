"""Task 6: bilingual quizzes for the 10 IT skills."""

import json
import os

from tests.test_skills import EXPECTED_CODES

_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "questions.json")


def _load():
    with open(_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_quiz_for_every_skill():
    quizzes = _load()
    assert set(quizzes.keys()) == EXPECTED_CODES


def test_quiz_bilingual_and_valid():
    quizzes = _load()
    for code, quiz in quizzes.items():
        assert quiz["name"]["en"] and quiz["name"]["ar"]
        assert quiz["description"]["en"] and quiz["description"]["ar"]
        assert len(quiz["questions"]) >= 4
        for q in quiz["questions"]:
            assert q["question"]["en"] and q["question"]["ar"]
            opts_en, opts_ar = q["options"]["en"], q["options"]["ar"]
            assert len(opts_en) == len(opts_ar) >= 2
            assert 0 <= q["correct"] < len(opts_en)
            assert q["explanation"]["en"] and q["explanation"]["ar"]
