# LIFELENS 引き継ぎメモ（最初に読む）

予定と実際の過ごし方・お金・からだをまとめて記録し、1日・1週間・1か月をふりかえる個人向けの生活記録アプリ。
作者は個人開発。今は自分と友人数人で試用中（2026年12月〜）。

## まず知っておくこと

- アプリ本体は **`index.html` 1ファイル**（HTML・CSS・JavaScriptすべて入り。ビルドなし）。
- 同じ `index.html` が2か所で動いている：
  1. **ホーム画面版**（このリポジトリ → GitHub Pages）https://msota13331.github.io/lifelens/
     - `manifest.webmanifest`・`sw.js`・アイコンでホーム画面に追加できる（PWA）。
     - 記録はブラウザの localStorage（キー `lifelens-v1`）。
  2. **Claudeの成果物「LIFELENS 改善案2」**（claude.ai のアーティファクト）
     - `window.claude` があるときは Claude のデータ保存（ユーザーごとのDB）を使う。
     - 反映するときは `<head>` のホーム画面用タグ（manifest〜2つ目の theme-color の9行）を外したものを公開する（`docs/OPERATIONS.md`）。
- 詳しい資料：
  - `docs/SPEC.md` … 画面ごとの仕様と細かい動き
  - `docs/DATA.md` … データの種類・項目・保存のしかた
  - `docs/DECISIONS.md` … なぜそうしたか（作者の好み・却下した案）
  - `docs/CHANGELOG.md` … 変更の記録
  - `docs/OPERATIONS.md` … 反映・テスト・公開の手順

## 守ること（作者の方針）

- **言葉は短く。説明文は増やさない。** 触れば分かる操作のヒント（「左右にスワイプ〜」「押すと〜」）は書かない。注意書きは「消すと戻せない操作」と「数字を読み違えそうな所」だけ。
- **ふりかえりは「一文のまとめ → 何に使ったか（円）→ くわしく」の順**。時間とお金で同じ並びにそろえる。一文は設定「言葉でのまとめ」で消せる。
- **時間の表記は「◯時間◯分」**（10時間以上は「86時間」）。`1.5h` のような小数は使わない。
- **予定との比較は「記録がある時間帯」だけ**で行う（記録していない時間を差に入れない）。
- **グラフは左右スワイプ／‹ › で期間を移動**するのが共通ルール。選択中の点は青（#2f7fd6）、最新の点はアクセント色。それ以外の点に色を付けない。
- **他のアプリの見た目をまねしない**（機能の参考にするのは可）。
- 記録は端末の中だけ。サーバーには送らない（通知用サーバーも今は作らない）。※絶対条件ではないが、サーバー代のため今は作らない（2026-12-18 社長。共有・AI送信は案として保留）。
- 変更したら **テストを全部通す**（`python3 tests/run_all.py`）→ GitHub と改善案2の両方に反映。
- 大きめの変更のあとは `docs/` の該当箇所と `CHANGELOG.md` を更新する（引き継ぎ用。定期的に見直す）。

## コードの読み方（index.html）

- 描画：テンプレート文字列で各画面のHTMLを作る（`vToday` `vPlan` `vReview` `vBody`、`render()` で再描画）。
- 操作：クリックは1か所の委譲ハンドラ。`data-a="名前"` → `act.名前(dataset)`。ほかに `data-tab` `data-chip` `data-step` など。
- 下から出る画面（シート）：`open(html, submit)`。submit が文字列を返すとエラー表示。下に引いて閉じられる。
- データ：`items`（Map）。`all(kind)` で種類ごとの一覧（キャッシュあり。`put`/`del` で更新）。`S()` が設定。
- 変更：`put(o)` / `del(id)`。まとめて変えるときは `batch(fn)`、元に戻せるようにするときは `track(fn)` → `.undo`。
- 時刻：予定は「その日の0時からの分」、記録は「1970年からの通算の分」（`nowAbs()`、`dn(date)` で日数）。

## 現在の状況（2026-12-14時点）

- 友人に試用してもらっている段階。新機能より、使った人の声で直す方針。
- 次の大きな段階：スマホアプリ化（Capacitorで包む）→ App Store／Google Play。Macなし・Android端末なし。
  Google Play は新規個人アカウントだと12人×14日のテストが必要なので、iPhone先行の予定。
- 広告・課金・招待コードは正式版で検討（自前の招待コードは App Store で不可。公式のオファーコード／プロモコードを使う）。

## AI会社の組織とルール

このプロジェクトは「AI会社」として、役割ごとのサブエージェント（.claude/agents/）で進める。

### 組織図
- 社長：ユーザー（最終決定をする。プログラミング初心者）
- 司令塔：メインのClaude（社長の指示を受けて各担当に仕事を振り、結果をまとめて報告する）
- 企画部
  - trend-researcher：流行り・競合・ユーザーの不満の調査
  - idea-innovator：画期的なアイデアの発案と評価
  - ux-designer：ユーザー目線での使いやすさチェック
  - product-manager：企画のまとめ、社長への提案、仕様書、ロードマップ
- 開発部
  - architect：設計
  - developer：実装
  - qa-tester：テスト
  - code-reviewer：コードレビュー（読み取り専用）
- デザイン部
  - design-director：全体の見た目の方針、人気アプリになり得るかの分析、ストア向けの見た目
  - ui-designer：部品・画面ごとの細かいデザイン（CSSの値まで）
- 総務部
  - doc-keeper：CLAUDE.md・設計書・履歴の更新

### 仕事の流れ
1. 企画会議：trend-researcher → idea-innovator → ux-designer → product-manager が提案をまとめる
2. 社長が採用する案を決める
3. product-manager が仕様書を書く
4. 開発：architect → developer → qa-tester → code-reviewer（問題があれば developer に戻す）
5. ux-designer が使い勝手を、design-director / ui-designer が見た目を確認する（見た目を変える仕事は design-director → ui-designer → developer の順）
6. 社長がスマホで確認して公開を判断する
7. doc-keeper が資料を更新する

### 全員のルール
- 社長の承認なしに進めないこと：新機能の着手、公開（main への push・GitHub Pages への反映）、課金・広告・招待コードに関わる変更、データの形式の変更
- 友人テスターの既存データを絶対に壊さない
- 報告は日本語で、初心者にもわかる言葉で、最初に結論を書く
- 資料は docs/ にまとめる（planning/, specs/, design/＝設計, visual/＝見た目, qa/, roadmap.md, decisions.md）

### 既存の資料・方針との関係（セットアップ時の補足）
- 決めたことの記録は既存の `docs/DECISIONS.md`、変更履歴は `docs/CHANGELOG.md` を使う（エージェントの説明にある `docs/decisions.md`・`CHANGELOG.md` はこれらを指す。Mac・Windowsでは大文字小文字違いの同名ファイルがぶつかるので新しく作らない）。
- この章より上の「守ること（作者の方針）」が優先。とくに：記録は端末の中だけ／他のアプリの見た目をまねしない／変更したら `python3 tests/run_all.py` を全部通す。
- アプリ化は現在 Capacitor で包む予定（architect の説明にある Expo / React Native は候補の一つ。切り替えるなら社長が決める）。
- 招待コードは App Store では自前のものが使えない。ストア公式のオファーコード／プロモコードで考える。
