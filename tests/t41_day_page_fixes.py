# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t41_day_page_fixes.py）
# その日のページの直し（QA 2026-12-19 の小1〜小4・A・B・R1）
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
errs=[]
def ST(d,**k):return {'id':'settings','kind':'settings','budget':0,'startAt':DN(d)*1440,**k}
def E(i,d,a,b,cat):L=DN(d)*1440;return {'id':i,'kind':'entry','a':L+a,'b':L+b,'cat':cat,'title':''}
def TX(i,d,amt,memo='',typ='out',mc='food',**k):return {'id':i,'kind':'tx','date':d,'amt':amt,'type':typ,'mc':mc,'memo':memo,'fixed':False,**k}
def DAY(d,**k):return {'id':'day:'+d,'kind':'day','date':d,**k}
def ctx(b,w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,timezone_id='Asia/Tokyo',has_touch=True,is_mobile=True);pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def load(pg,arr,t='2026-12-19T12:00:00+09:00'):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(700)
def press(pg,a,**ds):
    pg.evaluate("([a,ds])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,ds);document.body.append(b);b.click();b.remove()}",[a,ds]);pg.wait_for_timeout(250)
def cur(pg):return pg.evaluate("(document.querySelector('#pane #dpg')||{dataset:{}}).dataset.d||null")
def ndis(pg):return pg.locator('#pane [aria-label=次の日]').is_disabled()
def heads(pg):return pg.evaluate("[...document.querySelectorAll('#pane h3.subh')].map(e=>e.textContent)")
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- 小1：0時をまたいだら › が押せるようになり、押すと新しい今日へ ----
    c,pg=ctx(b);load(pg,[ST('2026-12-10'),TX('a','2026-12-19',300,'夜食')],'2026-12-19T23:59:00+09:00')
    press(pg,'dayPage',d='2026-12-19');assert cur(pg)=='2026-12-19' and ndis(pg)
    pg.clock.run_for(90_000);pg.wait_for_timeout(200)
    assert not ndis(pg),'0時を過ぎても › が押せない'
    pg.click('#pane [aria-label=次の日]');pg.wait_for_timeout(200);assert cur(pg)=='2026-12-20' and ndis(pg),cur(pg)
    c.close()
    # ---- 小4：点を消して下限が上がったら、そのページから下限より前へ進めない ----
    c,pg=ctx(b);load(pg,[ST('2026-12-10'),DAY('2026-12-08',sc=60)],'2026-12-19T20:00:00+09:00')
    press(pg,'dayPage',d='2026-12-08');assert cur(pg)=='2026-12-08'
    pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(250);pg.click('#pane [data-a=evClr]');pg.wait_for_timeout(200);pg.click('#pane [data-a=close]');pg.wait_for_timeout(300)
    assert cur(pg)=='2026-12-08' and pg.evaluate('dpLo()')=='2026-12-10'
    assert ndis(pg),'下限より前の日へ › が押せる'
    press(pg,'dayPage',d='2026-12-09',f='n');assert cur(pg)=='2026-12-08','押した時点の下限で止まらない'
    c.close()
    # ---- A：始めた日より前の記録の日も下限に入る（固定費の「記録する」で入ったお金は数えない） ----
    c,pg=ctx(b);load(pg,[ST('2026-12-10'),TX('a','2026-12-05',2000,'あとから'),TX('r','2026-12-01',78000,'家賃',recId='rc1')])
    assert pg.evaluate('dpLo()')=='2026-12-05',pg.evaluate('dpLo()')
    pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-05"]');pg.wait_for_timeout(300)
    assert cur(pg)=='2026-12-05' and 'あとから ¥2,000' in pg.locator('#pane').inner_text()
    assert pg.locator('#pane [aria-label=前の日]').is_disabled()
    # 記録を足すと下限が下がる（記録が変わったら計算し直す）
    pg.evaluate("put({id:'w:2026-12-03',kind:'w',date:'2026-12-03',kg:60})");assert pg.evaluate('dpLo()')=='2026-12-03'
    pg.evaluate("del('w:2026-12-03')");assert pg.evaluate('dpLo()')=='2026-12-05'
    c.close()
    # ---- B：収入だけ・睡眠と記録しない時間だけの日。何もない日だけ「記録はありません」 ----
    arr=[ST('2026-12-10'),TX('i','2026-12-16',300000,'給料',typ='in',mc='salary'),TX('j','2026-12-16',5000,'',typ='in',mc='salary'),
         E('s','2026-12-17',0,480,'sleep'),E('f','2026-12-17',600,700,'free'),
         E('s2','2026-12-15',0,480,'sleep'),E('w','2026-12-15',540,600,'work')]
    c,pg=ctx(b);load(pg,arr)
    press(pg,'dayPage',d='2026-12-16');t=pg.locator('#pane').inner_text()
    assert heads(pg)==['お金'] and '収入' in t and '¥305,000' in t and '給料 ¥300,000' in t and '支出' not in t and '記録はありません' not in t,t
    press(pg,'dayPage',d='2026-12-17');t=pg.locator('#pane').inner_text();li=[x.replace('\n',' ').strip() for x in pg.locator('#pane .dptm li').all_inner_texts()]
    assert heads(pg)==['時間'] and '記録はありません' not in t and len(li)==2 and li[0].endswith('8時間') and li[1].endswith('1時間40分'),li
    press(pg,'dayPage',d='2026-12-15');li=pg.locator('#pane .dptm li').all_inner_texts()
    assert len(li)==1 and '1時間' in li[0],('ほかに記録がある日は睡眠を出さない',li)
    press(pg,'dayPage',d='2026-12-18');assert pg.locator('#pane p',has_text='記録はありません').count()==1
    c.close()
    # ---- 小2・小3：長いカテゴリ名でも時間は1行・幅320でボタンからはみ出さない ----
    cats=[{'k':'c1','n':'とても長いカテゴリの名前ですよ本当に長い','c':'#5b74d6'}]
    arr=[ST('2026-12-10',cats=cats),E('a','2026-12-14',0,300,'c1'),E('b','2026-12-14',300,400,'work'),TX('x','2026-12-14',500,'昼')]
    for w,h in [(375,667),(320,568)]:
        c,pg=ctx(b,w,h);load(pg,arr);press(pg,'dayPage',d='2026-12-14');pg.screenshot(path=f'tests/out/dp_fix_{w}.png')
        hs=pg.evaluate("[...document.querySelectorAll('#pane .dptm li b')].map(e=>Math.round(e.getBoundingClientRect().height))")
        assert max(hs)-min(hs)<=2,(w,hs)
        r=pg.evaluate("(()=>{const b=document.querySelector('#pane [data-a=goDay]'),r=b.getBoundingClientRect();return{sw:b.scrollWidth,cw:b.clientWidth,h:Math.round(r.height),right:r.right,rb:[...b.children].every(s=>{const q=s.getBoundingClientRect();return q.right<=r.right+0.5&&q.left>=r.left-0.5})}})()")
        assert r['sw']<=r['cw'] and r['h']<=60 and r['right']<=w and r['rb'],(w,r)
        c.close()
    # ---- R1：「直す」を下に引いて閉じると、沈まずにその場でページになる ----
    c,pg=ctx(b);load(pg,[ST('2026-12-10'),DAY('2026-12-14',sc=70)])
    press(pg,'dayPage',d='2026-12-14');pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(300)
    pg.evaluate("window.__sunk=false;new MutationObserver(()=>{if(document.querySelector('#pane').style.transform.includes('110%'))window.__sunk=true}).observe(document.querySelector('#pane'),{attributes:true,attributeFilter:['style']})")
    cdp=c.new_cdp_session(pg);bx=pg.locator('#pane').bounding_box();x,y=195,bx['y']+12
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    for i in range(1,11):cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y+25*i}]});pg.wait_for_timeout(16)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    assert cur(pg)=='2026-12-14','引いて離した直後にページになっていない'
    assert not pg.evaluate('window.__sunk'),'ページに戻る前にシートが沈んだ'
    assert pg.evaluate("document.querySelector('#pane').style.transform")=='',pg.evaluate("document.querySelector('#pane').style.transform")
    c.close()
    print(errs or 'no errors');b.close()
