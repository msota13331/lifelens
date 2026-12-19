# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t29_day_eval_more.py）
# 1日の評価 作業3（2026-12-18）：これまでのまとめ・今日タブ「先週のふりかえり」のマス・サンプルの見本
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
NOW='2026-12-18T21:30:00+09:00'
def dy(d,sc=None,x=None,y=None):
    o={'id':'day:'+d,'kind':'day','date':d}
    if sc is not None:o['sc']=sc
    if x:o['x']=x
    if y:o['y']=y
    return o
DAYS=[dy('2026-11-17',60),dy('2026-11-19',70),dy('2026-11-23',62),dy('2026-11-24',58),dy('2026-11-25',61),
      dy('2026-11-30',60,1),dy('2026-12-01',60,None,1),dy('2026-12-02',60),
      dy('2026-12-07',50,-1),dy('2026-12-08',50,-1),dy('2026-12-09',None,-1),dy('2026-12-10',50),dy('2026-12-11',50),
      dy('2026-12-14',70,1,1)]
ENT=[{'id':'e1','kind':'entry','a':DN('2026-12-08')*1440+540,'b':DN('2026-12-08')*1440+600,'cat':'work','title':'仕事'}]
errs=[]
def ctx(b,w=390,h=844,th='light'):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP)
    if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
    pg.wait_for_timeout(600)
def go(pg):pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(200)
ARC='.card:has(h2:text("これまでのまとめ")) .arc'
with sync_playwright() as p:
    b=p.chromium.launch()
    for th in ['light','dark']:
        # ---- 1) これまでのまとめ ----
        c,pg=ctx(b,th=th);load(pg,base+DAYS);go(pg)
        rows=pg.locator(ARC);t=rows.all_inner_texts()
        assert [x.split('\n')[0] for x in t]==['12月7日 〜 12月13日','11月30日 〜 12月6日','11月23日 〜 11月29日','11月16日 〜 11月22日'],t
        assert [x.split('\n')[1] for x in t]==['平均50点','平均60点','平均60点','点をつけた日 2日'],t
        assert rows.nth(0).locator('.evmini').count()==1 and rows.nth(1).locator('.evmini').count()==0  # 言葉が3日未満なら小さな地図なし
        assert rows.nth(0).locator('.evmini circle').first.get_attribute('stroke')=='var(--acc)'
        pg.locator('.card:has(h2:text("これまでのまとめ"))').screenshot(path=f'tests/out/t29_arc_week_{th}.png')
        rows.nth(1).click();pg.wait_for_timeout(200)
        assert pg.locator('.datenav b').inner_text()=='11月30日 〜 12月6日' and pg.locator('.seg button.on').inner_text()=='1日の評価'
        pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150)
        t=pg.locator(ARC).all_inner_texts();assert t==['2026年11月\n平均62点'],t
        pg.locator(ARC).first.click();pg.wait_for_timeout(200);assert pg.locator('.datenav b').inner_text()=='2026年11月'
        # 時間のふりかえりのまとめは今までどおり
        pg.click('.seg button >> nth=0');pg.wait_for_timeout(150);assert pg.locator('[data-a=goEv]').count()==0
        c.close()
        # ---- 2) 今日タブ「先週のふりかえり」 ----
        c,pg=ctx(b,th=th);load(pg,base+DAYS+ENT)
        dg=pg.locator('.dig');assert dg.count()==1
        tile=dg.locator('.evtile');assert tile.count()==1 and '平均50点' in tile.inner_text() and tile.locator('.evmini').count()==1
        assert dg.locator('.grid3 > div').count()==4 and dg.locator('.grid3 > div[style*="grid-column"]').count()==0  # 2×2
        dg.screenshot(path=f'tests/out/t29_digest_{th}.png')
        c.close()
        few=[x for x in DAYS if x['date'] not in('2026-12-10','2026-12-11')]  # 先週の点が2日だけ
        c,pg=ctx(b,th=th);load(pg,base+few+ENT)
        dg=pg.locator('.dig');assert dg.count()==1 and dg.locator('.evtile').count()==0
        assert dg.locator('.grid3 > div').count()==3 and dg.locator('.grid3 > div[style*="grid-column"]').count()==1
        c.close()
        # ---- 3) サンプル表示 ----
        c,pg=ctx(b,th=th);load(pg,None)
        assert pg.locator('[data-a=startReal]').count()>0
        pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
        for i in range(4):pg.locator('#pane [data-a=dcEnd]').count() or (pg.click('#pane [data-a=dcGo][data-n="1"], #pane form[data-f=dcw] button.pri'),pg.wait_for_timeout(150))  # 2026-12-19 #6：使っていない手順は出ないので、⑤に着いたら止める  # ③は今日の体重があると「次へ」が保存ボタン
        assert pg.locator('#pane .evv').inner_text()=='—点'  # 今日は見本に入れない
        pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(200)
        go(pg);assert pg.locator('.evhead').inner_text().startswith('平均') and pg.locator('#evmap circle[data-d]').count()>=3
        assert pg.locator(ARC).count()>=2
        pg.screenshot(path=f'tests/out/t29_sample_{th}.png',full_page=True)
        pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150);assert pg.locator('#evmap circle[data-d]').count()>=5
        assert pg.evaluate("localStorage.getItem('lifelens-v1')") is None  # サンプルは保存しない
        c.close()
    # ---- 古いデータ（day なし）：今日タブ・ふりかえりで落ちない・書かない ----
    c,pg=ctx(b);load(pg,data,'2026-12-14T21:30:00+09:00')
    assert pg.locator('.evtile').count()==0
    go(pg);assert pg.locator('[data-a=goEv]').count()==0 and 'まだ前の記録がありません' in pg.locator('#view').inner_text()
    assert len(pg.evaluate(LS))==len(data)
    c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
