---
name: book_img
description: "書籍の表紙・挿絵を Codex の $imagegen で生成して挿入する。Claude/Fable からは非同期バックグラウンド実行して執筆を継続、Codex 上なら native の $imagegen を直接使う"
---

# book_img — Codex 画像生成の統合

書籍（book_make）に入れる表紙・挿絵・章扉画像を Codex の Image Gen skill で作る。

## 最初に自分がどちらかを判定

| 実行環境 | やり方 |
|---|---|
| **Codex 上で動いている** | ラッパー不要。**native の `$imagegen` を直接使い**、生成 → そのまま HTML に挿入 |
| **Claude / Fable 上で動いている** | 下記ラッパーを**バックグラウンド実行**し、待たずに執筆を継続。完了通知が来たら挿入 |

## Claude からの非同期パターン（推奨フロー）

```bash
# 初回のみ: ハーネス解決（場所非依存・冪等）
python3 -c "import bookforge" 2>/dev/null || \
  python3 -m pip install --user -q "git+https://github.com/phyten/bookforge"

python3 -m bookforge img "和紙質感の抽象背景、藍色基調、文字なし、余白多め" \
  --out /path/to/book-assets/cover.png --size 1536x1024 --background
# → 🚀 background job 20260703-031500-ab12cd (pid xxxxx)

# 執筆を続け、区切りで状態確認:
python3 -m bookforge img-status
# ✅ done なら <img> を .fig 内に挿入して bookforge check を再実行
```

Claude Code なら Bash の run_in_background でラッパーごと裏に回してもよい（完了時に通知が来る）。

## 発火保証ルール（検証済み・破ると発火しない）

1. プロンプトの **1 行目が `$imagegen ` で始まる**（ラッパーが自動で守る）— 構造化ラベル `[TASK]` 等を先頭に置かない
2. **モデル名（gpt-image-* 等）を書かない** — Codex が拒否する
3. `codex exec --full-auto` 経由（ラッパーが担保）。rescue 系 subagent を挟まない
4. プロンプトは簡潔に。**短い英語が最も成功率が高い**。複雑な日本語は 2-3 割失敗を見込み、失敗したら同一プロンプトで 1 回だけリトライ

## 成功判定

- 指定した出力 PNG が存在し **size > 0**（ラッパーの done 判定と同じ）
- 疑わしい場合は `~/.codex/generated_images/<新しい uuid>/ig_*.png` が新規作成されたかで裏取り（過去画像の使い回し検出）

## 書籍への挿入規約

- 保存先は本の隣の `assets/`（例: `book-assets/cover.png`）。ASCII kebab-case
- 挿入は `.fig` 内の `<img src="./book-assets/cover.png">`（相対パス・自己完結維持）
- 挿入後は必ず `python3 -m bookforge check` — 画像はページ高さを食いやすい
- 表紙画像のサイズ目安: A4 縦の全面なら 1536x1024 を横幅フィットで

## 用途別サイズ

| 用途 | サイズ |
|---|---|
| 表紙全面・章扉 | 1536x1024 |
| 挿絵（段組内） | 1024x1024 |
| 横長バナー的挿入 | 1792x1024 |
| 縦長（A4 縦の半面） | 1024x1536 |
