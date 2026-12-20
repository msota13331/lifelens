# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t42_day_view_align.py）
# 1日の画面を今日と過去でそろえる（案B）・今日タブの大きな輪（社長の決定 2026-12-20）
#  時刻は 2026-12-19 11:00 に固定。今日は 10:00〜12:00「ゴルフ練習」の予定中。12-14 は記録あり
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
NOW='2026-12-19T11:00:00+09:00'
errs=[]
def E(i,d,a,b,cat,title=''):L=DN(d)*1440;return {'id':i,'kind':'entry','a':L+a,'b':L+b,'cat':cat,'title':title}
DATA=[{'id':'settings','kind':'settings','budget':0,'startAt':DN('2026-12-10')*1440},
 {'id':'pl1','kind':'plan','title':'ゴルフ練習','cat':'hobby','date':'2026-12-19','s':600,'e':720},
 {'id':'pl2','kind':'plan','title':'夕食','cat':'life','date':'2026-12-19','s':1140,'e':1200},
 E('t1','2026-12-19',0,420,'sleep','睡眠'),E('t2','2026-12-19',480,600,'work','仕事'),
 E('e1','2026-12-14',0,420,'sleep','睡眠'),E('e2','2026-12-14',480,970,'work','仕事'),E('e3','2026-12-14',1000,1090,'life','食事'),
 {'id':'day:2026-12-14','kind':'day','date':'2026-12-14','sc':80,'x':0.3,'y':0.5}]
def ctx(b,w=390,h=844,th='light'):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,timezone_id='Asia/Tokyo',color_scheme=th,has_touch=True,is_mobile=True);pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(700)
def press(pg,a,**ds):
    pg.evaluate("([a,ds])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,ds);document.body.append(b);b.click();b.remove()}",[a,ds]);pg.wait_for_timeout(300)
# 輪の中の文字（上から順に）と大きさ
RING="[...document.querySelectorAll('#dayv svg > text')].filter(t=>!t.querySelector('textPath')&&!/^(0|6|12|18)$/.test(t.textContent)).map(t=>[t.textContent,t.getAttribute('font-size'),t.getAttribute('y')])"
def ringy(pg):return round(pg.locator('#dayv svg[role=img]').bounding_box()['y'])
def legend(pg):return pg.evaluate("(()=>{const l=document.querySelector('#dayv .daylg'),r=[...l.children].map(e=>e.getBoundingClientRect());return{t:l.innerText.replace(/\\s+/g,' ').trim(),one:Math.max(...r.map(x=>x.top))-Math.min(...r.map(x=>x.top))<4,sw:l.scrollWidth,cw:l.clientWidth}})()")
def toprow(pg):return pg.evaluate("(()=>{const t=document.querySelector('#daytop'),bs=[...t.children].map(e=>e.getBoundingClientRect());return{n:t.children.length,h:Math.round(t.getBoundingClientRect().height),one:bs.length<2||Math.abs(bs[0].top+bs[0].height/2-bs[1].top-bs[1].height/2)<3,txt:[...t.children].map(e=>e.textContent)}})()")
def check_all(pg,w,th):
    # ---- 予定タブの今日 ----
    pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300)
    press(pg,'goDay',d='2026-12-19');pg.evaluate('scrollTo(0,0)')
    rt=pg.evaluate(RING);tr=toprow(pg);lg=legend(pg);yT=ringy(pg)
    assert rt[0][0]=='記録した時間' and rt[1][0].endswith('%'),rt
    assert len(rt)==3 and rt[2][0]=='今 11:00 ゴルフ練習',('今日だけ「今」の行',rt)
    assert tr['n']==1 and tr['txt']==['‹ 12月'],('今日を見ているときは今日ボタンなし',tr)
    assert lg['t']=='色＝記録した時間 薄い色＝予定 未記録' and lg['one'] and lg['sw']<=lg['cw'],(w,lg)
    pg.screenshot(path=f'tests/out/t42_today_{th}_{w}.png')
    # ---- 過去の日（週の帯から）：輪の中が同じ並び・同じ大きさ、「今」の行なし ----
    press(pg,'goDay',d='2026-12-14');pg.evaluate('scrollTo(0,0)')
    rp=pg.evaluate(RING);tr2=toprow(pg);lg2=legend(pg);yP=ringy(pg)
    assert len(rp)==2 and [r[0] for r in rp]==['記録した時間',rp[1][0]] and rp[1][0].endswith('%'),rp
    assert [r[1:] for r in rp]==[r[1:] for r in rt[:2]],('今日と過去で大きさ・位置が同じ',rp,rt)
    assert tr2['txt']==['‹ 12月','今日'] and tr2['one'] and tr2['h']==tr['h'],(tr2,tr)
    assert lg2['t']=='色＝記録した時間 未記録' and lg2['one'],lg2
    assert yP==yT,('輪の y 位置が今日と過去で同じ',yT,yP)
    # ---- その日のページの小さな輪に％ → くわしく → ‹ 戻る（‹ 12月 は出ない） ----
    pg.click('[data-a=calBack]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-14"]');pg.wait_for_timeout(400)
    mt=pg.evaluate("[...document.querySelectorAll('#pane .dptm svg text')].map(t=>t.textContent)")
    assert len(mt)==1 and mt[0]==rp[1][0],('小さな輪の中に大きな輪と同じ％',mt,rp)
    pg.click('#pane [data-a=goDay][data-from=dp]');pg.wait_for_timeout(500);pg.evaluate('scrollTo(0,0)')
    tr3=toprow(pg)
    assert pg.locator('[data-a=dpRet]').count()==1 and pg.locator('[data-a=calBack]').count()==0,'‹ 戻る のとき ‹ 12月 が出ている'
    assert tr3['txt']==['‹ 戻る','今日'] and tr3['one'] and tr3['h']==tr['h'],tr3
    assert ringy(pg)==yT,('‹ 戻る のときも輪の位置が同じ',yT,ringy(pg))
    pg.screenshot(path=f'tests/out/t42_past_ret_{th}_{w}.png')
    pg.click('[data-a=dpRet]');pg.wait_for_timeout(300);assert pg.evaluate("(document.querySelector('#pane #dpg')||{dataset:{}}).dataset.d")=='2026-12-14'
    pg.click('#pane [data-a=close]') if pg.locator('#pane [data-a=close]').count() else press(pg,'close');pg.wait_for_timeout(300)
    # ---- 今日タブ：輪がカードの一番上・幅が広い（最大270）・中は「記録した時間／◯%」・「今」の行は輪の下 ----
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(300);pg.evaluate('scrollTo(0,0)')
    r=pg.evaluate("""(()=>{const c=document.querySelector('#view .card'),b=document.querySelector('#homering'),s=b.querySelector('svg').getBoundingClientRect(),cr=c.getBoundingClientRect();
      const tx=[...b.querySelectorAll('svg > text')].filter(t=>!t.querySelector('textPath')&&!/^(0|6|12|18)$/.test(t.textContent)).map(t=>t.textContent);
      const now=[...c.querySelectorAll('.mute')].find(e=>e.textContent.startsWith('今 ·'));const sb=document.querySelector('#view .sbar');
      return{first:c.firstElementChild===b,w:s.width,cw:cr.width,tx,nowY:now?now.getBoundingClientRect().top:-1,ringB:s.bottom,
        title:c.innerText.includes('ゴルフ練習')&&c.innerText.includes('あと 1時間'),right:s.right<=innerWidth,sbar:sb?sb.getBoundingClientRect().top>cr.bottom:true}})()""")
    assert r['first'],'今日タブの輪がカードの一番上にない'
    assert r['w']>=min(270,r['cw']-40)-1 and r['w']<=270.5 and r['right'],(w,r)
    assert r['tx']==['記録した時間',rt[1][0]],r['tx']
    assert r['nowY']>=r['ringB']-1 and r['title'],r
    assert r['sbar'],'サンプルの帯が輪より上にある'
    pg.screenshot(path=f'tests/out/t42_todaytab_{th}_{w}.png')
    # 押すと予定タブの今日の画面
    pg.click('#homering',position={'x':r['w']/2,'y':20});pg.wait_for_timeout(400)
    assert pg.evaluate('location.hash')=='#plan' and pg.locator('#dayv').count()==1,'輪を押しても1日の画面にならない'
    # 横にはみ出さない
    assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),('横にはみ出した',w)
with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h,th in [(390,844,'light'),(375,667,'light'),(390,844,'dark'),(320,568,'light')]:
        c,pg=ctx(b,w,h,th);load(pg,DATA);check_all(pg,w,th);c.close()
    # 計測中・予定のない時間でも輪が一番上
    for extra in [[{'id':'timer','kind':'timer','a':DN('2026-12-19')*1440+650,'cat':'study','title':'英語'}],[]]:
        arr=[x for x in DATA if x['id']!='pl1']+extra
        c,pg=ctx(b);load(pg,arr)
        t=pg.evaluate("(()=>{const c=document.querySelector('#view .card');return{first:c.firstElementChild&&c.firstElementChild.id==='homering',t:c.innerText}})()")
        assert t['first'] and (('計測中' in t['t'] and '英語' in t['t']) if extra else '予定のない時間です' in t['t']),t
        press(pg,'goDay',d='2026-12-19');rt=pg.evaluate(RING)
        assert rt[-1][0]=='今 11:00',rt  # 予定のない時間・計測中（予定ではない）は時刻だけ
        c.close()
    print(errs or 'no errors');b.close()
