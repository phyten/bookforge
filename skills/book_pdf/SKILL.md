---
name: book_pdf
description: "bookforge 製（または固定ページ設計の）HTML ブックのページ溢れ検査と PDF 書き出し。headless Chrome でoverflow 0 を保証してから印刷品質の PDF を出力する"
---

# book_pdf — 溢れ検査と PDF 化

固定ページ HTML の**品質保証（ページ溢れゼロ）と PDF 納品**だけを行う skill。

```bash
# ハーネス解決（場所非依存・冪等。以降どこからでも python3 -m bookforge が使える）
python3 -c "import bookforge" 2>/dev/null || \
  python3 -m pip install --user -q "git+https://github.com/phyten/bookforge"
```

## Golden Path

1. 検査: `python3 -m bookforge check /path/to/book.html`
2. 溢れがあれば該当ページを修正（削る・分割する。縮小しない）→ 再検査
3. **overflow 0 を確認してから** PDF 化:
   ```bash
   python3 -m bookforge pdf /path/to/book.html --out /path/to/book.pdf
   ```
4. PDF のページ数・サイズを報告して納品

## 仕組み（知っておくと調査が楽）

- skeleton の inline JS が溢れページを `[bookforge] page N overflows by Xpx` と console に出す
- check はそれを headless Chrome の stderr ログから回収している
- つまり **bookforge 製でない HTML でも、同じ console 規約を仕込めば check が使える**

## 修正の目安

| 溢れ量 | 対処 |
|---|---|
| 〜40px | callout や説明文を 1〜2 行削る |
| 〜150px | カードの本文を短文化 / ターミナルブロックの行を減らす |
| それ以上 | ページ分割（章を 2 ページに）を最初から検討 |

## トラブルシュート

- `Chrome/Chromium not found` → `--chrome /path/to/chrome` か `CHROME_BIN` 環境変数
- タイムアウト → 残留 headless Chrome を掃除: `pkill -f "print-to-pdf"` → 再実行
- PDF が真っ白/フォント崩れ → 外部フォント・CDN を参照していないか確認（自己完結が前提）
- `?debug` を URL に付けてブラウザで開くと溢れページに赤フラグが出る
