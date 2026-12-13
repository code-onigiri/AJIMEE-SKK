# AJIMEE-SKK

**AJIMEE-SKK** は、[AJIMEE-Bench](https://github.com/nyanko3141592/AJIMEE-Bench) (`JWTD_v2/v2`) の各文から、**SKK / 単漢字・単文節かな漢字変換**向けの評価項目を自動抽出・厳密アラインメントしたベンチマークデータセットです。

> *AJIMEE-SKK is a contextual single-word / SKK kana-kanji conversion benchmark derived from [AJIMEE-Bench](https://github.com/nyanko3141592/AJIMEE-Bench) (`JWTD_v2/v2`), supporting both strict SKK (explicit stem + okuri) and implicit-okuri (full reading) conversion evaluation.*

## 特徴

- **全 3,572 項目**（`dev`: 1,652 / `legacy_v1`: 1,172 / `test`: 748）— AJIMEE-Bench v2 の全 628 文から 1 文あたり複数の変換ポイントを抽出
- **2 種類の入力モードを同時サポート**:
  - **厳密 SKK モード**（`skk_reading` + `okuri`）: 送りあり動詞・形容詞の語幹読みと送り仮名を分離して評価
  - **送り省略モード**（`reading`）: 語幹＋送り仮名を通し読み（例: `かわり` → `変わり`）で評価
- **確定済み左文脈 (`left`) を付与**: AJIMEE 本体の `context_text` と文頭からの既確定部分を連結し、実入力時のカーソル直前文脈を再現
- **複数許容解 (`acceptable`) を保持**: AJIMEE の全 `expected_output` から同一位置の異表記を自動抽出し、表記ゆれによる誤減点を防止
- **元の dev / test / legacy_v1 分割を厳密維持**: 文単位のリークを防止

## データ内訳

### スプリット別

| ファイル | 元文数 | 変換項目数 | 送りあり | 左文脈あり | 複数許容解 |
|---|---:|---:|---:|---:|---:|
| [`data/ajimee_skk_dev.jsonl`](data/ajimee_skk_dev.jsonl) | 298 | **1,652** | 264 | 1,528 | 22 |
| [`data/ajimee_skk_legacy_v1.jsonl`](data/ajimee_skk_legacy_v1.jsonl) | 200 | **1,172** | 150 | 1,113 | 61 |
| [`data/ajimee_skk_test.jsonl`](data/ajimee_skk_test.jsonl) | 130 | **748** | 110 | 695 | 12 |
| **合計** | **628** | **3,572** | **524** | **3,336** | **95** |

### 現象 (`phenomenon`) 別

| `phenomenon` | `dev` | `legacy_v1` | `test` | 説明 |
|---|---:|---:|---:|---|
| `kanji_noun` | 826 | 642 | 371 | 2 文字以上の漢字名詞・複合語 |
| `single_kanji` | 368 | 215 | 155 | 単漢字（同音異義の密集領域） |
| `okuri_verb_adj` | 264 | 150 | 110 | 送り仮名付き動詞・形容詞（`okuri != null`） |
| `katakana` | 133 | 127 | 74 | カタカナ語 |
| `proper_noun` | 31 | 21 | 20 | 固有名詞 |
| `kanji_other` | 24 | 11 | 12 | その他の漢字語（副詞・接続詞等） |
| `kanji_verb_stem` | 6 | 6 | 6 | 送り分離できない漢字語幹 |

### ドメイン (`domain`) 別

| `domain` | `dev` | `legacy_v1` | `test` | 出典 / ライセンス |
|---|---:|---:|---:|---|
| `general` | 1,180 | 1,172 | 564 | JWTD v2 / 日本語 Wikipedia 由来（CC-BY-SA 3.0） |
| `production-feedback` | 140 | 0 | 47 | AJIMEE-Bench v2 オリジナル（CC0 1.0） |
| `tech-web` | 99 | 0 | 38 | AJIMEE-Bench v2 オリジナル（CC0 1.0） |
| `business` | 93 | 0 | 38 | AJIMEE-Bench v2 オリジナル（CC0 1.0） |
| `colloquial-speech` | 81 | 0 | 36 | AJIMEE-Bench v2 オリジナル（CC0 1.0） |
| `colloquial-chat` | 59 | 0 | 25 | AJIMEE-Bench v2 オリジナル（CC0 1.0） |

## データ形式（JSONL）

各行が 1 つの変換評価項目を表します。

### 送りなし（名詞）の例

```json
{
  "id": "ajimee_dev_business-009_w01",
  "source_index": "business-009",
  "split": "dev",
  "domain": "business",
  "tags": ["functional-word"],
  "phenomenon": "kanji_noun",
  "global_context": [],
  "left": "次回の定例で",
  "right": "案件の概要をご説明する時間をいただけますか。",
  "reading": "しんき",
  "skk_reading": "しんき",
  "okuri": null,
  "answer": "新規",
  "acceptable": ["新規"]
}
```

### 送りあり（動詞・形容詞）の例

```json
{
  "id": "ajimee_dev_business-012_w05",
  "source_index": "business-012",
  "split": "dev",
  "domain": "business",
  "tags": ["homophone", "context-dependent"],
  "phenomenon": "okuri_verb_adj",
  "global_context": [],
  "left": "電気料金の改定に伴い、来月から単価が",
  "right": "ます。",
  "reading": "かわり",
  "skk_reading": "か",
  "okuri": "わり",
  "answer": "変わり",
  "acceptable": ["変わり"]
}
```

### フィールド一覧

| フィールド | 型 | 説明 |
|---|---|---|
| `id` | `string` | 一意の項目 ID（`ajimee_{split}_{source_index}_w{nn}`） |
| `source_index` | `string` | 元となる AJIMEE-Bench v2 の `index` |
| `split` | `string` | `"dev"` / `"legacy_v1"` / `"test"` |
| `domain` | `string` | ドメイン名（Wikipedia/JWTD 由来は `"general"`） |
| `tags` | `string[]` | AJIMEE-Bench v2 の難所タグ |
| `phenomenon` | `string` | 変換種別（`kanji_noun`, `single_kanji`, `okuri_verb_adj`, `katakana`, `proper_noun`, `kanji_other`, `kanji_verb_stem`） |
| `global_context` | `string[]` | 予約フィールド（現在は空配列） |
| `left` | `string` | カーソル直前までの確定済み左文脈（推論に使用可） |
| `right` | `string` | カーソル直後の右文脈（**診断・将来拡張用。通常の左文脈モデル評価では使用しないこと**） |
| `reading` | `string` | 送り省略モード用の全体読み（ひらがな） |
| `skk_reading` | `string` | 厳密 SKK モード用の語幹読み（送りなし時は `reading` と同一） |
| `okuri` | `string \| null` | 厳密 SKK モード用の送り仮名（送りなし時は `null`） |
| `answer` | `string` | 代表正解表記 |
| `acceptable` | `string[]` | 許容可能な正解表記リスト（少なくとも `answer` を含む） |

## 評価方法

依存ライブラリなしの簡易評価スクリプト [`scripts/eval_ajimee_skk.py`](scripts/eval_ajimee_skk.py) を同梱しています。

予測ファイル（JSONL）を以下の形式で用意してください（上位候補リスト `candidates`、または単一予測 `hypothesis` のどちらでも可）:

```json
{"id": "ajimee_dev_business-009_w01", "candidates": ["新規", "審議", "新奇"]}
```

評価の実行:

```bash
python3 scripts/eval_ajimee_skk.py \
  --gold data/ajimee_skk_dev.jsonl \
  --pred my_predictions.jsonl
```

全角・半角の幅ゆれを吸収したい場合は `--normalize-width` を付与できます。

### dev / test 運用の推奨

元となる AJIMEE-Bench v2 の方針に従い、**開発・チューニング中は `ajimee_skk_dev.jsonl`（および過去比較用の `ajimee_skk_legacy_v1.jsonl`）のみを使用し、`ajimee_skk_test.jsonl` は最終評価まで未開封に保つ**ことを推奨します。

## データの再生成

[AJIMEE-Bench](https://github.com/nyanko3141592/AJIMEE-Bench) と `fugashi` + `unidic-lite`（または `unidic`）があれば、[`scripts/build_ajimee_skk_bench.py`](scripts/build_ajimee_skk_bench.py) からデータを再生成できます。

```bash
git clone https://github.com/nyanko3141592/AJIMEE-Bench.git
pip install fugashi unidic-lite
python3 scripts/build_ajimee_skk_bench.py \
  --ajimee-dir AJIMEE-Bench/JWTD_v2/v2 \
  --out-dir data
```

## 出典・ライセンス

本リポジトリは [AJIMEE-Bench](https://github.com/nyanko3141592/AJIMEE-Bench)（nyanko3141592 氏）およびその元データである [日本語 Wikipedia 入力誤りデータセット v2 (JWTD v2)](https://nlp.ist.i.kyoto-u.ac.jp/?日本語Wikipedia入力誤りデータセット)（京都大学黒橋研究室）から派生しています。

- **データセット (`data/`)**: Wikipedia / JWTD v2 由来項目を含むため、元データに準拠して **CC-BY-SA 3.0** で公開します（Wikipedia 以外のオリジナルドメイン項目は元データ同様 CC0 1.0 Universal です）。
- **スクリプト (`scripts/`)**: **CC0 1.0 Universal**。

詳細は [`LICENSE`](LICENSE) を参照してください。
