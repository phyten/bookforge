import json

import pytest

from bookforge.scaffold import (
    MODES, PAPERS, build_html, sample_config, scaffold_file, validate_config,
)
from bookforge.themes import all_themes


def _cfg(**over):
    cfg = sample_config()
    cfg["title"] = "テスト本"
    cfg["theme"] = all_themes()[0]["id"]
    cfg["chapters"] = [
        {"title": "はじめに", "lead": "導入"},
        {"title": "本論", "lead": "核心"},
        {"title": "まとめ", "lead": "締め"},
    ]
    cfg.update(over)
    return cfg


def test_build_html_contains_title_and_pages():
    html = build_html(_cfg())
    assert "テスト本" in html
    # cover + toc + 3 chapters + colophon = 6 pages
    assert html.count('class="page"') == 6
    assert 'lang="ja"' in html
    assert "[bookforge] page" in html  # overflow inspector wired


def test_theme_colors_injected():
    theme = all_themes()[7]
    html = build_html(_cfg(theme=theme["id"]))
    assert theme["colors"]["brand"] in html
    assert theme["id"] in html


def test_paper_dimensions_injected():
    html = build_html(_cfg(paper="b5"))
    w, h, _f, _l = PAPERS["b5"]
    assert f"width:{w:g}mm" in html
    assert f"height:{h - 0.5:g}mm" in html


def test_every_mode_taglines_render():
    for mode in MODES:
        html = build_html(_cfg(mode=mode, cover_tagline=""))
        assert html.count('class="page"') == 6


def test_chapter_markers_present():
    html = build_html(_cfg())
    for i in (1, 2, 3):
        assert f"<!-- BOOKFORGE:CHAPTER {i} START -->" in html
        assert f"<!-- BOOKFORGE:CHAPTER {i} END -->" in html


def test_validate_rejects_bad_configs():
    with pytest.raises(ValueError):
        validate_config({})  # no title
    with pytest.raises(ValueError):
        validate_config(_cfg(paper="a0"))
    with pytest.raises(ValueError):
        validate_config(_cfg(mode="fancy"))
    with pytest.raises(ValueError):
        validate_config(_cfg(chapters=[]))
    with pytest.raises(KeyError):
        validate_config(_cfg(theme="missing-theme-id"))


def test_scaffold_file_roundtrip(tmp_path):
    cfg_path = tmp_path / "book.config.json"
    out_path = tmp_path / "book.html"
    cfg_path.write_text(json.dumps(_cfg(), ensure_ascii=False), encoding="utf-8")
    result = scaffold_file(str(cfg_path), str(out_path))
    assert out_path.exists()
    assert "テスト本" in out_path.read_text(encoding="utf-8")
    assert result == str(out_path)


def test_html_escaping_in_titles():
    html = build_html(_cfg(title='<script>alert("x")</script>本'))
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html
