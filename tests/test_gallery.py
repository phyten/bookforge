import json
import re

from bookforge.gallery import build_gallery, gallery_file


def _extract_theme_count(html: str) -> int:
    m = re.search(r"var THEMES=(\[.*?\]);\n", html, re.S)
    assert m, "THEMES payload not found"
    return len(json.loads(m.group(1)))


def test_gallery_contains_all_400():
    html = build_gallery()
    assert _extract_theme_count(html) == 400
    assert "テーマギャラリー" in html


def test_gallery_prefiltered_by_mood():
    html = build_gallery(mood="tech")
    assert _extract_theme_count(html) == 50


def test_gallery_prefiltered_combo():
    html = build_gallery(mood="noir", typo="mono")
    assert _extract_theme_count(html) == 10


def test_gallery_file_written(tmp_path):
    out = tmp_path / "g.html"
    path = gallery_file(str(out), mood="warm")
    assert out.exists() and path == str(out)
    assert _extract_theme_count(out.read_text(encoding="utf-8")) == 50
