# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t35_slider_look.py）
# 1日の評価のスライダーの見た目（2026-12-18 社長「細い」「ずらしてる感じがない」→ docs/visual/スライダー.md）
#  1) 3本とも線の高さ12px・つまみ30px。真ん中の目盛り3×22pxが塗りの上
#  2) マウス：押すと .gr、なぞると .mv、離すと両方外れる（保存は今どおり）
#  3) 指：横になぞると .gr・.mv、離すと外れる。縦に動かしたら付かない
#  4) 軸が左へ伸びるときだけ .ng
#  5) iPhone SE（375×667）：入力前も3本入力後も「閉じる」が画面内、見出しの高さが変わらない（ライト・ダーク）
#  6) ダーク：線・つまみ・塗りの色がそろっている、つまみがシートの端で切れない。「直す」でも同じ見た目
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
def sel(k):return '#pane .scl' if k=='sc' else f'#pane .sca[data-k={k}]'
def at(pg,k,f):
    bb=pg.locator(sel(k)).bounding_box();return bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2
def tap(pg,k,f):x,y=at(pg,k,f);pg.mouse.click(x,y);pg.wait_for_timeout(300)
def cls(pg,k):return pg.locator(sel(k)).get_attribute('class').split()
def css(pg,q,p):return pg.evaluate("([q,p])=>getComputedStyle(document.querySelector(q))[p]",[q,p])
def var(pg,v):return pg.evaluate("v=>getComputedStyle(document.body).getPropertyValue(v).trim()",v)
def hds(pg):return [round(pg.locator('#pane .evb .hd').nth(i).bounding_box()['height'],1) for i in range(pg.locator('#pane .evb .hd').count())]
def look(pg,where):  # 3本の寸法
    assert pg.locator('#pane .scl,#pane .sca').count()==3,where
    for q in ['#pane .scl','#pane .sca[data-k=x]','#pane .sca[data-k=y]']:
        assert css(pg,q+' .tr','height')=='12px' and css(pg,q+' .tr','borderRadius')=='6px',(where,q)
        assert css(pg,q+' .fi','height')=='12px',(where,q)
        assert css(pg,q+' .kn','width')=='30px' and css(pg,q+' .kn','height')=='30px',(where,q)
        assert css(pg,q,'height')=='44px',(where,q)
    assert css(pg,'#pane .sca .md','width')=='3px' and css(pg,'#pane .sca .md','height')=='22px'
    assert int(css(pg,'#pane .sca .md','zIndex'))>0  # 塗りの上
with sync_playwright() as p:
    b=p.chromium.launch()
    for th in ['light','dark']:
        # ---- 1)・2)・4) 寸法・マウスのつかみ／なぞり・左へ ----
        c,pg=ctx(b,th=th);load(pg,base);to_step4(pg)
        look(pg,'今日を閉じる')
        x,y=at(pg,'sc',.4);pg.mouse.move(x,y);pg.mouse.down();pg.wait_for_timeout(200)
        assert 'gr' in cls(pg,'sc') and 'mv' not in cls(pg,'sc'),cls(pg,'sc')
        assert css(pg,'#pane .scl .kn','transform')!='none','つかんでもつまみが大きくならない'
        pg.mouse.move(x+40,y,steps=6);pg.wait_for_timeout(100)
        assert 'gr' in cls(pg,'sc') and 'mv' in cls(pg,'sc'),cls(pg,'sc')
        assert day(pg) is None,'なぞっている途中で保存された'
        pg.mouse.up();pg.wait_for_timeout(300)
        assert 'gr' not in cls(pg,'sc') and 'mv' not in cls(pg,'sc'),cls(pg,'sc')
        assert css(pg,'#pane .scl .kn','transform')=='none'
        assert day(pg) and day(pg)['sc']>=40,day(pg)
        # 押しただけ：.mv は付かず、離すと外れる
        tap(pg,'sc',.7);assert day(pg)['sc']==70 and not {'gr','mv'}&set(cls(pg,'sc'))
        # 軸：左なら .ng、右・真ん中なら外れる
        tap(pg,'x',.2);assert day(pg)['x']==-.6 and 'ng' in cls(pg,'x'),cls(pg,'x')
        assert css(pg,'#pane .sca[data-k=x] .fi','borderRadius')=='6px 0px 0px 6px'
        tap(pg,'x',.9);assert day(pg)['x']==.8 and 'ng' not in cls(pg,'x')
        assert css(pg,'#pane .sca[data-k=x] .fi','borderRadius')=='0px 6px 6px 0px'
        tap(pg,'x',.5);assert day(pg)['x']==0 and 'ng' not in cls(pg,'x')
        tap(pg,'y',.1);assert 'ng' in cls(pg,'y')
        # 6) 色：線は --ln、塗りは --acc、つまみは白（ダークでも）
        tov=lambda v:pg.evaluate("v=>{const d=document.createElement('i');d.style.color=v;document.body.append(d);const c=getComputedStyle(d).color;d.remove();return c}",v)
        assert css(pg,'#pane .scl .tr','backgroundColor')==tov(var(pg,'--ln'))
        assert css(pg,'#pane .scl .fi','backgroundColor')==tov(var(pg,'--acc'))
        assert css(pg,'#pane .sca .kn','backgroundColor')=='rgb(255, 255, 255)'
        # 端でつかんでも、つまみがシートの横からはみ出さない
        sh=pg.locator('#sh').bounding_box()
        for k,f in [('sc',0),('sc',1),('x',0),('x',1)]:
            x,y=at(pg,k,f);pg.mouse.move(x,y);pg.mouse.down();pg.wait_for_timeout(200)
            kb=pg.locator(sel(k)+' .kn').bounding_box()
            assert kb['x']>=sh['x'] and kb['x']+kb['width']<=sh['x']+sh['width'],(k,f,kb,sh)
            pg.mouse.up();pg.wait_for_timeout(250)
        pg.locator('#pane').screenshot(path=f'tests/out/t35_look_{th}.png')
        c.close()
        # 「直す」でも同じ見た目
        c,pg=ctx(b,th=th);load(pg,base)
        pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='evEdit';b.dataset.d='2026-12-17';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(300)
        look(pg,'直す')
        c.close()
        # ---- 3)・5) iPhone SE：指の操作と「閉じる」の位置 ----
        c,pg=ctx(b,375,667,th=th,touch=True);load(pg,base);to_step4(pg)
        cdp=c.new_cdp_session(pg)
        def ts(t,pts):cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':x,'y':y} for x,y in pts]})
        def end_ok():
            eb=pg.locator('#pane [data-a=dcEnd]').bounding_box();return eb['y']+eb['height']<=667,eb
        h0=hds(pg);ok,eb=end_ok();assert ok,('SE 入力前に閉じるが画面外',eb)
        assert all(abs(h-32)<.6 for h in h0),h0
        # 縦に動かしたら .gr は付かない
        x,y=at(pg,'x',.7);ts('touchStart',[(x,y)])
        for i in range(1,6):ts('touchMove',[(x,y-i*5)]);pg.wait_for_timeout(16)
        assert not {'gr','mv'}&set(cls(pg,'x')),cls(pg,'x')
        ts('touchEnd',[]);pg.wait_for_timeout(300);assert day(pg) is None
        # 横になぞる：途中は .gr・.mv、離すと外れて保存
        x2,_=at(pg,'x',.25);ts('touchStart',[(x,y)])
        for i in range(1,11):ts('touchMove',[(x+(x2-x)*i/10,y)]);pg.wait_for_timeout(16)
        assert {'gr','mv'}<=set(cls(pg,'x')),cls(pg,'x')
        ts('touchEnd',[]);pg.wait_for_timeout(300)
        assert not {'gr','mv'}&set(cls(pg,'x')) and day(pg)['x']==-.5,(cls(pg,'x'),day(pg))
        # 3本とも入れる → 取り消すが出ても見出しは伸びず、閉じるは画面内
        tap(pg,'sc',.8);tap(pg,'y',.6)
        assert pg.locator('#pane .evc').is_visible() and pg.locator('#pane .evca').is_visible()
        h1=hds(pg);assert h1==h0,('入力で見出しの高さが変わった',h0,h1)
        ok,eb=end_ok();assert ok,('SE 入力後に閉じるが画面外',eb)
        assert pg.evaluate("document.querySelector('#sh').scrollTop")==0
        # 取り消すの押せる範囲は 44px のまま
        assert pg.locator('#pane .evc').bounding_box()['height']>=44
        pg.screenshot(path=f'tests/out/t35_se_{th}.png')
        c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
