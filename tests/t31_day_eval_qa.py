# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t31_day_eval_qa.py）
# QA（2026-12-18 1日の評価）：t27〜t29 で見ていない境目の確認
#  1) 日をまたいで今日を閉じる（大みそか 23:59 に開いて 0:02 に点をつける → 12/31 に入る）
#  2) 年末をまたぐ週・1月の「先月」・これまでのまとめ（12月）
#  3) うるう年の2月（29日分）・月曜0時（週の初め）
#  4) 平均の位置：1つだけ選んだ日は0として平均・言葉なしの日は入れない
#  5) 連打（点20回・どんな日？の同じ所7回）・シートの外で指を離す
#  6) 読み込み：うるう日でない 2/29・ありえない日付は落とす／読み込みを取り消すと day も戻る
#  7) 改善案2のまね：ふりかえりの「直す」で過去の日をつける（書き込み1回）
#  8) iPhone SE（ホーム画面から開いたとき 375×647）で「閉じる」が見える
import os,json
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]
errs=[]
def dy(d,sc=None,x=None,y=None):
    o={'id':'day:'+d,'kind':'day','date':d}
    if sc is not None:o['sc']=sc
    if x:o['x']=x
    if y:o['y']=y
    return o
def ctx(b,w=390,h=844,th='light',init=None):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    if init is not None:pg.add_init_script(f"({MOCK})({json.dumps(init)})")
    return c,pg
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP)
    if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
    pg.wait_for_timeout(600)
def go(pg):pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(200)
def to_step4(pg):
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for i in range(4):pg.locator('#pane [data-a=dcEnd]').count() or (pg.click('#pane [data-a=dcGo][data-n="1"]'),pg.wait_for_timeout(120))  # 2026-12-19 #6：使っていない手順は出ないので、⑤に着いたら止める
def tap(pg,f):
    bb=pg.locator('#pane .scl').bounding_box();pg.mouse.click(bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2)
def ax(pg,k,f):  # どんな日？の線（k は x／y）の左端から f の位置を押す（0 → -1、0.5 → 0、1 → 1）
    bb=pg.locator(f'#pane .sca[data-k={k}]').bounding_box();pg.mouse.click(bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2);pg.wait_for_timeout(120)
def days(pg):return sorted([o for o in pg.evaluate(LS) if o['kind']=='day'],key=lambda o:o['id'])
def label(pg):return pg.locator('.datenav b').inner_text()
def head(pg):return pg.locator('.evhead').inner_text() if pg.locator('.evhead').count() else ''
def prev(pg):pg.click('.datenav .ib >> nth=0');pg.wait_for_timeout(150)
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- 1) 日をまたいで今日を閉じる ----
    c,pg=ctx(b);load(pg,base,'2026-12-31T23:59:00+09:00');to_step4(pg)
    pg.clock.run_for(3*60*1000);pg.wait_for_timeout(100)
    tap(pg,.5);pg.wait_for_timeout(150);ax(pg,'x',1)
    assert days(pg)==[dy('2026-12-31',50,1)],days(pg)  # 開いた日（12/31）に入る。1/1 には入らない
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(200);go(pg)
    assert label(pg)=='12月28日 〜 1月3日' and '12月31日（木）' in pg.locator('.exd').inner_text()
    pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150)
    assert label(pg)=='2027年1月' and 'この月はまだ評価がありません。' in pg.locator('#view').inner_text()
    assert pg.locator('#view [data-a=dcOpen]').count()==0  # 0時台は「今日を閉じる」を出さない
    prev(pg);assert label(pg)=='2026年12月' and pg.locator('#evchart .evpt').count()==1
    c.close()
    # ---- 2) 年末をまたぐ週・1月の先月 ----
    ds=[dy('2026-12-%02d'%i,80,1) for i in range(1,32)]+[dy('2027-01-%02d'%i,60,-1) for i in range(1,5)]
    c,pg=ctx(b);load(pg,base+ds,'2027-01-04T21:00:00+09:00');go(pg)
    assert label(pg)=='1月4日 〜 1月10日' and head(pg)=='点をつけた日 1日',head(pg)
    prev(pg);assert label(pg)=='12月28日 〜 1月3日' and pg.locator('#evchart .evpt').count()==7
    assert head(pg)=='平均71点。先週より少し低め。',head(pg)  # (80×4+60×3)/7＝71.4
    pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150)
    assert label(pg)=='2027年1月' and head(pg)=='平均60点。先月より少し低め。',head(pg)
    arc=pg.locator('.card:has(h2:text("これまでのまとめ")) .arc');assert arc.all_inner_texts()==['2026年12月\n平均80点'] and arc.first.locator('.evmini').count()==1
    c.close()
    # ---- 3) うるう年・月曜0時 ----
    ds=[dy('2028-02-%02d'%i,60,1 if i%2 else -1,1) for i in range(1,30)]
    c,pg=ctx(b);load(pg,base+ds,'2028-03-01T10:00:00+09:00');go(pg);pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150)
    prev(pg);assert label(pg)=='2028年2月'
    assert pg.locator('#evchart .evpt').count()==29 and pg.locator('#evchart rect[data-a=evSel]').count()==29 and pg.locator('#evmap circle[data-d]').count()==29
    assert pg.locator('#evchart polyline').count()==1
    c.close()
    c,pg=ctx(b);load(pg,base+[dy('2026-12-20',70,1)],'2026-12-21T00:00:30+09:00');go(pg)
    if label(pg)!='12月21日 〜 12月27日':pg.click('.datenav .ib >> nth=1');pg.wait_for_timeout(150)
    assert label(pg)=='12月21日 〜 12月27日' and 'この週はまだ評価がありません。' in pg.locator('#view').inner_text()
    prev(pg);assert head(pg)=='点をつけた日 1日' and pg.locator('#evchart .evpt[data-d="2026-12-20"]').count()==1  # 日曜は前の週
    c.close()
    # ---- 4) 平均の位置 ----
    c,pg=ctx(b);load(pg,base+[dy('2026-12-14',50,1),dy('2026-12-15',50,1),dy('2026-12-16',50,None,1),dy('2026-12-17',90),dy('2026-12-18',90)],'2026-12-18T21:30:00+09:00');go(pg)
    a=pg.locator('#evmap .evavg circle').first
    assert abs(float(a.get_attribute("cx"))-(150+2/3*.85*110))<.2 and abs(float(a.get_attribute("cy"))-(150-1/3*.85*110))<.2,(a.get_attribute('cx'),a.get_attribute('cy'))
    assert pg.locator('#evmap circle[data-d]').count()==3 and head(pg)=='平均66点。',head(pg)
    c.close()
    # ---- 5) 連打・シートの外で離す ----
    c,pg=ctx(b);load(pg,base,'2026-12-18T21:30:00+09:00');to_step4(pg)
    for i in range(20):tap(pg,i/19)
    pg.wait_for_timeout(200);assert days(pg)==[dy('2026-12-18',100)] and pg.locator('#pane .evv').inner_text()=='100点'
    for i in range(7):ax(pg,'y',1)  # 同じ所を何度押しても 1 のまま
    pg.wait_for_timeout(200);assert days(pg)==[dy('2026-12-18',100,None,1)],days(pg)
    bb=pg.locator('#pane .scl').bounding_box();pg.mouse.move(bb['x']+bb['width']*.8,bb['y']+22);pg.mouse.down()
    pg.mouse.move(bb['x']-200,bb['y']-400,steps=8);pg.mouse.up();pg.wait_for_timeout(200)
    assert pg.locator('#sh.open').count()==1 and days(pg)==[dy('2026-12-18',0,None,1)],days(pg)  # 外で離しても左端（0点）で保存・シートは閉じない
    c.close()
    # ---- 6) 読み込み：ありえない日付は落とす・取り消すと戻る ----
    c,pg=ctx(b);load(pg,base+[dy('2026-12-10',40,-1)],'2026-12-18T21:30:00+09:00')
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='importForm';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(200)
    imp=[dy('2026-12-10',90,1),dy('2028-02-29',70),dy('2027-02-29',70),dy('2026-13-01',70),{'id':'day:2026-12-11','kind':'day','date':'2026/12/11','sc':50}]
    pg.fill('#pane [name=j]',json.dumps({'app':'LIFELENS','v':1,'items':imp}));pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    t=pg.locator('#pane').inner_text();assert '1日の評価 2件' in t and '形式が正しくない 3件' in t,t
    pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(500)
    assert dy('2026-12-10',90,1) in days(pg)  # 同じ日は置き換わる（確認画面の文どおり）
    pg.click('#toast button');pg.wait_for_timeout(400)
    assert days(pg)==[dy('2026-12-10',40,-1)],days(pg)  # 取り消すと元に戻る
    c.close()
    # ---- 7) 改善案2のまね：過去の日を直す ----
    c,pg=ctx(b,init=base+[dy('2026-12-15',60,1)]);pg.clock.install(time='2026-12-18T21:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(800);go(pg)
    pg.locator('#evchart rect[data-d="2026-12-16"]').dispatch_event('click');pg.wait_for_timeout(150);pg.click('.exd [data-a=evEdit]');pg.wait_for_timeout(200)
    ax(pg,'x',0);pg.wait_for_timeout(200)
    assert pg.evaluate('window.__writes')==['day:2026-12-16'] and pg.locator('#sh.open').count()==1
    assert pg.evaluate("window.__docs.get('day:2026-12-16')")==dy('2026-12-16',None,-1)
    pg.click('#pane [data-a=close]');pg.wait_for_timeout(200);assert pg.locator('#evmap circle[data-d]').count()==2
    c.close()
    # ---- 8) iPhone SE（ホーム画面から：上の時計の帯ぶん低い）----
    for th in ['light','dark']:
        c,pg=ctx(b,375,647,th);load(pg,data,'2026-12-18T21:30:00+09:00');to_step4(pg)
        eb=pg.locator('#pane [data-a=dcEnd]').bounding_box();assert eb['y']+eb['height']<=647,eb
        pg.screenshot(path=f'tests/out/t31_se647_{th}.png')
        c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
