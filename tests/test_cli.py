import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def run_cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "bookforge", *args],
        capture_output=True, text=True, cwd=cwd or REPO)


def test_moods_lists_8():
    r = run_cli("moods")
    assert r.returncode == 0
    assert len([l for l in r.stdout.splitlines() if l.strip()]) == 8


def test_themes_filter_tech():
    r = run_cli("themes", "--mood", "tech", "--limit", "999")
    assert r.returncode == 0
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    assert len(lines) == 50
    assert all(l.startswith("tech-") for l in lines)


def test_show_theme():
    first = run_cli("themes", "--limit", "1").stdout.split()[0]
    r = run_cli("show", first)
    assert r.returncode == 0
    assert "--bf-brand" in r.stdout


def test_init_config_then_scaffold(tmp_path):
    cfg = tmp_path / "book.config.json"
    out = tmp_path / "book.html"
    r1 = run_cli("init-config", "--out", str(cfg))
    assert r1.returncode == 0 and cfg.exists()

    data = json.loads(cfg.read_text(encoding="utf-8"))
    data["title"] = "CLI経由の本"
    cfg.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    r2 = run_cli("scaffold", "--config", str(cfg), "--out", str(out))
    assert r2.returncode == 0 and out.exists()
    assert "CLI経由の本" in out.read_text(encoding="utf-8")


def test_gallery_cli(tmp_path):
    out = tmp_path / "g.html"
    r = run_cli("gallery", "--mood", "luxe", "--out", str(out))
    assert r.returncode == 0 and out.exists()


def test_img_status_empty_ok():
    r = run_cli("img-status", "definitely-not-a-job")
    assert r.returncode == 0
