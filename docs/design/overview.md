# LIFELENS 全体の構成（設計の地図）

- 書いた人：architect（2026-12-17）
- 目的：設計書を書く・読むときの「地図」。細かい動きは `docs/SPEC.md`、データの項目は `docs/DATA.md` が正。
- 構成が変わったら architect がここを直す。

---

## 1. 置き場所

| 何 | どこ | メモ |
|---|---|---|
| アプリ本体 | `index.html` 1ファイル（HTML・CSS・JS。ビルドなし） | 約1400行。1行が長い（テンプレート文字列） |
| ホーム画面用 | `manifest.webmanifest` `sw.js` アイコン類 | PWA（ホーム画面に追加して使うWebアプリ） |
| テスト | `tests/t01〜t19_*.py`（`python3 tests/run_all.py`）、`tests/perf/`（速さ） | Playwright（ブラウザを自動で動かす道具）で画面を操作。出力に `Error` が出るか終了コードが0以外なら NG |
| 資料 | `docs/` | 仕様 `specs/`、設計 `design/`、テスト結果 `qa/` |

同じ `index.html` が「ホーム画面版（GitHub Pages）」と「Claude の改善案2」の2か所で動く（`docs/OPERATIONS.md`）。

## 2. index.html の中の層（上から順に）

```
[CSS]            見た目（行 1〜165 あたり）
[データの土台]    items（Map）・all(kind)・S()・put/del/batch/track・保存（localStorage／Claude DB）
[計算]            planList・pending・gaps・periodStat・weekStat・moneyStat など（画面を作らない関数）
[画面]            vToday・vPlan・vReview・vBody → render() が #view に入れる
[シート]          open(html, submit) で下から出る入力画面（txForm・weightForm・setupForm など）
[操作]            クリックは onClick 1か所 → data-a="名前" → act.名前()
```

- **「計算」と「画面」を分けておく**のが、将来のアプリ化（Capacitor で包む／作り直すとしても）で一番効く。
  新しい判定（例：始めた時刻）は「計算」の層に1つの関数として置き、画面側はそれを呼ぶだけにする。
- 時刻は2種類：予定は「その日の0時からの分」、記録は「1970年からの通算の分」（`nowAbs()`、`dn(date)*1440` で日付→通算の分）。

## 3. データの流れ

```
起動 → loadLocal()（または Claude DB の onSnapshot）→ items に全件 → render()
操作 → put(o)/del(id) → items 更新・_ver+1・保存 → render()
```

- 保存は端末の中だけ（localStorage `lifelens-v1`／Claude のユーザー別DB）。外に送らない。
- `all(kind)` は種類ごとの一覧をキャッシュ。`_ver` は「何か変わるたびに増える番号」。計算結果を覚えておくときは `_ver` をキーにする（`weekStat` がこの形）。
- データ形式の変更は「項目の追加だけ」。古いデータ（項目がない）でも動くよう、読む側で「なければ代わりの値」を決める。

## 4. 設計書の一覧

| 設計書 | 中身 | 状態 |
|---|---|---|
| `第1段階-はじめの3日.md` | 始めた時刻（`startAt`）・お知らせの位置・空の画面・記録日数の数え方・お金の記録・はじめの設定 | 2026-12-17 作成 |

## 5. 将来のアプリ化に向けたメモ

- 予定：Capacitor（Webの画面をそのままアプリに包む道具）で iPhone 先行。`index.html` はほぼそのまま使える。
- 端末のキーボード・通知・ヘルスケアは Capacitor のプラグイン（追加部品）で扱う予定。追加するときは設計書に「必要な理由」と「代わりの方法」を書く。
- 例：WKWebView（iPhoneアプリの中のブラウザ）は、何もしないと「開いたらすぐキーボード」が出ないことがある。アプリ化の設計で確認する。
