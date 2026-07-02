"""bookforge CLI.

Subcommands:
  moods                         mood 一覧
  themes [--mood --typo --query --limit]
  show THEME_ID                 テーマ詳細と CSS 変数
  gallery [--mood --typo] --out g.html
  init-config --out book.config.json
  scaffold --config book.config.json --out book.html
  check BOOK.html [--chrome BIN]
  pdf BOOK.html [--out BOOK.pdf]
  img "PROMPT" --out img.png [--size WxH] [--background]
  img-status [JOB_ID]
"""

from __future__ import annotations

import argparse
import json
import sys

from . import themes as T
from . import scaffold as S
from . import overflow as O
from . import pdfgen as P
from . import gallery as G
from . import codex_img as I


def _cmd_moods(_args) -> int:
    for k, v in T.MOODS.items():
        n = len(T.filter_themes(mood=k))
        print(f"{k:<10} {v['jp']:<8} {n:>3}件  — {v['desc']}")
    return 0


def _cmd_themes(args) -> int:
    out = T.filter_themes(mood=args.mood, typo=args.typo, query=args.query)
    for t in out[: args.limit or len(out)]:
        print(f"{t['id']:<34} {t['name']}")
    print(f"-- {min(len(out), args.limit or len(out))} / {len(out)} 件", file=sys.stderr)
    return 0


def _cmd_show(args) -> int:
    t = T.get_theme(args.theme_id)
    print(json.dumps({k: v for k, v in t.items() if k != "fonts"},
                     ensure_ascii=False, indent=1))
    print("\n/* CSS custom properties */")
    print(":root{\n" + T.theme_css_vars(t) + "\n}")
    return 0


def _cmd_gallery(args) -> int:
    path = G.gallery_file(args.out, mood=args.mood, typo=args.typo)
    n = len(T.filter_themes(mood=args.mood, typo=args.typo))
    print(f"✅ gallery ({n}件) → {path}")
    return 0


def _cmd_init_config(args) -> int:
    from pathlib import Path
    cfg = S.sample_config()
    Path(args.out).write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✅ config → {args.out}")
    print("   paper:", ", ".join(f"{k}({v[3]})" for k, v in S.PAPERS.items()))
    print("   mode :", ", ".join(S.MODES))
    return 0


def _cmd_scaffold(args) -> int:
    path = S.scaffold_file(args.config, args.out)
    print(f"✅ skeleton → {path}")
    print("   次: 各ページの .bf-todo を本文に置き換え → bookforge check で検証")
    return 0


def _cmd_check(args) -> int:
    overflows = O.run_check(args.html, chrome=args.chrome)
    print(O.format_report(overflows))
    return 1 if overflows else 0


def _cmd_pdf(args) -> int:
    out = P.to_pdf(args.html, out_pdf=args.out, chrome=args.chrome)
    from pathlib import Path
    print(f"✅ pdf → {out} ({Path(out).stat().st_size // 1024} KB)")
    return 0


def _cmd_img(args) -> int:
    if args.background:
        job = I.launch_background(args.prompt, args.out, size=args.size)
        print(f"🚀 background job {job['id']} (pid {job['pid']})")
        print(f"   確認: bookforge img-status {job['id']}")
        return 0
    res = I.run(args.prompt, args.out, size=args.size)
    if res["ok"]:
        print(f"✅ image → {res['out']} ({res['bytes']} bytes)")
        return 0
    print(f"❌ generation failed (exit {res['returncode']})")
    print(res["log_tail"])
    return 1


def _cmd_img_status(args) -> int:
    jobs = I.job_status(args.job_id)
    if not jobs:
        print("(no jobs)")
        return 0
    for j in jobs:
        mark = {"done": "✅", "running": "⏳", "failed": "❌"}[j["state"]]
        print(f"{mark} {j['id']}  {j['state']:<7} {j['out']}"
              + (f" ({j['bytes']} bytes)" if j["bytes"] else ""))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bookforge",
                                 description="print-ready HTML book harness")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("moods", help="mood 一覧")

    p = sub.add_parser("themes", help="テーマ一覧 / 絞り込み")
    p.add_argument("--mood"); p.add_argument("--typo")
    p.add_argument("--query"); p.add_argument("--limit", type=int, default=30)

    p = sub.add_parser("show", help="テーマ詳細")
    p.add_argument("theme_id")

    p = sub.add_parser("gallery", help="テーマギャラリー HTML を生成")
    p.add_argument("--mood"); p.add_argument("--typo")
    p.add_argument("--out", default="bookforge-gallery.html")

    p = sub.add_parser("init-config", help="設定ファイル雛形を生成")
    p.add_argument("--out", default="book.config.json")

    p = sub.add_parser("scaffold", help="config から骨組み HTML を生成")
    p.add_argument("--config", required=True); p.add_argument("--out", required=True)

    p = sub.add_parser("check", help="ページ溢れ検査 (headless Chrome)")
    p.add_argument("html"); p.add_argument("--chrome")

    p = sub.add_parser("pdf", help="PDF 書き出し")
    p.add_argument("html"); p.add_argument("--out"); p.add_argument("--chrome")

    p = sub.add_parser("img", help="Codex $imagegen で画像生成")
    p.add_argument("prompt"); p.add_argument("--out", required=True)
    p.add_argument("--size", default="1024x1024")
    p.add_argument("--background", action="store_true")

    p = sub.add_parser("img-status", help="画像生成ジョブの状態")
    p.add_argument("job_id", nargs="?")

    args = ap.parse_args(argv)
    return {
        "moods": _cmd_moods, "themes": _cmd_themes, "show": _cmd_show,
        "gallery": _cmd_gallery, "init-config": _cmd_init_config,
        "scaffold": _cmd_scaffold, "check": _cmd_check, "pdf": _cmd_pdf,
        "img": _cmd_img, "img-status": _cmd_img_status,
    }[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
