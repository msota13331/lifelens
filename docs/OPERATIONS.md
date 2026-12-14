# 反映・テスト・公開の手順

## テスト

```bash
pip install playwright && python3 -m playwright install chromium   # 初回だけ
python3 tests/run_all.py          # すべて（3年分の見本データは自動で作る）
python3 tests/t18_day_close.py    # 1つだけ
python3 tests/perf/run.py         # 速さ（3年分のデータで各画面の時間）
```

- 各テストは時刻を固定して動かす（`pg.clock.install`）。スクリーンショットは `tests/out/`。
- Google Fonts に接続できない環境でも動く（フォントは端末の標準になるだけ）。

## ホーム画面版（GitHub Pages）

- `main` に push すると1〜2分で https://msota13331.github.io/lifelens/ に反映。
- `sw.js` は画面（index.html）をネット優先で取るので、開き直せば新しい版になる。`sw.js` 自体やアイコンを変えたときは `const V` の版を上げる。
- 配るファイル：`index.html` `manifest.webmanifest` `sw.js` `icon-192.png` `icon-512.png` `apple-touch-icon.png` `maskable-512.png`（フォルダに分けない）。

## Claude の改善案2（アーティファクト）

- slug `a556fce9-f678-4d9f-a2e1-22c8fb64eff1`（作者だけが見られる設定）。
- `index.html` から `<head>` のホーム画面用の10行（`<link rel="manifest"` 〜 2つ目の `<meta name="theme-color"`）を外して公開する。
- Claude の中ではホーム画面への追加の案内は出ない（`window.claude` で判定）。

## 友人への配り方

- アドレスと「入れ方」の画像（iPhone用・Android用）、紹介画像8枚。
- 記録は各自のスマホの中。機種変更に備えて設定の「書き出し」。
