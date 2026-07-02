import re

import pytest

from bookforge.themes import (
    MOODS, TYPOGRAPHIES, all_themes, filter_themes, get_theme, theme_css_vars,
)

HEX = re.compile(r"^#[0-9a-f]{6}$")


def test_exactly_400_themes():
    assert len(all_themes()) == 8 * 10 * 5 == 400


def test_ids_unique_and_stable_format():
    ids = [t["id"] for t in all_themes()]
    assert len(ids) == len(set(ids))
    for i in ids:
        mood, _palette, typo = i.split("-", 2)[0], i.split("-")[1], i.split("-")[-1]
        assert mood in MOODS
        assert typo in TYPOGRAPHIES


def test_all_colors_are_valid_hex():
    for t in all_themes():
        for key, val in t["colors"].items():
            assert HEX.match(val), f"{t['id']}.{key} = {val!r}"


def test_filter_by_mood_returns_50():
    for mood in MOODS:
        assert len(filter_themes(mood=mood)) == 50


def test_filter_by_typo_returns_80():
    for typo in TYPOGRAPHIES:
        assert len(filter_themes(typo=typo)) == 80


def test_filter_combined_and_query():
    out = filter_themes(mood="tech", typo="gothic")
    assert len(out) == 10
    assert all(t["mood"] == "tech" and t["typo"] == "gothic" for t in out)
    q = filter_themes(query=out[0]["id"])
    assert q and q[0]["id"] == out[0]["id"]


def test_get_theme_roundtrip_and_missing():
    some = all_themes()[123]
    assert get_theme(some["id"])["id"] == some["id"]
    with pytest.raises(KeyError):
        get_theme("nope-nope-nope")


def test_css_vars_contain_all_tokens():
    css = theme_css_vars(all_themes()[0])
    for token in ("--bf-ink", "--bf-paper", "--bf-brand", "--bf-brand-deep",
                  "--bf-accent", "--bf-line", "--bf-code-bg",
                  "--bf-font-body", "--bf-font-head", "--bf-radius"):
        assert token in css


def test_dark_mood_has_dark_paper():
    noir = filter_themes(mood="noir")[0]
    assert noir["dark"] is True
    # dark paper: all channels < 0x60
    p = noir["colors"]["paper"]
    assert all(int(p[i:i + 2], 16) < 0x60 for i in (1, 3, 5))
