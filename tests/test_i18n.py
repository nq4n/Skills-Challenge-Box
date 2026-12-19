"""Task 4: i18n helpers (AR/EN + RTL)."""

from i18n import STRINGS, dir_for, resolve_lang, t


def test_t_arabic():
    # 'login' is a known UI key; Arabic differs from English and is non-empty.
    assert t("login", "ar") == STRINGS["ar"]["login"]
    assert t("login", "ar") != t("login", "en")


def test_t_fallback_to_key():
    assert t("totally_unknown_key", "ar") == "totally_unknown_key"


def test_t_fallback_to_english():
    # A key present in en but (hypothetically) missing in ar falls back to en.
    STRINGS["en"]["_probe_only_en"] = "Probe"
    try:
        assert t("_probe_only_en", "ar") == "Probe"
    finally:
        del STRINGS["en"]["_probe_only_en"]


def test_dir_for():
    assert dir_for("ar") == "rtl"
    assert dir_for("en") == "ltr"


def test_resolve_lang_default():
    assert resolve_lang(None) == "en"
    assert resolve_lang("fr") == "en"
    assert resolve_lang("ar") == "ar"
