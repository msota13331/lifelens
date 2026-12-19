# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t34_day_axis_slider.py）
# 1日の評価「どんな日？」を2本の線にした（2026-12-18 社長の指示。十字のボタンから変更）
#  1) 線を押す・なぞる → x・y が -1〜1（0.05 きざみ）で保存。真ん中は 0。なぞっている途中は保存しない
#  2) 取り消す → 2本とも項目ごと消える（点もなければ記録ごと消える）。キー操作（未入力からは真ん中 0）
#  3) 指で縦になぞったときは保存しない（点数の線と同じ 8px の決まり）
#  4) 古いデータ（-1・1）がそのまま読める：線の端につまみ・地図の点も端
#  5) 地図：点は実際の位置。まったく同じ位置の日だけ少しずらす
#  6) 読み込み：1.5・"1" ははじく、0.35・0 は通る
import os,json
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
D='2026-12-18';ID='day:'+D;NOW='2026-12-18T21:30:00+09:00'
errs=[]
def ctx(b,w=390,h=844,th='light',touch=False):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,color_scheme=th,timezone_id='Asia/Tokyo',has_touch=touch);pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(600)
def to_step4(pg):
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for i in range(4):pg.locator('#pane [data-a=dcEnd]').count() or (pg.click('#pane [data-a=dcGo][data-n="1"], #pane form[data-f=dcw] button.pri'),pg.wait_for_timeout(150))  # 2026-12-19 #6：使っていない手順は出ないので、⑤に着いたら止める
def day(pg,i=ID):return next((o for o in pg.evaluate(LS) if o['id']==i),None)
def at(pg,k,f):  # 線 k（x／y）の左端から f の位置（つまみの半径ぶんの余白を除いた割合）
    bb=pg.locator(f'#pane .sca[data-k={k}]').bounding_box();return bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2
def tap(pg,k,f):x,y=at(pg,k,f);pg.mouse.click(x,y);pg.wait_for_timeout(150)
def sl(pg,k):return pg.locator(f'#pane .sca[data-k={k}]')
def dy(d,sc=None,x=None,y=None):
    o={'id':'day:'+d,'kind':'day','date':d}
    if sc is not None:o['sc']=sc
    if x is not None:o['x']=x
    if y is not None:o['y']=y
    return o
def go(pg):pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(200)
DOTS="Object.fromEntries([...document.querySelectorAll('#evmap circle[data-d]')].map(c=>[c.dataset.d,[(c.getAttribute('cx')-150)/110/.85,-(c.getAttribute('cy')-150)/110/.85]]))"
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- 1) 押す・なぞる・真ん中 ----
    for th in ['light','dark']:
        c,pg=ctx(b,th=th);load(pg,base);to_step4(pg)
        assert pg.locator('#pane [data-a=evW]').count()==0 and pg.locator('#pane .evx').count()==0,'十字のボタンが残っている'
        assert sl(pg,'x').count()==1 and sl(pg,'y').count()==1 and pg.locator('#pane .sca.no').count()==2  # まだ触っていない：つまみなし
        assert pg.locator('#pane .evax').inner_text().split()==['しんどい','楽しい','のんびり','いそがしい']
        assert pg.locator('#pane .sca .md').count()==2  # 真ん中の目盛り
        tap(pg,'x',.8);assert day(pg)=={'id':ID,'kind':'day','date':D,'x':.6},day(pg)
        assert 'no' not in sl(pg,'x').get_attribute('class') and 'no' in sl(pg,'y').get_attribute('class')
        assert sl(pg,'x').get_attribute('aria-valuetext')=='楽しい寄り 60%'
        tap(pg,'y',.5);assert day(pg)['y']==0,day(pg)  # 真ん中は 0 として保存
        assert sl(pg,'y').get_attribute('aria-valuetext')=='真ん中' and 'no' not in sl(pg,'y').get_attribute('class')
        tap(pg,'y',.1);assert day(pg)['y']==-.8
        # なぞる：途中は保存しない、離した位置で保存
        x,y=at(pg,'x',.3);pg.mouse.move(x,y);pg.mouse.down();pg.wait_for_timeout(50)
        x2,_=at(pg,'x',.15);pg.mouse.move(x2,y,steps=5);pg.wait_for_timeout(100)
        assert day(pg)['x']==.6,'なぞっている途中で保存された'
        assert sl(pg,'x').get_attribute('aria-valuetext')=='しんどい寄り 70%'
        pg.mouse.up();pg.wait_for_timeout(200);assert day(pg)['x']==-.7,day(pg)
        # 端（-1・1）
        bb=sl(pg,'x').bounding_box()
        pg.mouse.click(bb['x']+3,bb['y']+22);pg.wait_for_timeout(150);assert day(pg)['x']==-1
        pg.mouse.click(bb['x']+bb['width']-3,bb['y']+22);pg.wait_for_timeout(150);assert day(pg)['x']==1
        pg.locator('#pane').screenshot(path=f'tests/out/t34_axis_{th}.png')
        # ---- 2) 取り消す・キー ----
        tap(pg,'x',.5);assert day(pg)['x']==0
        pg.click('#pane [data-a=evAxClr]');pg.wait_for_timeout(150)
        assert day(pg) is None and pg.locator('#pane .sca.no').count()==2 and pg.locator('#pane .evca').is_hidden()
        x,y=pg.locator('#pane .scl').bounding_box()['x'],pg.locator('#pane .scl').bounding_box()['y']
        pg.mouse.click(x+14+(pg.locator('#pane .scl').bounding_box()['width']-28)*.7,y+22);pg.wait_for_timeout(150)
        tap(pg,'x',.9);pg.click('#pane [data-a=evAxClr]');pg.wait_for_timeout(150)
        assert day(pg)=={'id':ID,'kind':'day','date':D,'sc':70},day(pg)  # 点数は残る
        sl(pg,'y').focus();pg.keyboard.press('ArrowRight');pg.wait_for_timeout(100);assert day(pg)['y']==0  # 未入力からは真ん中
        pg.keyboard.press('ArrowRight');pg.keyboard.press('ArrowRight');pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(1300)
        assert day(pg)['y']==.05,day(pg)  # 小数の誤差が出ない
        pg.keyboard.press('Home');pg.wait_for_timeout(100);assert day(pg)['y']==-1
        pg.keyboard.press('End');pg.wait_for_timeout(100);assert day(pg)['y']==1
        assert pg.evaluate("document.activeElement.dataset.k")=='y','キーで操作したらフォーカスが外れた'
        # 閉じて開き直すと入れた状態で出る
        pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(200);to_step4(pg)
        assert sl(pg,'y').get_attribute('aria-valuetext')=='いそがしい寄り 100%' and 'no' in sl(pg,'x').get_attribute('class')
        c.close()
    # ---- 3) 指で縦になぞったら保存しない・横なら保存 ----
    c,pg=ctx(b,375,667,touch=True);load(pg,base);to_step4(pg)
    cdp=c.new_cdp_session(pg)
    def swipe(pts):
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':pts[0][0],'y':pts[0][1]}]})
        for x,y in pts[1:]:cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y}]});pg.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});pg.wait_for_timeout(400)
    x,y=at(pg,'x',.7);swipe([(x,y-i*6) for i in range(8)])
    assert day(pg) is None and 'no' in sl(pg,'x').get_attribute('class'),'縦になぞったのに保存された'
    x2,_=at(pg,'x',.25);swipe([(x+(x2-x)*i/10,y+i) for i in range(11)])
    assert day(pg)=={'id':ID,'kind':'day','date':D,'x':-.5},day(pg)
    assert pg.locator('#sh.open').count()==1
    eb=pg.locator('#pane [data-a=dcEnd]').bounding_box();assert eb['y']+eb['height']<=667,('SEで閉じるが画面の外',eb)
    c.close()
    # ---- 4) 古いデータ（-1・1）がそのまま読める ----
    old=[dy(D,70,1,-1),dy('2026-12-15',60,-1),dy('2026-12-16',None,None,1),dy('2026-12-17',50,.33,.35)]
    c,pg=ctx(b);load(pg,base+old);to_step4(pg)
    assert sl(pg,'x').get_attribute('aria-valuetext')=='楽しい寄り 100%' and sl(pg,'y').get_attribute('aria-valuetext')=='のんびり寄り 100%'
    assert pg.evaluate("getComputedStyle(document.querySelector('#pane .sca[data-k=x]')).getPropertyValue('--v').trim()")=='100'
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(200)
    assert sorted(pg.evaluate(LS),key=lambda o:o['id'])==sorted(base+old,key=lambda o:o['id']),'開いただけでデータが変わった'
    # ---- 5) 地図：実際の位置。片方だけの日はない方を 0 ----
    go(pg);d=pg.evaluate(DOTS)
    near=lambda a,b:abs(a[0]-b[0])<.01 and abs(a[1]-b[1])<.01
    assert near(d['2026-12-18'],(1,-1)) and near(d['2026-12-15'],(-1,0)) and near(d['2026-12-16'],(0,1)),d
    assert near(d['2026-12-17'],(.35,.35)),d  # 0.33 は 0.35 として読む（データは書きかえない）
    assert day(pg,'day:2026-12-17')['x']==.33
    pg.locator('#evmap circle[data-d="2026-12-17"]').dispatch_event('click');pg.wait_for_timeout(150)
    assert pg.locator('.exd').inner_text().split('\n')[1]=='50点 · 楽しい寄り・いそがしい寄り',pg.locator('.exd').inner_text()
    assert pg.locator('#evmap circle[data-d="2026-12-17"]').get_attribute('fill')=='#2f7fd6'
    c.close()
    # 真ん中（0,0）の日も地図に出る。まったく同じ位置の日だけ少しずらす（重ならない）
    same=[dy('2026-12-14',60,0,0),dy('2026-12-15',60,0,0),dy('2026-12-16',60,.5,.5),dy('2026-12-17',60,.55,.5)]
    c,pg=ctx(b);load(pg,base+same);go(pg);d=pg.evaluate(DOTS)
    assert len(d)==4 and near(d['2026-12-14'],(0,0)) and not near(d['2026-12-15'],(0,0)),d
    assert near(d['2026-12-16'],(.5,.5)) and near(d['2026-12-17'],(.55,.5)),d  # 近いだけの点はずらさない
    assert pg.locator('#evmap .evavg').count()==1
    c.close()
    # ---- 6) 読み込み ----
    imp=[dy('2026-12-01',50,.35,-.2),dy('2026-12-02',None,0),dy('2026-12-03',None,1.5),dy('2026-12-04',None,None,'1'),dy('2026-12-05',None,None,-1.05)]
    c,pg=ctx(b);load(pg,base)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='importForm';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(200)
    pg.fill('#pane [name=j]',json.dumps({'app':'LIFELENS','v':1,'items':imp}));pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    t=pg.locator('#pane').inner_text();assert '1日の評価 2件' in t and '形式が正しくない 3件' in t,t
    pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(500)
    assert day(pg,'day:2026-12-01')==imp[0] and day(pg,'day:2026-12-02')==imp[1] and day(pg,'day:2026-12-03') is None
    c.close()
    # ---- サンプル：点がばらけている ----
    c,pg=ctx(b);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(600);go(pg);pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150)
    d=pg.evaluate(DOTS);assert len(d)>=5 and len({(round(v[0],2),round(v[1],2)) for v in d.values()})==len(d),d
    c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
