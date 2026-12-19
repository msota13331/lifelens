# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t32_day_close_weight_edit.py）
# 今日を閉じる③体重（2026-12-18）：今日の体重があればその値で表示し、その場で直せる
#  1) 体重あり → 値が入って表示される／触らず次へ → 保存データが変わらない
#  2) 直して次へ → 同じ記録（w:日付）が1件のまま値だけ変わる／元に戻すで前の値
#  3) 今日の体重なし（過去の分はある）→ 前回の値から調整・「はからない」がある（今までどおり）
#  4) 体重0件・15日前にだけ体重 → ③は出ない（2026-12-19 #6 使っている手順だけ）
import os,json
APP='file://'+os.path.abspath('index.html')
from playwright.sync_api import sync_playwright
LS="localStorage.getItem('lifelens-v1')"
D='2026-12-18';NOW='2026-12-18T21:30:00+09:00'
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
errs=[]
def load(pg,arr):
    pg.clock.install(time=NOW);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(600)
def to_w(pg):
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for i in range(2):pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(150)
    assert pg.locator('#pane form[data-f=dcw]').count()==1
ws=lambda pg:[x for x in json.loads(pg.evaluate(LS)) if x['kind']=='w']
with sync_playwright() as p:
    b=p.chromium.launch()
    def page():
        c=b.new_context(viewport={'width':390,'height':844},timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
    old=base+[{'id':'w:2026-12-17','kind':'w','date':'2026-12-17','kg':70.4},{'id':'w:'+D,'kind':'w','date':D,'kg':70.0}]
    # 1) 体重あり・触らず次へ
    c,pg=page();load(pg,old);before=pg.evaluate(LS);to_w(pg)
    assert pg.input_value('#pane [name=kg]')=='70.0'
    assert pg.locator('#pane [data-step]').count()==2 and pg.locator('#pane form[data-f=dcw] [data-n="1"]').count()==0  # 「はからない」は出さない
    assert '記録済み' not in pg.locator('#pane').inner_text()
    pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(1200)
    assert pg.locator('#pane [data-a=dcEnd]').count()==1  # ToDoを使っていないので④は飛ばして⑤へ（2026-12-19 #6）
    assert pg.evaluate(LS)==before,'触らなければ保存データは変わらない'
    # 2) 直す → 1件のまま値が変わる → 元に戻す
    pg.click('#pane [data-a=dcGo][data-n="-1"]');pg.wait_for_timeout(200)
    pg.click('#pane [data-step="-0.1"]');pg.click('#pane [data-step="-0.1"]')
    assert pg.input_value('#pane [name=kg]')=='69.8'
    pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(1200)
    w=ws(pg);assert len(w)==2 and [x['kg'] for x in w if x['id']=='w:'+D]==[69.8],w
    assert pg.locator('#toast button').count()==1
    pg.click('#toast button');pg.wait_for_timeout(1200)
    w=ws(pg);assert len(w)==2 and [x['kg'] for x in w if x['id']=='w:'+D]==[70.0],w
    # 手で数字を入れて直す
    pg.click('#pane [data-a=dcGo][data-n="-1"]');pg.wait_for_timeout(200)
    pg.fill('#pane [name=kg]','71.2');pg.press('#pane [name=kg]','Enter');pg.wait_for_timeout(1200)
    w=ws(pg);assert len(w)==2 and [x['kg'] for x in w if x['id']=='w:'+D]==[71.2],w
    c.close()
    # 3) 今日なし・過去あり → 今までどおり
    c,pg=page();load(pg,old[:-1]);to_w(pg)
    assert pg.input_value('#pane [name=kg]')=='70.4' and pg.locator('#pane form[data-f=dcw] [data-n="1"]').count()==1
    pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(1200)
    w=ws(pg);assert len(w)==2 and [x['kg'] for x in w if x['id']=='w:'+D]==[70.4],w
    c.close()
    # 4) 体重0件 → ③は出ない（①②⑤）。15日前にだけ体重 → 同じ
    for arr in (base,base+[{'id':'w:2026-12-03','kind':'w','date':'2026-12-03','kg':70.0}]):
        c,pg=page();load(pg,arr);pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
        assert pg.locator('#pane .dcdots i').count()==3
        for i in range(2):pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(150)
        assert pg.locator('#pane form[data-f=dcw]').count()==0 and pg.locator('#pane [data-a=dcEnd]').count()==1
        c.close()
    b.close()
print(errs or 'no errors')
