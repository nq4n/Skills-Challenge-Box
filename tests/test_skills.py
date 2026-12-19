"""Task 5: bilingual IT skill content + loader."""

from skills import get_skill, load_skills

EXPECTED_CODES = {
    "logic-sequencing", "block-coding", "typing-digital", "internet-safety",
    "how-computers-work", "python-basics", "web-basics", "intro-databases",
    "database-management", "system-management",
}


def test_ten_skills():
    codes = {s["code"] for s in load_skills()}
    assert codes == EXPECTED_CODES


def test_get_skill():
    assert get_skill("python-basics")["code"] == "python-basics"
    assert get_skill("does-not-exist") is None


def test_each_skill_bilingual():
    for s in load_skills():
        assert s["title"]["en"] and s["title"]["ar"]
        assert s["desc"]["en"] and s["desc"]["ar"]
        assert s["recommended_age"]
        assert s["icon"]
        assert len(s["article"]) >= 1
        for block in s["article"]:
            assert block["type"] in ("heading", "para", "bullets", "ordered")
            if block["type"] in ("bullets", "ordered"):
                assert block["items"]["en"] and block["items"]["ar"]
                assert len(block["items"]["en"]) == len(block["items"]["ar"])
            else:
                assert block["en"] and block["ar"]
