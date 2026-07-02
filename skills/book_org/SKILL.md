---
name: book_org
description: "book_make と同じカウンセリングで、出力を Org-mode 書籍にする。Emacs ユーザー向け。org-export（LaTeX/HTML）前提の構造化、TODO/タグ活用"
---

# book_org — Org-mode 出力版

カウンセリングは **book_make と完全共用**（`../book_make/SKILL.md` を読んでそのまま実施）。出力を Org-mode にする。

## book_make との差分

| 項目 | book_make (HTML) | book_org |
|---|---|---|
| ページ | 固定ページ | なし。org-export に委ねる |
| 図 | インライン SVG | `#+begin_src mermaid` / `#+begin_src dot`（ob-mermaid / graphviz 前提を確認）+ 表 |
| トンマナ | 400 テーマ | LaTeX class / HTML theme 指定に翻訳（下記） |
| 検証 | bookforge check | `org-lint` 観点 + export が通るか |

## カウンセリングの差し替え質問

- 判型の代わりに: **エクスポート先** — LaTeX→PDF / ox-html / そのまま org で読む
- 追加: **Emacs 環境** — ob-mermaid 等の有無（なければ図は表 + 箇条書きに倒す）

## 出力規約

```org
#+TITLE: <タイトル>
#+SUBTITLE: <サブタイトル>
#+AUTHOR: <著者>
#+DATE: <日付>
#+OPTIONS: toc:2 num:t
#+LATEX_CLASS: ltjsarticle        ← 日本語 PDF なら
#+PROPERTY: bookforge-theme <選んだ theme id>
```

- 章は `*`、節は `**`。見出しに絵文字を使わない（LaTeX export 事故防止）
- 図解ファースト維持: 各章に表 or src ブロック図を最低 1 つ
- コード例は `#+begin_src <lang>` で。実データで書く
- targeted/commercial/personal/simple のモード筆致は book_make 準拠

## LaTeX→PDF の橋

```bash
emacs --batch book.org -f org-latex-export-to-pdf
```

lualatex + ltjsarticle が無難。失敗したら `#+LATEX_HEADER:` の追い込みより先に、表を簡素化するほうが早いことが多い。
