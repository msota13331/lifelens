# LIFELENS データ

詳しい表と図は Claude のドキュメント「LIFELENS データ設計」にもある（https://claude.ai/artifact/NVt6yu3heUy6SfbHUtPF5G）。ここは開発中に参照する要点。

## 保存のしかた

- すべての記録は `{id, kind, ...}` の1件ずつの形。`items`（Map）に id で入る。
- **ホーム画面版**：localStorage `lifelens-v1` に配列のJSONで丸ごと保存（3年分・約1万件で約1.8MB）。
- **Claude（改善案2）**：`window.claude.use('db')` で `data/users/<ユーザーid>/lists/items/<id>` に1件ずつ。
- **サンプル**：メモリの中だけ。保存しない。
- 書き出し／読み込み：同じJSON配列。読み込みは同じ id を置き換え、ほかは残す。

## 記録の種類（kind）

| kind | 意味 | 主な項目 |
|---|---|---|
| plan | 単発の予定 | title, cat, date, s, e（分）, end（複数日の終了日）, allday, rem, cal |
| routine | くり返しの予定 | title, cat, s, e, days（0=日〜6=土）, from, until, rem, cal |
| entry | 実際の記録 | a, b（通算の分）, cat, title, planId |
| skip | 「しなかった」 | id=`skip:`+planId, planId |
| task | ToDo | title, due（日付 or null）, done, doneAt, planId |
| timer | 計測中（1件だけ） | id=`timer`, a, cat, title |
| session | ジムで記録中（1件だけ） | id=`session`, a, ex:[{n, sets:[{kg, r, ok}]}] |
| wo | ジムの記録 | date, ex:[{n, sets:[{kg, r}]}] |
| w | 体重（1日1件） | id=`w:`+date, date, kg |
| tx | お金 | date, type（in/out）, amt（円の整数）, mc（使いみち）, memo, fixed, card, recId |

- **趣味（削除済み。古いデータの項目は残るが使わない）**：settings.hobbies、plan・entry・timer・tx の hobby、timer の cost、tx の entryId（活動とつないだお金）。2026-12-17 に削除。新しい記録には書かない。読み込み・表示・バックアップでは無視し、編集しても消さない（書き出しにはそのまま入る）。カテゴリ・使いみちの「趣味」（hobby）はふつうの分類として残している。
| rec | 毎月の定期のお金 | title, type, amt, mc, day, fixed, from（開始月） |
| rskip | その月だけ定期を飛ばす | id=`rskip:`+recId+`:`+月, recId, m |
| bal | 入れた残高 | id=`bal:`+date, date, amt |
| day | 1日の評価（1日1件・2026-12-18 追加） | id=`day:`+date, date, sc（点数 0〜100・5刻み）, x（横：-1 しんどい〜1 楽しい）, y（縦：-1 のんびり〜1 いそがしい）。x・y は 0.05 刻み・0＝真ん中（2026-12-18 から。前は -1／1 だけ） |
| settings | 設定（1件） | 下の表 |

## settings の項目

| 項目 | 意味 |
|---|---|
| budget | 変動費の月予算 |
| catBud | 使いみちごとの予算 `{food: 30000, ...}` |
| cardDay | カードの引き落とし日（初期27） |
| goalKg, goalBy | 目標体重と期限 |
| goals | 時間の目標 `[{cat, type:'min'|'max', h}]`（1週間） |
| accent | アクセントカラー（pink/blue/orange/green） |
| mode | 明るさ（light/dark、なし＝端末に合わせる） |
| home | ホームのカードの並びと表示 `[{k, on}]` |
| cats | カテゴリの名前・色・追加・隠す |
| incs | 自分で足した収入の種類 `[{k:'inc_…', n:'賞与'}]`（2026-12-17 追加。なければ給与・副収入・その他だけ） |
| sumOff | 言葉でのまとめを出さない |
| digSeen | 「先週のふりかえり」をしまった週（月曜の日付） |
| lastBackup | 最後に書き出した時刻 |
| startAt | 「自分の記録を始める」を押した時刻（通算の分）。これより前は未確認・未記録に数えない。ないとき（古いデータ）はいちばん古い記録から計算し、書き込まない。今より後（時計のずれ・時差）なら書きかえず、いちばん古い記録（なければ今日の0時）で読みかえる。そのときは startAt の日までに始まるくり返しの予定も今日から出す（from は書きかえない） |

## 端末だけに置くもの（localStorage、記録とは別）

| キー | 意味 |
|---|---|
| `ll-closed` | 「今日を閉じる」を終えた日 |
| `ll-remLast` | 通知を最後に判定した時刻（閉じている間の通知を拾うため） |
| `ll-notif-asked` | 通知の許可を一度たずねた |
| `ll-inst-hide` | ホーム画面への追加の案内を閉じた |
| `ll-bk7` | 始めて7日目のバックアップの声かけを「×」で閉じた（閉じたあとは30件のルールだけ） |

## 使いみち（mc）とカテゴリ（cat）

- 使いみち：food 食費／daily 日用品／hobby 趣味／social 交際／trans 交通／home 住居／comm 通信／sub サブスク／ins 保険／other その他。収入：salary 給与／side 副収入／other2 その他、自分で足した種類は settings.incs の k（`inc_` で始まる）。mc がない・分からない昔の収入は「給与」、incs から消えた `inc_` は「その他」と表示する（データは書きかえない）。
- 固定費：住居・通信・サブスク・保険、または fixed が付いたもの。
- カテゴリ（時間）：sleep 睡眠／work 仕事／life 生活／move 運動／hobby 趣味／study 勉強／social 交流／other その他／free 記録しない。名前と色は設定で変えられる。

## 時間と日付

- **day（1日の評価）**：sc・x・y はどれも無くてよい。選んでいない軸は項目ごと持たない（0 は「真ん中を選んだ」として書く）。全部なくなったら記録ごと消す。言葉は保存せず x・y の符号から表示のときに決める（対応表は `EVW` 1か所。0 は言葉なし）。書きかえは `setDay()` だけ。読むのは `evGet()`（おかしな値は「なし」として読みかえ、データは書きかえない）。読み込みのチェック（`VAL.day`）：id=`day:`+date、sc は 0〜100 の数、x・y は -1〜1 の数（1.5・文字の "1" ははじく。0.05 刻みかどうかは見ない。読むときに丸める）。読み込む前に null の項目は取り除き、sc・x・y が3つとも無い記録は読み込まない。確認画面の名前は「1日の評価」。古いデータには day がないだけで、移し替えはしない。前の版の x・y（-1／1）はそのまま線の端として読む（移し替えなし）。
- 日付は `YYYY-MM-DD`（端末の時刻帯）。
- 予定の s, e は「その日の0時からの分」。e ≤ s なら翌日に終わる。24時間以上・終日は期間の予定（時間の集計に入れず、カレンダーに帯）。
- 記録の a, b は「1970-01-01からの通算の分」。日をまたいでも1件。
- くり返しを変えるときは、昨日で `until` を切って今日から新しい routine を作る（過去の日は変わらない）。

## 計算して出すもの（保存しない）

くり返しの予定の展開、定期のお金の展開、残高の推移、カードの引き落とし日、ふりかえりの一文、「これまでのまとめ」、1日の評価の平均点・平均の位置・地図の点の位置（`evalStat` `evDots`）。元の記録を直せば自動で変わる。

## 速さ

- `all(kind)` は種類ごとの一覧をキャッシュ（`put`/`del` と items の入れ替えで作り直し）。
- 終わった週の集計（`weekStat`）は覚えておく（記録が変わったら作り直し）。
- 3年分で、遅い端末を想定しても各画面0.25秒以内（`tests/perf/run.py`）。
