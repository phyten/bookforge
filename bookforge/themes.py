"""Tone-and-manner theme engine.

Generates exactly 400 deterministic themes:
    8 moods x 10 palettes x 5 typography presets.

Every theme carries a full set of CSS design tokens (colors + font stacks)
that plug into the page skeleton via CSS custom properties (--bf-*).
Pure stdlib; colors are derived procedurally from per-mood HSL profiles so
the data stays compact and the IDs stay stable across versions.
"""

from __future__ import annotations

import colorsys
from functools import lru_cache
from typing import Dict, List, Optional

# ---------------------------------------------------------------- color math


def _hsl(h: float, s: float, l: float) -> str:
    """h in degrees [0,360), s/l in [0,1] -> #rrggbb."""
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, l, s)
    return "#{:02x}{:02x}{:02x}".format(round(r * 255), round(g * 255), round(b * 255))


def _mix(hex1: str, hex2: str, t: float) -> str:
    """Linear mix of two hex colors, t=0 -> hex1, t=1 -> hex2."""
    a = [int(hex1[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex2[i : i + 2], 16) for i in (1, 3, 5)]
    m = [round(x + (y - x) * t) for x, y in zip(a, b)]
    return "#{:02x}{:02x}{:02x}".format(*m)


def _color_name(hue: float) -> str:
    names = [
        (15, "red"), (40, "orange"), (55, "amber"), (70, "yellow"),
        (95, "lime"), (150, "green"), (180, "teal"), (200, "cyan"),
        (225, "blue"), (255, "indigo"), (285, "violet"), (320, "magenta"),
        (345, "rose"), (360, "red"),
    ]
    h = hue % 360
    for limit, name in names:
        if h < limit:
            return name
    return "red"


# ---------------------------------------------------------------- mood table
# Each mood: JP label, 10 curated hues, HSL profile, paper/ink strategy.

MOODS: Dict[str, dict] = {
    "editorial": {
        "jp": "エディトリアル",
        "desc": "雑誌・書籍の落ち着いた編集トーン。長文でも疲れない",
        "hues": [215, 230, 245, 200, 260, 190, 275, 170, 335, 20],
        "brand_s": 0.52, "brand_l": 0.40, "deep_l": 0.24,
        "accent_shift": 150, "accent_s": 0.55, "accent_l": 0.38,
        "dark": False,
    },
    "tech": {
        "jp": "テック",
        "desc": "SaaS・開発者ドキュメント風。シャープで信頼感のある発色",
        "hues": [225, 240, 255, 210, 195, 270, 180, 285, 300, 165],
        "brand_s": 0.72, "brand_l": 0.47, "deep_l": 0.28,
        "accent_shift": 140, "accent_s": 0.70, "accent_l": 0.40,
        "dark": False,
    },
    "warm": {
        "jp": "ウォーム",
        "desc": "あたたかく親しみやすい。オンボーディング・教育向け",
        "hues": [18, 28, 38, 8, 48, 350, 58, 340, 70, 30],
        "brand_s": 0.68, "brand_l": 0.46, "deep_l": 0.30,
        "accent_shift": 165, "accent_s": 0.45, "accent_l": 0.42,
        "dark": False,
    },
    "luxe": {
        "jp": "ラグジュアリー",
        "desc": "高級感・重厚。提案書・ブランドブック向け",
        "hues": [42, 30, 210, 255, 345, 165, 20, 280, 190, 350],
        "brand_s": 0.48, "brand_l": 0.34, "deep_l": 0.18,
        "accent_shift": 175, "accent_s": 0.38, "accent_l": 0.34,
        "dark": False,
    },
    "playful": {
        "jp": "プレイフル",
        "desc": "明るく元気。イベント・子ども向け・カジュアル資料",
        "hues": [200, 340, 150, 45, 265, 15, 175, 310, 90, 225],
        "brand_s": 0.78, "brand_l": 0.52, "deep_l": 0.32,
        "accent_shift": 120, "accent_s": 0.80, "accent_l": 0.50,
        "dark": False,
    },
    "academic": {
        "jp": "アカデミック",
        "desc": "学術・研究・白書調。禁欲的で正確な印象",
        "hues": [215, 200, 230, 245, 180, 260, 160, 30, 0, 275],
        "brand_s": 0.38, "brand_l": 0.36, "deep_l": 0.22,
        "accent_shift": 155, "accent_s": 0.35, "accent_l": 0.36,
        "dark": False,
    },
    "minimal": {
        "jp": "ミニマル",
        "desc": "モノトーン基調 + 一滴の差し色。情報密度優先",
        "hues": [220, 200, 250, 170, 0, 40, 280, 330, 150, 190],
        "brand_s": 0.30, "brand_l": 0.30, "deep_l": 0.16,
        "accent_shift": 0, "accent_s": 0.65, "accent_l": 0.44,
        "dark": False,
    },
    "noir": {
        "jp": "ノワール",
        "desc": "ダーク紙面。スクリーン閲覧・テック発表資料向け",
        "hues": [225, 250, 190, 280, 160, 330, 200, 45, 300, 175],
        "brand_s": 0.70, "brand_l": 0.62, "deep_l": 0.74,
        "accent_shift": 140, "accent_s": 0.65, "accent_l": 0.58,
        "dark": True,
    },
}

# ---------------------------------------------------------- typography table

_SANS = ('"Hiragino Kaku Gothic ProN","Hiragino Sans","Yu Gothic UI",'
         '"Yu Gothic",-apple-system,"Segoe UI",sans-serif')
_SERIF = ('"Hiragino Mincho ProN","Yu Mincho",YuMincho,"BIZ UDMincho",'
          'Georgia,serif')
_ROUNDED = ('"Hiragino Maru Gothic ProN","Zen Maru Gothic","Yu Gothic UI",'
            'sans-serif')
_MONO = 'ui-monospace,"SF Mono",Menlo,Consolas,"Courier New",monospace'

TYPOGRAPHIES: Dict[str, dict] = {
    "gothic": {
        "jp": "ゴシックモダン",
        "desc": "見出しも本文もゴシック。現代的で汎用",
        "body": _SANS, "head": _SANS, "head_weight": 800, "radius": "6px",
    },
    "mincho": {
        "jp": "明朝エレガント",
        "desc": "本文まで明朝。文芸・フォーマル",
        "body": _SERIF, "head": _SERIF, "head_weight": 700, "radius": "2px",
    },
    "hybrid": {
        "jp": "編集ハイブリッド",
        "desc": "見出し明朝 x 本文ゴシック。雑誌の定番",
        "body": _SANS, "head": _SERIF, "head_weight": 700, "radius": "4px",
    },
    "mono": {
        "jp": "テックモノ",
        "desc": "モノスペース強め。エンジニア向け資料",
        "body": _SANS, "head": _MONO, "head_weight": 700, "radius": "4px",
    },
    "rounded": {
        "jp": "ラウンド親和",
        "desc": "丸ゴシック。やわらかい・入門向け",
        "body": _ROUNDED, "head": _ROUNDED, "head_weight": 800, "radius": "12px",
    },
}

MONO_STACK = _MONO

# ------------------------------------------------------------- theme builder


def _build_colors(mood_key: str, mood: dict, hue: float) -> Dict[str, str]:
    brand = _hsl(hue, mood["brand_s"], mood["brand_l"])
    deep = _hsl(hue, min(mood["brand_s"] + 0.08, 0.95), mood["deep_l"])
    a_hue = hue + mood["accent_shift"]
    accent = _hsl(a_hue, mood["accent_s"], mood["accent_l"])

    if mood["dark"]:
        paper = _hsl(hue, 0.28, 0.10)
        bg = _hsl(hue, 0.24, 0.05)
        ink = _hsl(hue, 0.20, 0.92)
        ink_soft = _hsl(hue, 0.14, 0.78)
        muted = _hsl(hue, 0.10, 0.60)
        line = _hsl(hue, 0.22, 0.24)
        soft = _hsl(hue, 0.24, 0.15)
        brand_soft = _hsl(hue, 0.35, 0.20)
        accent_soft = _hsl(a_hue, 0.35, 0.18)
        code_bg = _hsl(hue, 0.26, 0.16)
        code_ink = _hsl(hue, 0.18, 0.88)
        on_soft = ink
    else:
        paper = "#ffffff"
        bg = _hsl(hue, 0.22, 0.93)
        ink = _hsl(hue, 0.30, 0.13)
        ink_soft = _hsl(hue, 0.16, 0.30)
        muted = _hsl(hue, 0.10, 0.50)
        line = _hsl(hue, 0.16, 0.86)
        soft = _hsl(hue, 0.20, 0.965)
        brand_soft = _mix(brand, "#ffffff", 0.90)
        accent_soft = _mix(accent, "#ffffff", 0.90)
        code_bg = _hsl(hue, 0.38, 0.11)
        code_ink = _hsl(hue, 0.16, 0.90)
        on_soft = ink

    return {
        "ink": ink, "ink_soft": ink_soft, "muted": muted,
        "paper": paper, "bg": bg,
        "brand": brand, "brand_deep": deep, "brand_soft": brand_soft,
        "accent": accent, "accent_soft": accent_soft,
        "line": line, "soft": soft,
        "code_bg": code_bg, "code_ink": code_ink,
        "on_soft": on_soft,
    }


@lru_cache(maxsize=1)
def all_themes() -> List[dict]:
    """Return the full list of 400 themes (cached, deterministic order)."""
    themes: List[dict] = []
    for mood_key, mood in MOODS.items():
        seen: Dict[str, int] = {}
        for idx, hue in enumerate(mood["hues"], start=1):
            cname = _color_name(hue)
            seen[cname] = seen.get(cname, 0) + 1
            slug = f"{cname}{seen[cname]}" if seen[cname] > 1 else cname
            colors = _build_colors(mood_key, mood, hue)
            for typo_key, typo in TYPOGRAPHIES.items():
                themes.append({
                    "id": f"{mood_key}-{slug}-{typo_key}",
                    "name": f"{mood['jp']}・{slug} × {typo['jp']}",
                    "mood": mood_key,
                    "mood_jp": mood["jp"],
                    "palette": slug,
                    "hue": hue,
                    "typo": typo_key,
                    "typo_jp": typo["jp"],
                    "dark": mood["dark"],
                    "colors": colors,
                    "fonts": {
                        "body": typo["body"],
                        "head": typo["head"],
                        "mono": MONO_STACK,
                        "head_weight": typo["head_weight"],
                        "radius": typo["radius"],
                    },
                })
    return themes


def filter_themes(mood: Optional[str] = None, typo: Optional[str] = None,
                  query: Optional[str] = None) -> List[dict]:
    """Filter themes by mood key, typography key, and/or substring query."""
    out = all_themes()
    if mood:
        out = [t for t in out if t["mood"] == mood]
    if typo:
        out = [t for t in out if t["typo"] == typo]
    if query:
        q = query.lower()
        out = [t for t in out if q in t["id"].lower() or q in t["name"].lower()]
    return out


def get_theme(theme_id: str) -> dict:
    """Look up a theme by exact id. Raises KeyError with candidates hint."""
    for t in all_themes():
        if t["id"] == theme_id:
            return t
    near = [t["id"] for t in all_themes() if theme_id.split("-")[0] in t["id"]][:5]
    raise KeyError(f"theme not found: {theme_id!r}. near: {near}")


def theme_css_vars(theme: dict) -> str:
    """Emit the :root custom-property block for a theme."""
    c, f = theme["colors"], theme["fonts"]
    lines = [
        f"  --bf-ink:{c['ink']};",
        f"  --bf-ink-soft:{c['ink_soft']};",
        f"  --bf-muted:{c['muted']};",
        f"  --bf-paper:{c['paper']};",
        f"  --bf-bg:{c['bg']};",
        f"  --bf-brand:{c['brand']};",
        f"  --bf-brand-deep:{c['brand_deep']};",
        f"  --bf-brand-soft:{c['brand_soft']};",
        f"  --bf-accent:{c['accent']};",
        f"  --bf-accent-soft:{c['accent_soft']};",
        f"  --bf-line:{c['line']};",
        f"  --bf-soft:{c['soft']};",
        f"  --bf-code-bg:{c['code_bg']};",
        f"  --bf-code-ink:{c['code_ink']};",
        f"  --bf-on-soft:{c['on_soft']};",
        f"  --bf-font-body:{f['body']};",
        f"  --bf-font-head:{f['head']};",
        f"  --bf-font-mono:{f['mono']};",
        f"  --bf-head-weight:{f['head_weight']};",
        f"  --bf-radius:{f['radius']};",
    ]
    return "\n".join(lines)
