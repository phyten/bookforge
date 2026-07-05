---
name: book_make
description: "対話カウンセリングで要件を固め、印刷/PDF対応の固定ページHTML書籍・教科書・冊子を作る。雑なアイデアからでも、ChatGPT Pro等で作り込んだプロット持ち込みでも。誰向け・判型・ページ数・400種トンマナを段階的に選択。図解ファースト"
---

# book_make — カウンセリング型ブック生成

HTML（A4等の固定ページ・印刷/PDF対応）の書籍・教科書・冊子を、**カウンセリング → 骨組み生成 → 執筆 → 溢れ検査 → PDF** の一本道で作る skill。ハーネスは Python パッケージ `bookforge`（標準ライブラリのみ・場所非依存）。

## STEP -1｜ハーネス解決（場所非依存・冪等）

この skill はリポジトリの clone 位置に依存しない。最初に 1 回だけ以下を実行:

```bash
python3 -c "import bookforge" 2>/dev/null || \
  python3 -m pip install --user -q "git+https://github.com/phyten/bookforge"
```

以降、**どのディレクトリからでも** `python3 -m bookforge <subcommand>` が使える。

- pip が使えない環境のフォールバック: `uvx --from git+https://github.com/phyten/bookforge bookforge <subcommand>`（インストール不要・毎回この形で呼ぶ）
- ハーネスの更新: `python3 -m pip install --user -q --upgrade --force-reinstall "git+https://github.com/phyten/bookforge"`
- 開発中の local checkout があるならそれを優先してよい（`pip install -e .`）

## Golden Path（この5手で完成）

1. **入力モード判定** → カウンセリング（下記）で `book.config.json` を確定
2. `python3 -m bookforge scaffold --config book.config.json --out <book>.html`
3. 各ページの `.bf-todo` を本文に置き換えて執筆（執筆ルール参照）
4. `python3 -m bookforge check <book>.html` → **overflow 0 になるまで修正ループ**
5. 必要なら `python3 -m bookforge pdf <book>.html` で PDF 化して納品

## STEP 0｜入力モード判定（最初に必ず）

ユーザーの持ち込みが 2 パターンあることを前提にする:

| モード | 判定 | 動き |
|---|---|---|
| **A. 雑アイデア開始** | 一言〜数行のふわっとした依頼 | 下のカウンセリングをフルで回す |
| **B. プロット持ち込み** | ChatGPT Pro 等で作った章立て・原稿・構成案が添付/貼付されている | **まず持ち込みを解析して config に自動マッピング**し、埋まらなかった項目だけ質問する。持ち込みの構成・文体を尊重し、勝手に再設計しない |

モード B では「持ち込みプロットをこう解釈しました」というマッピング結果（章構成・想定読者・不足項目）を先に提示してから差分質問に入ること。

## STEP 1｜カウンセリング

**進め方の原則:**
- AskUserQuestion ツールが使える環境（Claude Code）では選択肢 UI で聞く。1 回につき最大 4 問・全 3〜4 ラウンドで終える。使えない環境（Codex 等）では番号付き選択肢のテキストで聞く
- 全項目を尋問しない。**ラウンド1の回答から推定できるものは推定して埋め、確認に回す**
- 最後に必ず「要件サマリ」を提示して承認を得てから生成に入る

### ラウンド1 — 骨格（必須4問）

1. **誰向け？** （自由回答 + 例: チームの新人 / 顧客 / 勉強会参加者 / 自分）
2. **スタイルモード** （4択）
   - `targeted` 対象特化 — ◯◯向けとあからさまに寄せる
   - `commercial` 商業的 — 配布・販売に耐える仕上げ（表紙・奥付・シリーズ名）
   - `personal` 自分向け — 内輪ネタ・メモ密度OK
   - `simple` シンプル — 装飾控えめ・情報密度優先
3. **用途** — 印刷して配る / 画面で読む / PDF で送る / 両方
4. **判型** — a4p(A4縦・既定) / a4l(A4横) / b5 / a5 / letter / slide169(16:9)

### ラウンド2 — 分量と内容

5. **ページ数目安** — 小冊子(8-12) / 標準(13-20) / しっかり(21-32) / 大著(33+、分冊提案)
6. **章構成** — モードAなら私が構成案を提示して調整。モードBなら持ち込みを反映
7. **タイトル** — 案を 5 つ提示して選んでもらう（自由入力歓迎）
8. **言語** — 日本語 / 英語 / バイリンガル

### ラウンド3 — トンマナ（400種から段階選択）

9. まず **mood を 8 択**で聞く:
   `editorial`(雑誌) / `tech` / `warm` / `luxe`(高級) / `playful` / `academic` / `minimal` / `noir`(ダーク)
10. mood 確定後、**ギャラリーを生成してブラウザで見せる**（視覚で選ばせる。ID の羅列で選ばせない）:
    ```
    python3 -m bookforge gallery --mood <mood> --out /tmp/bf-gallery.html && open /tmp/bf-gallery.html
    ```
    カードクリックで theme id がコピーされるので、ユーザーに id を貼ってもらう
11. 書体の好みが会話に出ていたら `--typo` でさらに絞る（gothic/mincho/hybrid/mono/rounded）

### ラウンド4 — 仕上げオプション（該当するものだけ）

12. **図解密度** — 図メイン(既定) / バランス / 文章メイン
13. **ケーススタディ** — 実録を入れるか
14. **コード例** — あり/なし（ありなら .term ブロック使用）
15. **画像** — codex 生成画像を使うか（表紙のみ / 挿絵も / 不要）→ 使うなら book_img 参照
16. **付録** — チートシート / 意思決定フロー / 用語集
17. **配布先** — 社内 / 顧客 / 公開 / 自分（→ Safety の秘密情報チェック強度が変わる）
18. **フッター文言・シリーズ名・日付**

### 確認 — 要件サマリ

全回答を表にまとめて提示 →「これで生成します。よろしいですか？」→ OK で config JSON を書いて STEP 2 へ。

## STEP 2｜config と骨組み生成

```bash
python3 -m bookforge init-config --out /path/to/book.config.json  # 雛形
# カウンセリング結果で title/subtitle/audience/mode/paper/theme/chapters... を埋める
python3 -m bookforge scaffold --config /path/to/book.config.json --out /path/to/book.html
```

チェック: config の `theme` はギャラリーで選んだ id、`chapters` は lead（章の約束）まで書く。

## STEP 3｜執筆ルール（骨組みの .bf-todo を置き換える）

- **図解ファースト**: 各ページ SVG 図・表・タイムラインが主役、本文は補助。ユーザーが視覚優位なら特に徹底
- **自己完結必須**: 外部 CDN・外部フォント・外部画像 URL 禁止。SVG はインライン、画像は同梱ファイル参照
- **実データで書く**: コマンド・数値・エラー文は実物を使う。作り話をしない
- **固定ページ厳守**: 1 ページ = 1 `<section class="page">`。溢れたら次ページに分割（縮小しない）
- 使える部品: `.fig`+svg / `.grid2-4`+`.card` / `.callout`(co-info|ok|warn|danger) / `.term` / `table.tb` / `.steps` / `.tl` / `.gauge` / `.chips` / `.toc-grid`
- モード別の筆致: targeted=読者の語彙に寄せ具体名を出す / commercial=丁寧語・奥付とシリーズ表記 / personal=一人称メモ調OK / simple=修飾を削り表を増やす

## STEP 4｜検証ループ（完成条件）

```bash
python3 -m bookforge check /path/to/book.html
```

- **overflow 0 が完成条件**。`page N overflows by Xpx` が出たら該当ページの内容を削る/分割して再実行
- 1 ページの調整目安: 277px ≈ 本文14行 ≈ カード2段。まず「重複情報・冗長な説明」から削る
- ブラウザ確認: `open /path/to/book.html`（`?debug` を付けると溢れページに赤フラグ表示）

## STEP 5｜PDF / 納品

```bash
python3 -m bookforge pdf /path/to/book.html --out /path/to/book.pdf
```

ユーザーには HTML と PDF の両方のパスを報告。vault 運用中なら canonical note + `assets/` 配置規約に従う。

## 失敗時のリカバリ

- `Chrome/Chromium not found` → `CHROME_BIN=/path/to/chrome` を指定
- check がタイムアウト → 常駐 Chrome と干渉している可能性。`pkill -f "print-to-pdf"` 後に再実行
- テーマ id 不明エラー → `python3 -m bookforge themes --query <断片>` で探す

## Safety

- 書籍の内容に秘密情報（API キー・内部 URL・個人情報）を入れない。**配布先が「社内以外」なら生成前に grep チェックを必ず実施**
- 持ち込みプロット（モードB）は著作物。ユーザー本人の著作であることを前提とし、第三者の文章の丸写しが疑われる場合は確認する
- 公開リポジトリへのコミットや外部送信はユーザーの明示指示があるときだけ

## 関連 skill

- `book_theme` — トンマナだけ先に選びたい/見たいとき
- `book_pdf` — 既存 HTML の検査と PDF 化だけしたいとき
- `book_img` — codex による表紙・挿絵生成（Claude からは非同期、Codex からは直接）
- `book_md` / `book_org` — 出力を Markdown / Org-mode にしたいとき（カウンセリングは本 skill を共用）
