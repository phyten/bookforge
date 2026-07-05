# 📚 bookforge

**カウンセリング型ブック生成ハーネス** — AI エージェント（Claude Code / Codex / Cursor ほか）が、対話で要件を固めてから印刷品質の HTML 書籍・教科書・冊子を作るための Agent Skills + Python ツールキット。

> Interactive counseling harness for AI agents to produce print-ready, fixed-page HTML books — with 400 tone-and-manner themes, headless-Chrome overflow verification, PDF export, and Codex image integration. Pure-stdlib Python.

## 何ができるか

- 🗣 **カウンセリング駆動** — 誰向け？判型は？何ページ？トンマナは？を段階的にヒアリングしてから生成。雑なアイデアからでも、ChatGPT Pro で作り込んだプロット持ち込みでも OK
- 🎨 **400 種のトンマナ** — 8 mood × 10 パレット × 5 書体。ギャラリー HTML を生成してカードクリックで選択
- 📄 **固定ページ設計** — A4 縦/横・B5・A5・Letter・16:9。1 ページ = 1 `<section>` で「変なところで途切れない」印刷/PDF を保証
- ✅ **溢れ検査** — headless Chrome でレンダリングし、ページ溢れを px 単位で検出。**overflow 0 が完成条件**
- 🖨 **PDF 書き出し** — `--no-pdf-header-footer` の印刷品質 PDF
- 🖼 **Codex 画像統合** — `$imagegen` を非同期ジョブで呼び、表紙・挿絵を生成して挿入
- 🧩 **4 つのスタイルモード** — 対象特化 / 商業的 / 自分向け / シンプル

## インストール

### 推奨: npx skills（skill だけ入れる・場所非依存）

```bash
npx -y skills add phyten/bookforge --all --global
```

Python ハーネスは **skill が初回実行時に自動解決**する（`pip install --user git+https://github.com/phyten/bookforge`、冪等）。clone もパス設定も不要。

### 手動（開発者向け）

```bash
git clone https://github.com/phyten/bookforge.git && cd bookforge
./scripts/install_skills.sh      # ~/.agents/skills + ~/.claude/skills に symlink
pip install -e ".[dev]" && pytest  # 32 tests
```

### CLI だけ使う

```bash
pip install "git+https://github.com/phyten/bookforge"   # → bookforge / python3 -m bookforge
# または zero-install:
uvx --from git+https://github.com/phyten/bookforge bookforge moods
```

## Skills（接頭語 `book_`）

| skill | 役割 |
|---|---|
| **book_make** | 本丸。カウンセリング → 骨組み → 執筆 → 検査 → PDF の一本道 |
| **book_theme** | 400 トンマナのブラウズ・選択（ギャラリー生成） |
| **book_pdf** | 既存 HTML の溢れ検査と PDF 化 |
| **book_img** | Codex `$imagegen` で表紙・挿絵（Claude からは非同期） |
| **book_md** | 出力を Markdown に（カウンセリング共用） |
| **book_org** | 出力を Org-mode に（カウンセリング共用） |

エージェントへの頼み方の例:

> 「新人向けに Git 運用ルールの冊子を作って。A4 で 15 ページくらい、印刷して配る」
> 「ChatGPT で作ったこのプロットを本にして。トンマナは高級感のあるやつから選びたい」

## CLI

```bash
python3 -m bookforge moods                                   # mood 一覧
python3 -m bookforge themes --mood tech --typo gothic        # テーマ絞り込み
python3 -m bookforge gallery --mood luxe --out g.html        # 視覚ギャラリー
python3 -m bookforge init-config --out book.config.json      # 設定雛形
python3 -m bookforge scaffold --config book.config.json --out book.html
python3 -m bookforge check book.html                         # 溢れ検査 (exit 1 if overflow)
python3 -m bookforge pdf book.html --out book.pdf            # PDF 書き出し
python3 -m bookforge img "abstract cover, indigo" --out cover.png --background
python3 -m bookforge img-status                              # 画像ジョブ確認
```

## アーキテクチャ

```mermaid
flowchart LR
  subgraph counseling[カウンセリング（SKILL.md が主導）]
    Q1[誰向け/モード/用途/判型] --> Q2[分量/章構成/タイトル]
    Q2 --> Q3[mood 8択 → ギャラリーで theme 選択]
    Q3 --> CFG[book.config.json]
  end
  CFG --> SC[scaffold<br/>固定ページ骨組み HTML]
  SC --> WR[エージェントが執筆<br/>.bf-todo を置き換え]
  WR --> CK{check<br/>headless Chrome}
  CK -- overflow --> WR
  CK -- "0 ✅" --> PDF[pdf 書き出し]
  IMG[codex $imagegen<br/>非同期ジョブ] -.表紙/挿絵.-> WR
```

- **themes.py** — 400 テーマを HSL から手続き生成（データ肥大なし・ID 安定）
- **scaffold.py** — config → 表紙/目次/章/奥付の骨組み。書き残し箇所は `.bf-todo` で可視化
- **overflow.py** — skeleton 内蔵 JS の `[bookforge] page N overflows by Xpx` を Chrome stderr から回収。エージェントのサンドボックス環境でも動くよう、プロファイルは HTML と同階層・出力はファイル経由（パイプ非使用）
- **codex_img.py** — `codex exec --full-auto` stdin 渡し。1 行目 `$imagegen` / モデル名記載禁止など発火保証ルールを内蔵

## 設計思想

1. **カウンセリングは skill、機械作業は Python** — 質問の言い回しや推定は LLM に、ページ計算や検査は決定的なコードに
2. **overflow 0 を完成条件にする** — 「たぶん収まってる」を排除し、印刷しても崩れない保証を機械化
3. **視覚で選ばせる** — トンマナは ID の羅列でなくギャラリーのカードクリックで
4. **自己完結 HTML** — CDN・外部フォント禁止。10 年後もダブルクリックで開ける

## 動作要件

- Python 3.9+（標準ライブラリのみ。dev 時のみ pytest）
- Google Chrome / Chromium（check・pdf 用。`CHROME_BIN` で指定可）
- Codex CLI（book_img を使う場合のみ）

## License

[MIT](./LICENSE) © 2026 phyten
