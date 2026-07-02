---
name: book_md
description: "book_make と同じカウンセリングで、出力を Markdown 書籍（単一md or 章別ファイル群）にする。Obsidian/GitHub/pandoc 向け。図は Mermaid、固定ページなし"
---

# book_md — Markdown 出力版

カウンセリングは **book_make と完全共用**（`../book_make/SKILL.md` を読んでそのまま実施）。違いは出力層だけ。

## book_make との差分

| 項目 | book_make (HTML) | book_md |
|---|---|---|
| ページ | 固定ページ・溢れ検査 | なし（流し組み）。ページ数の質問は「読了時間の目安」に読み替え |
| 図 | インライン SVG | **Mermaid**（```mermaid）+ 表。ASCII アートは使わない |
| トンマナ | 400 テーマ CSS | 適用不可。ただし theme 選択は聞き、**frontmatter に記録**して将来の HTML 化に備える |
| 検証 | bookforge check | markdownlint 的観点（見出し階層・リンク切れ）を目視確認 |
| 判型 | paper 選択 | 不要。代わりに「単一ファイル / 章別分割」を聞く |

## カウンセリングの差し替え質問

- 判型の代わりに: **ファイル構成** — 単一 `book.md` / `01-章.md` 分割 + `index.md` / Obsidian vault 配置
- 追加: **配信先** — GitHub README 系 / Obsidian / pandoc で後段変換（→ 見出しレベルや画像記法を合わせる）

## 出力規約

- frontmatter 必須: `title / audience / mode / theme(選んだid) / created`
- 章立ては `##`、節は `###`。H1 はタイトル 1 つだけ
- 図解ファーストは維持: 各章に最低 1 つ Mermaid 図か表
- コードは言語指定付きフェンス。実データで書く（book_make の執筆ルール準拠）
- ファイル末尾に改行（EOF）

## pandoc への橋（用途が印刷なら提案する）

```bash
pandoc book.md -o book.pdf --pdf-engine=lualatex \
  -V documentclass=ltjarticle -V geometry:margin=20mm
```

印刷品質を本気で求められたら「HTML 版（book_make）で作り直す方が仕上がりが良い」と正直に案内する。
