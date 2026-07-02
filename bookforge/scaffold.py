"""Fixed-page HTML skeleton generator.

Takes a book config (dict / JSON) and emits a complete standalone HTML file:
cover + table of contents + one placeholder page per chapter + colophon.
The agent then replaces each `.bf-todo` placeholder with real content and
verifies the result with `bookforge check`.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import List

from .themes import get_theme, theme_css_vars

# paper id -> (width mm, height mm, base font, jp label)
PAPERS = {
    "a4p":      (210.0, 297.0, "10pt",   "A4 縦"),
    "a4l":      (297.0, 210.0, "10pt",   "A4 横"),
    "b5":       (176.0, 250.0, "9.4pt",  "B5"),
    "a5":       (148.0, 210.0, "9.2pt",  "A5"),
    "letter":   (215.9, 279.4, "10pt",   "Letter"),
    "slide169": (254.0, 142.9, "11.5pt", "16:9 スライド"),
}

MODES = {
    "targeted":   "対象特化 — 特定の読者に向けて最適化",
    "commercial": "商業クオリティ — 配布・販売に耐える仕上げ",
    "personal":   "自分向け — パーソナルな一冊",
    "simple":     "シンプル — 装飾控えめ・情報密度優先",
}

MODE_TAGLINES = {
    "targeted":   "{audience}のための特化版",
    "commercial": "Production Edition",
    "personal":   "Personal Edition",
    "simple":     "Plain Edition",
}


def sample_config() -> dict:
    """Return a fully-commented starter config (also used by `init-config`)."""
    return {
        "title": "タイトル未設定",
        "subtitle": "サブタイトル — 一行で本の価値を言い切る",
        "lang": "ja",
        "audience": "想定読者",
        "mode": "simple",
        "paper": "a4p",
        "theme": "editorial-blue-gothic",
        "footer": "",
        "date": "",
        "series": "BOOKFORGE",
        "cover_tagline": "",
        "meta_chips": [],
        "chapters": [
            {"title": "第1章のタイトル", "lead": "この章で読者が得るもの"},
            {"title": "第2章のタイトル", "lead": "この章で読者が得るもの"},
        ],
    }


def validate_config(cfg: dict) -> dict:
    """Validate + normalize a config dict. Raises ValueError on problems."""
    if not isinstance(cfg, dict):
        raise ValueError("config must be a JSON object")
    if not cfg.get("title"):
        raise ValueError("config.title is required")
    paper = cfg.get("paper", "a4p")
    if paper not in PAPERS:
        raise ValueError(f"unknown paper {paper!r}. choose from {sorted(PAPERS)}")
    mode = cfg.get("mode", "simple")
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}. choose from {sorted(MODES)}")
    chapters = cfg.get("chapters") or []
    if not isinstance(chapters, list) or len(chapters) < 1:
        raise ValueError("config.chapters must contain at least one chapter")
    for i, ch in enumerate(chapters):
        if not isinstance(ch, dict) or not ch.get("title"):
            raise ValueError(f"chapters[{i}] needs a title")
    get_theme(cfg.get("theme", "editorial-blue-gothic"))  # raises KeyError
    out = dict(cfg)
    out["paper"] = paper
    out["mode"] = mode
    out.setdefault("lang", "ja")
    out.setdefault("subtitle", "")
    out.setdefault("audience", "")
    out.setdefault("footer", cfg.get("title", ""))
    out.setdefault("date", "")
    out.setdefault("series", "BOOKFORGE")
    out.setdefault("meta_chips", [])
    out.setdefault("cover_tagline", "")
    return out


def _esc(s: str) -> str:
    return html.escape(str(s), quote=False)


def _cover(cfg: dict, paper_label: str) -> str:
    tagline = cfg["cover_tagline"] or MODE_TAGLINES[cfg["mode"]].format(
        audience=cfg["audience"] or "あなた")
    chips = list(cfg["meta_chips"])
    if not chips:
        chips = [c for c in (cfg["audience"], paper_label, cfg["date"]) if c]
    chips_html = "".join(f'<span class="chip hot">{_esc(c)}</span>' for c in chips)
    return f'''<section class="page" id="p1">
  <div class="cover">
    <div class="cover-band"></div>
    <div class="cover-series">{_esc(cfg["series"])}</div>
    <h1 class="cover-title">{_esc(cfg["title"])}</h1>
    <p class="cover-sub">{_esc(cfg["subtitle"])}</p>
    <div class="cover-meta">{chips_html}<span class="chip">{_esc(tagline)}</span></div>
    <div class="bf-todo" style="margin-top:10mm">
      <b>✍️ 表紙の残作業（このブロックごと置き換える）</b>
      ・「この本でわかること」3点カード（grid3 + card tint）を置く<br>
      ・必要ならエンブレム SVG / book_img で生成したカバー画像を右上に配置<br>
      ・下部に一次情報・検証日などの信頼性メタを書く
    </div>
    <div class="cover-foot">
      <div>{_esc(cfg["date"])}</div>
      <div style="font-weight:800;color:var(--bf-brand-deep)">{_esc(cfg["footer"])}</div>
    </div>
  </div>
</section>'''


def _toc(cfg: dict) -> str:
    items = []
    for i, ch in enumerate(cfg["chapters"], start=1):
        items.append(
            f'''<div class="toc-item"><span class="tn">{i:02d}</span><div>'''
            f'''<div class="tt">{_esc(ch["title"])}</div>'''
            f'''<div class="td">{_esc(ch.get("lead", ""))}</div></div></div>''')
    return f'''<section class="page" id="p2">
  <div class="page-head">
    <span class="ch-chip">CONTENTS</span>
    <span class="ch-title">目次</span>
    <span class="ch-lead">図 → 表 → 本文の順に読めば最短で理解できる</span>
  </div>
  <div class="toc-grid">
    {"".join(items)}
  </div>
  <div class="bf-todo" style="margin-top:5mm">
    <b>✍️ 目次ページの残作業</b>
    ・凡例（コールアウト4種など）や「最短ルート案内」表を必要に応じて追加<br>
    ・不要ならこのブロックは削除して余白のままで良い
  </div>
  <div class="page-foot"><span class="pf-title">{_esc(cfg["footer"])}</span><span class="pf-num">02</span></div>
</section>'''


def _chapter_page(cfg: dict, idx: int, ch: dict, page_no: int) -> str:
    return f'''<section class="page" id="p{page_no}">
  <div class="page-head">
    <span class="ch-chip">CH {idx:02d}</span>
    <span class="ch-title">{_esc(ch["title"])}</span>
    <span class="ch-lead">{_esc(ch.get("lead", ""))}</span>
  </div>
  <!-- BOOKFORGE:CHAPTER {idx} START -->
  <div class="bf-todo">
    <b>✍️ CH{idx:02d}「{_esc(ch["title"])}」の本文をここに書く</b>
    設計原則: 図解ファースト（SVG/表/タイムラインを主役に、本文は補助）。<br>
    使える部品: .fig+svg / .grid2-4+.card / .callout(co-info|ok|warn|danger) /
    .term / table.tb / .steps / .tl / .gauge / .chips<br>
    禁止: 外部CDN・外部フォント（自己完結必須）。<br>
    分量: このページの高さに収まるまで。溢れたらページを分割し、
    <code>bookforge check</code> で overflow ゼロを確認する。
  </div>
  <!-- BOOKFORGE:CHAPTER {idx} END -->
  <div class="page-foot"><span class="pf-title">CH {idx:02d}｜{_esc(ch["title"])}</span><span class="pf-num">{page_no:02d}</span></div>
</section>'''


def _colophon(cfg: dict, page_no: int) -> str:
    return f'''<section class="page" id="p{page_no}">
  <div class="page-head">
    <span class="ch-chip">COLOPHON</span>
    <span class="ch-title">奥付</span>
    <span class="ch-lead"></span>
  </div>
  <div class="bf-todo">
    <b>✍️ 奥付の残作業</b>
    ・一次情報 / 参考資料の一覧<br>
    ・チートシートや意思決定フローを付録にする場合はこの前にページ追加<br>
    ・版数と日付、フィードバック先
  </div>
  <div style="position:absolute;left:15mm;right:15mm;bottom:16mm;border-top:1px solid var(--bf-line);padding-top:3mm;display:flex;justify-content:space-between;font-size:7.8pt;color:var(--bf-muted)">
    <span>{_esc(cfg["title"])} — {_esc(cfg["date"] or "初版")}</span>
    <span>built with bookforge</span>
  </div>
  <div class="page-foot"><span class="pf-title">{_esc(cfg["footer"])}</span><span class="pf-num">{page_no:02d}</span></div>
</section>'''


def build_html(cfg: dict) -> str:
    """Build the complete skeleton HTML string from a config dict."""
    cfg = validate_config(cfg)
    theme = get_theme(cfg["theme"])
    w, h, base_font, paper_label = PAPERS[cfg["paper"]]

    pages: List[str] = [_cover(cfg, paper_label), _toc(cfg)]
    labels: List[str] = ["表紙", "目次"]
    page_no = 3
    for i, ch in enumerate(cfg["chapters"], start=1):
        pages.append(_chapter_page(cfg, i, ch, page_no))
        labels.append(f"{i:02d}")
        page_no += 1
    pages.append(_colophon(cfg, page_no))
    labels.append("奥付")

    tpl = (Path(__file__).parent / "data" / "skeleton.html").read_text(encoding="utf-8")
    out = (tpl
           .replace("{{LANG}}", cfg["lang"])
           .replace("{{TITLE}}", html.escape(cfg["title"]))
           .replace("{{THEME_ID}}", theme["id"])
           .replace("{{PAPER_ID}}", cfg["paper"])
           .replace("{{THEME_VARS}}", theme_css_vars(theme))
           .replace("{{BASE_FONT}}", base_font)
           .replace("{{PAPER_W}}", f"{w:g}")
           .replace("{{PAPER_H}}", f"{h:g}")
           .replace("{{PAGE_H}}", f"{h - 0.5:g}")
           .replace("{{PAGES}}", "\n\n".join(pages))
           .replace("{{NAV_LABELS}}", json.dumps(labels, ensure_ascii=False)))
    return out


def scaffold_file(config_path: str, out_path: str) -> str:
    """Read config JSON, write skeleton HTML. Returns output path."""
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    html_text = build_html(cfg)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_text, encoding="utf-8")
    return str(out)
