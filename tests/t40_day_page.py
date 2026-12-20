# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t40_day_page.py）
# その日のページ（docs/specs/その日のページ.md 8章）
#  時刻は 2026-12-19 20:00 に固定。12-14 に全部、12-15 は支出だけ、12-16 は何もなし。下限は評価のある 12-08
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
NOW='2026-12-19T20:00:00+09:00'
L14=DN('2026-12-14')*1440
DATA=[{'id':'settings','kind':'settings','startAt':DN('2026-12-10')*1440},
 {'id':'day:2026-12-08','kind':'day','date':'2026-12-08','sc':60},
 {'id':'day:2026-12-14','kind':'day','date':'2026-12-14','sc':80,'x':0.35,'y':0.6},
 {'id':'e1','kind':'entry','a':L14,'b':L14+420,'cat':'sleep','title':'睡眠'},
 {'id':'e2','kind':'entry','a':L14+480,'b':L14+970,'cat':'work','title':'仕事'},
 {'id':'e3','kind':'entry','a':L14+1000,'b':L14+1090,'cat':'life','title':'食事'},
 {'id':'e4','kind':'entry','a':L14+1100,'b':L14+1160,'cat':'move','title':'移動'},
 {'id':'x1','kind':'tx','date':'2026-12-14','amt':850,'type':'out','mc':'food','memo':'ランチ','fixed':False},
 {'id':'x2','kind':'tx','date':'2026-12-14','amt':630,'type':'out','mc':'food','memo':'コンビニ','fixed':False},
 {'id':'x3','kind':'tx','date':'2026-12-14','amt':200,'type':'out','mc':'food','memo':'','fixed':False},
 {'id':'w:2026-12-14','kind':'w','date':'2026-12-14','kg':62.4},
 {'id':'wo1','kind':'wo','date':'2026-12-14','ex':[{'n':'ベンチプレス','sets':[{'kg':40,'r':10}]}]},
 {'id':'x4','kind':'tx','date':'2026-12-15','amt':500,'type':'out','mc':'food','memo':'昼','fixed':False}]
ALLOWED=['時間','お金','からだ','支出','体重','トレーニング','直す','予定と実際をくわしく','記録はありません']
LSALL="JSON.stringify(Object.entries(localStorage).sort())"
errs=[]
# 改善案2の保存（Claude のDB）をまねする（t23 と同じ）
MOCK="""(init)=>{const docs=new Map((init||[]).map(o=>[o.id,JSON.parse(JSON.stringify(o))]));const L=[];let t=null;
const fire=()=>{clearTimeout(t);t=setTimeout(()=>{const snap={docs:[...docs.values()].map(o=>({data:()=>JSON.parse(JSON.stringify(o))})),metadata:{fromCache:false}};L.forEach(cb=>cb(snap))},5)};
window.__docs=docs;window.__writes=[];
const db={collection:p=>({onSnapshot:(cb,er)=>{L.push(cb);fire();return()=>{}}}),doc:p=>{const id=p.split('/').pop();return{set:async o=>{window.__writes.push(id);docs.set(id,JSON.parse(JSON.stringify(o)));fire()},delete:async()=>{window.__writes.push('-'+id);docs.delete(id);fire()}}}};
window.claude={use:async n=>n==='db'?db:n==='user'?{id:async()=>'u1'}:n==='downloads'?{save:async o=>{window.__dl=o}}:null}}"""
def ctx(b,w=390,h=844,init=None,th='light'):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,timezone_id='Asia/Tokyo',color_scheme=th,has_touch=True,is_mobile=True);pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    if init is not None:pg.add_init_script(f"({MOCK})({json.dumps(init)})")
    return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(700)
def press(pg,a,**ds):  # 画面にないボタンを押したことにする
    pg.evaluate("([a,ds])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,ds);document.body.append(b);b.click();b.remove()}",[a,ds]);pg.wait_for_timeout(300)
def cur(pg):return pg.evaluate("(document.querySelector('#pane #dpg')||{dataset:{}}).dataset.d||null")
def isopen(pg):return pg.evaluate("document.querySelector('#sh').classList.contains('open')")
def touch(c,pg):  # t10 と同じ CDP のタッチ。横にも縦にも引ける
    cdp=c.new_cdp_session(pg)
    def drag(x0,y0,x1,y1,steps=10):
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y0}]})
        for i in range(1,steps+1):
            cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/steps,'y':y0+(y1-y0)*i/steps}]});pg.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});pg.wait_for_timeout(400)
    return drag
def hswipe(drag,pg,dx):
    bx=pg.locator('#pane #dpsw').bounding_box();y=bx['y']+bx['height']/2;x=195-dx/2
    drag(x,y,x+dx,y)
def page_open(pg,d):  # 評価の「この日を見る ›」と同じ道（act.dayPage）で開く
    press(pg,'dayPage',d=d)
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- 中身と順番 ----
    c,pg=ctx(b);load(pg,DATA)
    assert pg.evaluate("dpLo()")=='2026-12-08','下限が最も古い評価の日になっていない'
    page_open(pg,'2026-12-14');assert cur(pg)=='2026-12-14'
    order=pg.evaluate("""()=>[...document.querySelectorAll('#dpg .datenav,#dpg .dpln,#dpg h3.subh,#dpg .acts')].map(e=>e.classList.contains('subh')?e.textContent:e.className)""")
    assert order==['datenav','dpln num','時間','お金','からだ','acts'],order
    t=pg.locator('#pane').inner_text()
    assert pg.locator('#pane .dpln').inner_text()=='80点 · 楽しい寄り・いそがしい寄り',t
    li=pg.locator('#pane .dptm li').all_inner_texts();li=[x.replace('\n',' ').strip() for x in li]
    assert li==['仕事 8時間10分','生活 1時間30分','運動 1時間'],li
    assert '睡眠' not in pg.locator('#pane .dptm ul').inner_text()
    assert pg.evaluate("daySum('2026-12-14').top3[0][1]")==490
    assert pg.evaluate("dayLine('2026-12-14').top")==['work',490],'dayLine と時間の数字が違う'  # dayLine と同じ取り方
    assert '¥1,680' in pg.locator('#pane .dpmo').inner_text()
    assert 'ランチ ¥850 · コンビニ ¥630' in t,t
    assert '体重 62.4 kg · トレーニング' in t,t
    assert '写真' not in t
    for w in ['点','寄り','月','日','¥','kg','時間','分','‹','›']:t=t.replace(w,'')
    print('ページの文字',t.split())
    # sumOff のとき点だけ
    pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));a.find(o=>o.id==='settings').sumOff=1;localStorage.setItem('lifelens-v1',JSON.stringify(a))}");pg.reload();pg.wait_for_timeout(700)
    page_open(pg,'2026-12-14');assert pg.locator('#pane .dpln').inner_text()=='80点'
    c.close()
    c,pg=ctx(b);load(pg,DATA)
    page_open(pg,'2026-12-15')
    assert pg.evaluate("[...document.querySelectorAll('#dpg h3.subh')].map(e=>e.textContent)")==['お金']
    assert pg.locator('#pane .dpln').count()==0 and pg.locator('#pane .dptm').count()==0
    page_open(pg,'2026-12-16')
    assert pg.locator('#pane h3.subh').count()==0 and pg.locator('#pane .dpln').count()==0
    assert pg.locator('#pane p',has_text='記録はありません').count()==1
    # ---- 移る（‹ ›・スワイプ・未来と下限） ----
    page_open(pg,'2026-12-14')
    pg.click('#pane [aria-label=前の日]');pg.wait_for_timeout(200);assert cur(pg)=='2026-12-13'
    pg.click('#pane [aria-label=次の日]');pg.wait_for_timeout(200);pg.click('#pane [aria-label=次の日]');pg.wait_for_timeout(200);assert cur(pg)=='2026-12-15'
    drag=touch(c,pg)
    hswipe(drag,pg,80);assert cur(pg)=='2026-12-14',cur(pg)   # 右へ → 前の日
    hswipe(drag,pg,-80);assert cur(pg)=='2026-12-15',cur(pg)  # 左へ → 次の日
    hswipe(drag,pg,40);assert cur(pg)=='2026-12-15'           # 短いと動かない
    page_open(pg,'2026-12-19')
    assert pg.locator('#pane [aria-label=次の日]').is_disabled() and not pg.locator('#pane [aria-label=前の日]').is_disabled()
    hswipe(drag,pg,-80);assert cur(pg)=='2026-12-19','今日から明日へ行けた'
    page_open(pg,'2026-12-08')
    assert pg.locator('#pane [aria-label=前の日]').is_disabled(),'下限の日で ‹ が押せる'
    hswipe(drag,pg,80);assert cur(pg)=='2026-12-08','下限より前へ行けた'
    page_open(pg,'2026-12-25');assert cur(pg)=='2026-12-08','未来の日のページが開いた'
    bx=pg.locator('#pane').bounding_box();drag(195,bx['y']+12,195,bx['y']+260);assert not isopen(pg),'縦に引いて閉じない'
    c.close()
    # ---- 1日の評価の「この日を見る ›」 ----
    c,pg=ctx(b);load(pg,DATA)
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(200);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(300)
    assert '12月14日' in pg.locator('#view .exd').inner_text()  # 今週で点のある最後の日（12-14）が選ばれている
    pg.click('#view [data-a=dayPage]:text("この日を見る")');pg.wait_for_timeout(300)
    assert cur(pg)=='2026-12-14' and pg.locator('nav [data-tab=review].on').count()==1 and pg.locator('#view .exd').count()==1,'評価からページが開かない／後ろの画面が変わった'
    c.close()
    # ---- 月のカレンダーの入口 ----
    c,pg=ctx(b);load(pg,DATA)
    pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300)
    def pick(d):pg.click(f'[data-a=pick][data-d="{d}"]');pg.wait_for_timeout(300)
    pick('2026-12-14');assert cur(pg)=='2026-12-14','カレンダーの過去の日でページが出ない'
    assert pg.locator('#dayv').count()==0,'後ろが1日の画面になった'
    pg.click('#sh .bd',position={'x':10,'y':10});pg.wait_for_timeout(300);assert not isopen(pg) and pg.locator('.calm').count()==1  # 閉じるとカレンダー
    pick('2026-12-19');assert cur(pg)=='2026-12-19' and pg.locator('#dayv').count()==0,'今日のマスでページにならない'  # 2026-12-20 社長：今日もまずページ
    pg.keyboard.press('Escape');pg.wait_for_timeout(300)
    for d in ['2026-12-25','2026-12-07']:
        if pg.locator('#dayv').count():pg.click('[data-a=calBack]');pg.wait_for_timeout(200)
        pick(d);assert pg.locator('#dayv').count()==1 and not isopen(pg),d+' で1日の画面にならない'
        assert pg.locator('[data-a=dpRet]').count()==0,'カレンダーから直接開いたのに ‹ 戻る が出た'
    # 週の帯で過去の日を押してもページは出ない（今のまま）
    pg.click('[data-a=calToday]');pg.wait_for_timeout(200);pg.click('#wkstrip [data-a=pick][data-d="2026-12-14"]');pg.wait_for_timeout(300)
    assert not isopen(pg) and pg.locator('#dayv').count()==1,'週の帯でページが開いた'
    # ---- 予定と実際をくわしく › と ‹ 戻る ----
    pg.click('[data-a=calBack]');pg.wait_for_timeout(200);pick('2026-12-14')
    pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300)
    assert not isopen(pg) and pg.locator('#dayv').count()==1 and pg.locator('[data-a=dpRet]').count()==1
    assert pg.locator('[data-a=calBack]').count()==0,'‹ 戻る のときに「‹ 12月」も出ている'  # 2026-12-20 案B：上の行は1段
    pg.click('[data-a=dpRet]');pg.wait_for_timeout(300);assert cur(pg)=='2026-12-14' and pg.locator('#dayv').count()==0,'‹ 戻る で月のカレンダー＋ページに戻らない'  # 2026-12-20 社長の感想：戻ったら来た所（月のカレンダー）
    pg.keyboard.press('Escape');pg.wait_for_timeout(400);assert not isopen(pg) and pg.locator('#dayv').count()==0 and pg.locator('[data-a=dpRet]').count()==0,'閉じたあと月のカレンダーにならない'
    pick('2026-12-14')
    def to_ret():
        pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300);assert pg.locator('[data-a=dpRet]').count()==1
    to_ret();pg.click('nav [data-tab=today]');pg.wait_for_timeout(200);pg.click('nav [data-tab=plan]');pg.wait_for_timeout(200)
    assert pg.locator('[data-a=dpRet]').count()==0,'ほかのタブで ‹ 戻る が消えない'
    pg.click('[data-a=calBack]');pg.wait_for_timeout(200);pick('2026-12-14');to_ret();pg.click('[data-a=calToday]');pg.wait_for_timeout(200);assert pg.locator('[data-a=dpRet]').count()==0,'「今日」で ‹ 戻る が消えない'
    pg.click('[data-a=calBack]');pg.wait_for_timeout(200);pick('2026-12-14');to_ret();pg.click('#wkstrip [data-a=pick][data-d="2026-12-15"]');pg.wait_for_timeout(200);assert pg.locator('[data-a=dpRet]').count()==0,'週の帯で別の日にしても消えない'
    # ---- 直す → 閉じるとページに戻る ----
    pg.click('[data-a=calBack]');pg.wait_for_timeout(200);pick('2026-12-14')
    pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(300);assert cur(pg) is None and pg.locator('#pane [data-evbox]').count()==1
    bb=pg.locator('#pane .scl').bounding_box();pg.mouse.click(bb['x']+14+(bb['width']-28)*.4,bb['y']+bb['height']/2);pg.wait_for_timeout(200)  # 点を 40 に（t27 と同じ押し方）
    sc=[o for o in json.loads(pg.evaluate("localStorage.getItem('lifelens-v1')")) if o['id']=='day:2026-12-14'][0]['sc']
    pg.click('#pane [data-a=close]');pg.wait_for_timeout(300)
    assert cur(pg)=='2026-12-14','直すを閉じてページに戻らない'
    assert pg.locator('#pane .dpln').inner_text().startswith(f'{sc}点'),(sc,pg.locator('#pane .dpln').inner_text())
    assert sc==40,sc
    drag=touch(c,pg);pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(300)
    bx=pg.locator('#pane').bounding_box();drag(195,bx['y']+12,195,bx['y']+260);assert cur(pg)=='2026-12-14','直すを下に引いて閉じてページに戻らない'
    pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(300);pg.keyboard.press('Escape');pg.wait_for_timeout(300);assert cur(pg)=='2026-12-14'
    pg.click('#sh .bd',position={'x':10,'y':10});pg.wait_for_timeout(300);assert not isopen(pg)
    # 1日の評価の画面の「直す」は閉じるだけ
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(200);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(300)
    pg.click('#view [data-a=evEdit]');pg.wait_for_timeout(300);pg.click('#pane [data-a=close]');pg.wait_for_timeout(300)
    assert not isopen(pg),'評価の画面の直すを閉じたらページが開いた'
    pg.click('#view [data-a=dayPage]:text("この日を見る")');pg.wait_for_timeout(300);bx=pg.locator('#pane').bounding_box();drag(195,bx['y']+12,195,bx['y']+260)
    assert not isopen(pg) and pg.locator('#view .exd').count()==1,'閉じると1日の評価の画面に戻らない'
    c.close()
    # ---- データを守る：開く・‹ ›・スワイプ・閉じる で localStorage が1文字も変わらない ----
    def walk(c,pg):
        drag=touch(c,pg);pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-14"]');pg.wait_for_timeout(300);assert cur(pg)=='2026-12-14'
        pg.click('#pane [aria-label=前の日]');pg.wait_for_timeout(150);pg.click('#pane [aria-label=次の日]');pg.wait_for_timeout(150)
        pg.click('#pane [aria-label=次の日]');pg.wait_for_timeout(150);hswipe(drag,pg,80);hswipe(drag,pg,-80)
        pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300);pg.click('[data-a=dpRet]');pg.wait_for_timeout(300);assert isopen(pg)
        pg.click('#sh .bd',position={'x':10,'y':10});pg.wait_for_timeout(300);assert not isopen(pg)
        # 下に引いて閉じる・Escape で閉じる（ページそのもの）
        if pg.locator('#dayv').count():pg.click('nav [data-tab=plan]');pg.wait_for_timeout(200)  # ‹ 戻る のときは「‹ 12月」がないので予定タブで月へ
        pg.click('[data-a=pick][data-d="2026-12-14"]');pg.wait_for_timeout(300);assert cur(pg)=='2026-12-14'
        bx=pg.locator('#pane').bounding_box();drag(195,bx['y']+12,195,bx['y']+260);assert not isopen(pg),'下に引いて閉じない'
        if pg.locator('#dayv').count():pg.click('nav [data-tab=plan]');pg.wait_for_timeout(200)  # ‹ 戻る のときは「‹ 12月」がないので予定タブで月へ
        pg.click('[data-a=pick][data-d="2026-12-14"]');pg.wait_for_timeout(300);assert cur(pg)=='2026-12-14'
        pg.keyboard.press('Escape');pg.wait_for_timeout(300);assert not isopen(pg),'Escape で閉じない'
    c,pg=ctx(b);load(pg,DATA);before=pg.evaluate(LSALL);walk(c,pg);assert pg.evaluate(LSALL)==before,'開いただけで localStorage が変わった';c.close()
    c,pg=ctx(b,init=DATA);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(1200)
    w0=pg.evaluate("window.__writes.length");walk(c,pg);pg.wait_for_timeout(500)
    assert pg.evaluate("window.__writes.length")==w0,('改善案2で書き込みがあった',pg.evaluate("window.__writes"))
    c.close()
    # ---- サンプル表示：カレンダーの過去の日からページ。下限はサンプルの記録のいちばん古い日 ----
    c,pg=ctx(b);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    lo=pg.evaluate("dpLo()")
    assert lo and lo<'2026-11-28',('サンプルの下限が評価の一番古い日（21日前）のまま',lo)
    pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-18"]');pg.wait_for_timeout(300)
    assert cur(pg)=='2026-12-18' and pg.locator('#pane .dptm li').count()>0 and pg.locator('#pane .dpmo').count()==1,'サンプルでページの数字が出ない'
    assert pg.locator('#pane i.phsq,#pane .phbig').count()==0
    pg.click('#sh .bd',position={'x':10,'y':10});pg.wait_for_timeout(200)
    pg.click('[data-a=calMove][data-n="-1"]');pg.wait_for_timeout(200);pg.click('[data-a=pick][data-d="2026-11-02"]');pg.wait_for_timeout(300)
    assert cur(pg)=='2026-11-02','サンプルの過去の日（11月）でページが出ない'
    c.close()
    # ---- 見た目：iPhone 13・SE、明るい／ダーク。ボタン2つまで画面に入る ----
    for w,h in [(390,844),(375,667)]:
        for th in ['light','dark']:
            c,pg=ctx(b,w,h,th=th);load(pg,DATA);pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-14"]');pg.wait_for_timeout(400)
            pg.screenshot(path=f'tests/out/dp_{w}_{th}.png')
            pb=pg.locator('#pane').bounding_box();vb=min(pb['y']+pb['height'],h)
            for sel in ['#pane [data-a=dpEv]','#pane [data-a=goDay]']:
                bb=pg.locator(sel).bounding_box();assert bb['y']+bb['height']<=vb+0.5,(w,th,sel,bb,pb)
            r=pg.locator('#pane .acts').bounding_box();assert r['x']>=0 and r['x']+r['width']<=w,(w,r)
            c.close()
    print(errs or 'no errors');b.close()
