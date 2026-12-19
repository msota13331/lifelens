# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t30_day_eval_fixes.py）
# 1日の評価 レビューの直し（2026-12-18）
#  1) 点数の線：指が縦に10px以上動いたら保存しない（シートに任せる）。ほとんど動かさずに離す・横になぞるときだけ保存
#  2) バックアップの読み込み：null の項目は取り除く、3つとも無い記録は読み込まない。null 入りの古い記録でも「全部外す」で消える
#  3) 矢印キーは改善案2への書き込みを少しまとめる（すぐ書く操作のあとに古い中身で上書きしない）
#  4) QA の指摘：◎・○は押せない飾り（下の点を押せる）、今日より先の day は数えない、週の › は今週で止まる、地図の点・月の線グラフの押せる範囲
import os,json
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
D='2026-12-18';ID='day:'+D;NOW='2026-12-18T21:30:00+09:00'
errs=[]
MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]
def ctx(b,w=375,h=667,init=None,touch=False):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,timezone_id='Asia/Tokyo',has_touch=touch);pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    if init is not None:pg.add_init_script(f"({MOCK})({json.dumps(init)})")
    return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(600)
def to_step4(pg):
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for i in range(4):pg.locator('#pane [data-a=dcEnd]').count() or (pg.click('#pane [data-a=dcGo][data-n="1"]'),pg.wait_for_timeout(150))  # 2026-12-19 #6：使っていない手順は出ないので、⑤に着いたら止める
def day(pg):return next((o for o in pg.evaluate(LS) if o['id']==ID),None)
def at(pg,f):
    bb=pg.locator('#pane .scl').bounding_box();return bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2
def ax(pg,k,f):  # どんな日？の線（k は x／y）の左端から f の位置を押す（0 → -1、0.5 → 0、1 → 1）
    bb=pg.locator(f'#pane .sca[data-k={k}]').bounding_box();pg.mouse.click(bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2);pg.wait_for_timeout(120)
def swipe(pg,cdp,pts,mid=None):  # 指で pts の順に動かす。mid は途中（離す前）に呼ぶ確認
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':pts[0][0],'y':pts[0][1]}]})
    for x,y in pts[1:]:cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y}]});pg.wait_for_timeout(16)
    r=mid() if mid else None
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});pg.wait_for_timeout(400);return r
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- 1) 指の動き（iPhone SE） ----
    c,pg=ctx(b,touch=True);load(pg,base);to_step4(pg);cdp=c.new_cdp_session(pg)
    assert pg.evaluate("getComputedStyle(document.querySelector('#pane .scl')).touchAction")=='pan-y'
    x,y=at(pg,.6)
    # 下に引く：保存しない、点も出さない、シートは指について動く（離すと戻る）
    tr=swipe(pg,cdp,[(x,y+i*6) for i in range(11)],lambda:(pg.evaluate("getComputedStyle(document.querySelector('#pane')).transform"),pg.locator('#pane .evv').inner_text()))
    assert day(pg) is None,('縦に動かしたのに保存された',day(pg))
    assert tr[0] not in('none',''),('線の上から引いてもシートが動かない',tr)
    assert tr[1]=='—点' and pg.locator('#pane .evv').inner_text()=='—点'
    assert pg.locator('#sh.open').count()==1
    # 上に動かす（スクロールのつもり）：保存しない
    swipe(pg,cdp,[(x,y-i*5) for i in range(9)]);assert day(pg) is None
    # 斜め下でも縦が大きければ保存しない
    swipe(pg,cdp,[(x+i*2,y+i*4) for i in range(6)]);assert day(pg) is None
    # 縦に9px（シートが動き出す8pxを越える）：保存しない
    swipe(pg,cdp,[(x,y),(x,y+3),(x,y+6),(x,y+9)]);assert day(pg) is None,('9px 縦に動かしたのに保存された',day(pg))
    # ほとんど動かさずに離す（4px）：その位置で保存
    swipe(pg,cdp,[(x,y),(x+2,y+2),(x+3,y+4)]);assert day(pg)['sc']==60,day(pg)
    # そのまま触って離す
    x2,_=at(pg,.25);swipe(pg,cdp,[(x2,y)]);assert day(pg)['sc']==25,day(pg)
    # 横になぞってから少し縦にぶれても保存（横を先に決めたら縦は気にしない）
    xa,_=at(pg,.2);xb,_=at(pg,.8);swipe(pg,cdp,[(xa+(xb-xa)*i/10,y+(0 if i<3 else (i-2)*3)) for i in range(11)]);assert day(pg)['sc']==80,day(pg)
    # 縦に動かして取りやめたら、元の点（80）の表示に戻る
    swipe(pg,cdp,[(x2,y+i*6) for i in range(8)]);assert day(pg)['sc']==80 and pg.locator('#pane .evv').inner_text()=='80点'
    # マウスはこれまでどおり（押した瞬間に点、離して保存）
    xm,ym=at(pg,.4);pg.mouse.click(xm,ym);pg.wait_for_timeout(150);assert day(pg)['sc']==40
    c.close()
    # ---- 2) バックアップの null ----
    imp=[{'id':'day:2026-12-10','kind':'day','date':'2026-12-10','sc':None,'x':1,'y':None},
         {'id':'day:2026-12-11','kind':'day','date':'2026-12-11','sc':70,'x':None},
         {'id':'day:2026-12-12','kind':'day','date':'2026-12-12','sc':None,'x':None,'y':None},
         {'id':'day:2026-12-13','kind':'day','date':'2026-12-13'}]
    c,pg=ctx(b);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(600)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='importForm';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(200)
    pg.fill('#pane [name=j]',json.dumps(base+imp));pg.click('#pane form button.pri');pg.wait_for_timeout(400)
    t=pg.locator('#pane').inner_text();assert '1日の評価 2件' in t and '形式が正しくない 2件' in t,t
    pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(800)
    by={o['id']:o for o in pg.evaluate(LS)}
    assert by['day:2026-12-10']=={'id':'day:2026-12-10','kind':'day','date':'2026-12-10','x':1},by['day:2026-12-10']
    assert by['day:2026-12-11']=={'id':'day:2026-12-11','kind':'day','date':'2026-12-11','sc':70},by['day:2026-12-11']
    assert 'day:2026-12-12' not in by and 'day:2026-12-13' not in by
    c.close()
    # null 入りの古い記録：どんな日？を取り消すと記録ごと消える。null 以外の項目は変えない
    old=[{'id':ID,'kind':'day','date':D,'sc':None,'x':None,'y':1}]
    c,pg=ctx(b);load(pg,base+old);to_step4(pg)
    assert pg.locator('#pane .evv').inner_text()=='—点' and pg.locator('#pane .sca:not(.no)').count()==1
    pg.click('#pane [data-a=evAxClr]');pg.wait_for_timeout(150)
    assert day(pg) is None,('null の項目が残って記録が消えない',day(pg))
    c.close()
    c,pg=ctx(b);load(pg,base+[{'id':ID,'kind':'day','date':D,'sc':None,'x':-1}]);to_step4(pg)
    ax(pg,'y',1)
    assert day(pg)=={'id':ID,'kind':'day','date':D,'x':-1,'y':1},day(pg)
    c.close()
    # ---- 3) 矢印キーはまとめて書く（改善案2のまね） ----
    c,pg=ctx(b,init=base+[{'id':ID,'kind':'day','date':D,'sc':50}]);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    to_step4(pg);pg.focus('#pane .scl')
    for i in range(5):pg.keyboard.press('ArrowRight');pg.wait_for_timeout(60)
    assert pg.evaluate('window.__writes')==[],'矢印キーのたびに書き込んだ'
    assert pg.locator('#pane .evv').inner_text()=='75点'
    pg.wait_for_timeout(1300);assert pg.evaluate('window.__writes')==[ID] and pg.evaluate("window.__docs.get('%s').sc"%ID)==75
    # 矢印のすぐあとに取り消す：消したものが後から戻らない
    pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(60);pg.click('#pane [data-a=evClr]');pg.wait_for_timeout(1300)
    assert pg.evaluate("window.__docs.has('%s')"%ID) is False,'取り消したのに後から書き戻された'
    assert pg.evaluate('window.__writes')[-1]=='-'+ID
    # まとめ書きを待っている間にページを閉じる／裏に回す → すぐ書く
    n0=len(pg.evaluate('window.__writes'));pg.focus('#pane .scl');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(60)
    assert len(pg.evaluate('window.__writes'))==n0
    pg.evaluate("dispatchEvent(new Event('pagehide'))");pg.wait_for_timeout(100)
    wr=pg.evaluate('window.__writes');assert len(wr)==n0+1 and wr[-1]==ID,('閉じるときに書き出されない',wr)
    pg.wait_for_timeout(1100);assert len(pg.evaluate('window.__writes'))==n0+1,'閉じたあとにもう一度書いた'
    pg.keyboard.press('ArrowRight');pg.wait_for_timeout(60);sc=pg.evaluate("window.__docs.get('%s').sc"%ID)
    pg.evaluate("()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}");pg.wait_for_timeout(100)
    assert pg.evaluate("window.__docs.get('%s').sc"%ID)==sc+5,'裏に回ったときに書き出されない'
    pg.evaluate("()=>{delete document.hidden}")
    # Home・End はすぐ書く
    pg.focus('#pane .scl');pg.keyboard.press('End');pg.wait_for_timeout(200);assert pg.evaluate("window.__docs.get('%s').sc"%ID)==100
    c.close()
    # ---- 4) QA の指摘（ふりかえり → 1日の評価） ----
    def dy(d,sc=None,x=None,y=None):
        o={'id':'day:'+d,'kind':'day','date':d}
        if sc is not None:o['sc']=sc
        if x:o['x']=x
        if y:o['y']=y
        return o
    def go(pg):pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(200)
    def top(pg,x,y):return pg.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y),t=e&&e.closest('[data-d]');return t?t.dataset.d:''}",[x,y])
    # B1：毎日「楽しい」だけ（先週も同じ）→ ◎・○が重なっても点を押せる。◎はアクセント色のまま
    arr=base+[dy('2026-12-0%d'%i,50,1) for i in (7,8,9)]+[dy('2026-12-1%d'%i,60,1) for i in (4,5,6)]
    c,pg=ctx(b,390,844);load(pg,arr);go(pg)
    assert pg.locator('#evmap .evavg').count()==1 and pg.locator('#evmap .evprev').count()==1
    assert pg.evaluate("getComputedStyle(document.querySelector('#evmap .evavg')).pointerEvents")=='none'
    assert pg.evaluate("getComputedStyle(document.querySelector('#evmap .evprev')).pointerEvents")=='none'
    assert pg.locator('#evmap .evavg circle').first.get_attribute('stroke')=='var(--acc)'
    for d in ['2026-12-14','2026-12-15','2026-12-16']:
        bb=pg.locator(f'#evmap circle[data-d="{d}"]').bounding_box();cx,cy=bb['x']+bb['width']/2,bb['y']+bb['height']/2
        assert top(pg,cx,cy)==d,(d,top(pg,cx,cy))
    # B5：点の見た目（半径4.5。2026-12-19 #14 で 3.6 から）、少し外を押しても選べる（ほかの点のない左へ 10px）
    o=pg.locator('#evmap circle[data-d="2026-12-14"]');assert o.get_attribute('r')=='4.5'
    bb=o.bounding_box();pg.mouse.click(bb['x']+bb['width']/2-10,bb['y']+bb['height']/2);pg.wait_for_timeout(200)
    assert pg.locator('#evmap circle[data-d="2026-12-14"]').get_attribute('r')=='5.6','点の少し外を押しても選べない'
    # B4：週の › は今週で止まる。スワイプでも先へ行かない。‹ で戻れば › は押せる
    nx=pg.locator('.datenav .ib >> nth=1');assert nx.is_disabled()
    lab=pg.locator('.datenav b').inner_text();bb=pg.locator('#evmap').bounding_box()
    pg.mouse.move(bb['x']+bb['width']*.8,bb['y']+bb['height']*.9);pg.mouse.down();pg.mouse.move(bb['x']+bb['width']*.2,bb['y']+bb['height']*.9,steps=8);pg.mouse.up();pg.wait_for_timeout(200)
    assert pg.locator('.datenav b').inner_text()==lab,'スワイプで今週より先へ進んだ'
    pg.click('.datenav .ib >> nth=0');pg.wait_for_timeout(200);assert not pg.locator('.datenav .ib >> nth=1').is_disabled()
    pg.click('.datenav .ib >> nth=1');pg.wait_for_timeout(200);assert pg.locator('.datenav b').inner_text()==lab
    # B5：月の線グラフの両端の帯は枠の端まで
    pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(200)
    r0=pg.locator('#evchart rect[data-a=evSel]').first;assert r0.get_attribute('x')=='0.0' and r0.get_attribute('data-d')=='2026-12-01'
    c.close()
    # B2：今日より先の day は一文・地図に入れない。データは消さない
    fut=[dy('2026-12-19',100,-1,-1),dy('2026-12-20',100,-1,-1)]
    c,pg=ctx(b,390,844);load(pg,base+[dy('2026-12-1%d'%i,50,1) for i in (4,5,6)]+fut);go(pg)
    assert pg.locator('.evhead').inner_text()=='平均50点。' and pg.locator('#evmap circle[data-d]').count()==3
    pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(200);assert pg.locator('.evhead').inner_text()=='平均50点。'
    by={o['id']:o for o in pg.evaluate(LS)};assert all(by.get(o['id'])==o for o in fut),'先の日付の記録が消えた'
    c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
