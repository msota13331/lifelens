# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t39_quick_fixes_followup.py）
# 今すぐの直しの手直し（2026-12-19。docs/qa/2026-12-19-今すぐの直し.md の中1〜中3・小1・小2、コードレビューの指摘）
#  1 4:00 をまたいで押してもカードの日を閉じる ／ 2 改善案2で保存が遅くても続けた変更が消えない（削除も）
#  3 7日目のバックアップの帯を×で閉じる（ll-bk7）／ 4 読み込んだ直後に帯を出さない ／ 5 予算の欄 ／ 6 入力中に閉じても保存
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
routines=[x for x in data if x['kind']=='routine']
sleep=[x for x in routines if x['title']=='睡眠']
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
srt=lambda a:sorted(a,key=lambda o:o['id'])
# 改善案2のまね（遅い版）：書き込み・削除が届くまで 300ms。届いてから全体の写しが返ってくる。__ext で「ほかの端末の変更」をまねる
LAG="""(init)=>{const docs=new Map((init||[]).map(o=>[o.id,JSON.parse(JSON.stringify(o))]));const L=[];
const fire=()=>{window.__fires&&window.__fires.push([...docs.keys()]);const snap={docs:[...docs.values()].map(o=>({data:()=>JSON.parse(JSON.stringify(o))})),metadata:{fromCache:false}};L.forEach(cb=>cb(snap))};
window.__docs=docs;window.__writes=[];window.__fires=[];window.__ext=o=>{docs.set(o.id,o);fire()};
const db={collection:p=>({onSnapshot:(cb,er)=>{L.push(cb);setTimeout(fire,5);return()=>{}}}),doc:p=>{const id=p.split('/').pop();return{set:o=>new Promise(r=>setTimeout(()=>{window.__writes.push(id);docs.set(id,JSON.parse(JSON.stringify(o)));fire();r()},300)),delete:()=>new Promise(r=>setTimeout(()=>{docs.delete(id);fire();r()},300))}}};
window.claude={use:async n=>n==='db'?db:n==='user'?{id:async()=>'u1'}:null}}"""
# 改善案2のまね（細かく変えられる版）。cfg：delay 返事までの時間／lag 写しを撮ってから届くまで（返事が先・写しが後、古い写しが遅れて届く）
#  fire 書き込みのあと写しを返すか／noAck 返事が来ない（中身も入らない）／xf 'dropNull' 空の項目を落とす・'addTs' 項目を足して返す
LAG2="""(init,cfg)=>{cfg=Object.assign({delay:300,lag:0,fire:true,noAck:false,xf:null},cfg||{});const docs=new Map((init||[]).map(o=>[o.id,JSON.parse(JSON.stringify(o))]));const L=[];
const xf=o=>{o=JSON.parse(JSON.stringify(o));if(cfg.xf==='dropNull')for(const k in o)if(o[k]===null)delete o[k];if(cfg.xf==='addTs')o._ts=1;return o};
const fire=()=>{const arr=[...docs.values()].map(o=>JSON.parse(JSON.stringify(o)));const snap={docs:arr.map(o=>({data:()=>JSON.parse(JSON.stringify(o))})),metadata:{fromCache:false}};setTimeout(()=>L.forEach(cb=>cb(snap)),cfg.lag)};
window.__docs=docs;window.__ext=o=>{docs.set(o.id,o);fire()};
const db={collection:p=>({onSnapshot:(cb,er)=>{L.push(cb);setTimeout(()=>{const arr=[...docs.values()];cb({docs:arr.map(o=>({data:()=>JSON.parse(JSON.stringify(o))})),metadata:{fromCache:false}})},5);return()=>{}}}),doc:p=>{const id=p.split('/').pop();return{set:o=>new Promise(r=>{if(cfg.noAck)return;setTimeout(()=>{docs.set(id,xf(o));r();if(cfg.fire)fire()},cfg.delay)}),delete:()=>new Promise(r=>setTimeout(()=>{docs.delete(id);r();if(cfg.fire)fire()},cfg.delay))}}};
window.claude={use:async n=>n==='db'?db:n==='user'?{id:async()=>'u1'}:null}}"""
errs=[];fails=[]
def chk(name,ok,detail=''):
    if not ok:fails.append(name);print('fail:',name,str(detail)[:240])
def ST(d,m=0,**k):return {'id':'settings','kind':'settings','budget':0,'startAt':DN(d)*1440+m,**k}
def ctx(b,w=390,h=844,init=None,mock=LAG,cfg=None):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    if init is not None:pg.add_init_script(f"({mock})({json.dumps(init)},{json.dumps(cfg)})")
    return c,pg
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP)
    if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
    pg.wait_for_timeout(600)
def st(pg):return next(o for o in pg.evaluate(LS) if o['id']=='settings')
def leave(pg,sel,v):pg.fill(sel,v);pg.press(sel,'Tab');pg.wait_for_timeout(200)
def nxt(pg):
    l=pg.locator('#pane [data-a=dcGo][data-n="1"]')
    (l if l.count() else pg.locator('#pane form[data-f=dcw] button.pri')).click();pg.wait_for_timeout(150)
NOW='2026-12-19T12:00:00+09:00'
BN='.banner:has-text("まだバックアップがありません")'
with sync_playwright() as p:
    b=p.chromium.launch()
    # ===== 1 4:00 をまたいで押す =====
    arr=[ST('2026-12-01')]+sleep+[{'id':'pa','kind':'plan','title':'会議','cat':'other','date':'2026-12-18','s':1200,'e':1260},{'id':'w:2026-12-17','kind':'w','date':'2026-12-17','kg':70.0}]
    c,pg=ctx(b);load(pg,arr,'2026-12-19T03:59:30+09:00')
    chk('1 カードに閉じる日（data-d）がある',pg.get_attribute('[data-a=dcOpen]','data-d')=='2026-12-18')
    pg.clock.set_system_time('2026-12-19T04:00:20+09:00');pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    chk('1 4:00 を過ぎて押しても①は 12/18 の予定','会議' in pg.locator('#pane').inner_text())
    n=pg.locator('#pane .dcdots i').count()
    for _ in range(n-1):nxt(pg)
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300)
    chk('1 閉じた日は 12/18',pg.evaluate("localStorage.getItem('ll-closed')")=='2026-12-18')
    c.close()
    # 何日も前に出ていたカード（今日でも昨日でもない日）は押した時刻で決め直す
    c,pg=ctx(b);load(pg,arr,'2026-12-19T03:59:30+09:00');pg.clock.set_system_time('2026-12-20T18:00:00+09:00')
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for _ in range(pg.locator('#pane .dcdots i').count()-1):nxt(pg)
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300)
    chk('1 今日でも昨日でもないカードの日は使わない（押した時刻で今日）',pg.evaluate("localStorage.getItem('ll-closed')")=='2026-12-20',pg.evaluate("localStorage.getItem('ll-closed')"))
    c.close()
    # 17時以降のカードは今日
    c,pg=ctx(b);load(pg,arr,'2026-12-19T18:00:00+09:00')
    chk('1 17時以降のカードは今日の日付',pg.get_attribute('[data-a=dcOpen]','data-d')=='2026-12-19')
    c.close()

    # ===== 2 改善案2・遅い保存 =====
    S0=ST('2026-12-01',budget=110000,accent='pink',lastBackup=1797000000000)
    c,pg=ctx(b,init=[S0]+routines);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    pg.click('.setbtn');pg.wait_for_timeout(300)
    pg.click('#pane [data-chip=mode][data-v=dark]');pg.wait_for_timeout(100)
    pg.click('#pane [data-chip=accent][data-v=blue]');pg.wait_for_timeout(250)
    pg.select_option('#pane [name=cardDay]','10');pg.wait_for_timeout(1500)
    s=pg.evaluate("window.__docs.get('settings')")
    chk('2 続けて3つ変えても保存先に全部残る',s.get('mode')=='dark' and s.get('accent')=='blue' and s.get('cardDay')==10 and s.get('startAt')==S0['startAt'],s)
    pg.keyboard.press('Escape');pg.wait_for_timeout(200);pg.click('.setbtn');pg.wait_for_timeout(300)  # 開き直して手元の値を見る
    loc=[pg.input_value('#pane [name=mode]'),pg.input_value('#pane [name=accent]'),pg.input_value('#pane [name=cardDay]')]
    chk('2 手元も全部残る',loc==['dark','blue','10'],loc)
    # 写しに入ったあとは、ほかの端末の変更が手元に届く（手元の値にこだわり続けない）
    pg.keyboard.press('Escape');pg.wait_for_timeout(200)
    pg.evaluate("window.__ext({...window.__docs.get('settings'),cardDay:5})");pg.wait_for_timeout(200)
    pg.click('.setbtn');pg.wait_for_timeout(300)
    chk('2 届いたあとはほかの端末の変更を使う',pg.input_value('#pane [name=cardDay]')=='5',pg.input_value('#pane [name=cardDay]'))
    pg.keyboard.press('Escape');c.close()
    # 削除も：先に消した物の写し（あとで消す物がまだある）が届いても、あとで消した物は戻らない
    tx=[{'id':'x%d'%i,'kind':'tx','type':'out','amt':100*(i+1),'mc':'food','memo':'m%d'%i,'date':'2026-12-19'} for i in range(3)]
    def tap(pg,a,i):pg.evaluate("([a,i])=>{const b=document.createElement('button');b.dataset.a=a;b.dataset.id=i;document.body.append(b);b.click();b.remove()}",[a,i])
    def has(pg,i):  # 手元にあるか（「削除しますか？」が開くかで見る）
        tap(pg,'delAsk',i);o=pg.evaluate("document.querySelector('#sh').classList.contains('open')");pg.keyboard.press('Escape');return o
    c,pg=ctx(b,init=[S0]+routines+tx);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    first=has(pg,'x1') and has(pg,'x2')
    tap(pg,'delAsk','x1');pg.click('#pane [data-a=delYes]');pg.wait_for_timeout(100)
    tap(pg,'delAsk','x2');pg.click('#pane [data-a=delYes]')
    pg.wait_for_function("window.__fires.some(k=>!k.includes('x1')&&k.includes('x2'))",timeout=3000)  # x1 の写し（x2 がまだある）が届いた
    mid=[has(pg,'x1'),has(pg,'x2')]
    pg.wait_for_timeout(800)
    end=[has(pg,'x1'),has(pg,'x2'),has(pg,'x0'),pg.evaluate("[...window.__docs.keys()].filter(k=>k[0]=='x')")]
    chk('2 削除した物は古い写しが届いても戻らない',first and mid==[False,False] and end==[False,False,True,['x0']],(first,mid,end))
    c.close()
    # いろいろな保存先：3つ続けて変える → 手元も保存先も全部残る
    def three(pg):
        pg.click('.setbtn');pg.wait_for_timeout(300)
        pg.click('#pane [data-chip=mode][data-v=dark]');pg.wait_for_timeout(100)
        pg.click('#pane [data-chip=accent][data-v=blue]');pg.wait_for_timeout(250)
        pg.select_option('#pane [name=cardDay]','10')
    def local(pg):  # 設定を開き直して手元の値を読む
        pg.keyboard.press('Escape');pg.wait_for_timeout(100);pg.click('.setbtn');pg.wait_for_timeout(200)
        r=[pg.input_value('#pane [name=mode]'),pg.input_value('#pane [name=accent]'),pg.input_value('#pane [name=cardDay]')];pg.keyboard.press('Escape');pg.wait_for_timeout(100);return r
    def server(pg):s=pg.evaluate("window.__docs.get('settings')");return [s.get('mode'),s.get('accent'),str(s.get('cardDay'))]
    WANT=['dark','blue','10']
    for name,cfg in [('返事が先・写しが後',{'lag':300}),('古い写しが遅れて届く',{'lag':600}),('空の項目を落として返す',{'xf':'dropNull'}),('項目を足して返す',{'xf':'addTs'})]:
        c,pg=ctx(b,init=[{**S0,'goalBy':None}]+routines,mock=LAG2,cfg=cfg);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)  # goalBy:null は dropNull で落ちる
        three(pg);seen=[]
        for _ in range(8):pg.wait_for_timeout(150);seen.append(pg.evaluate("[document.querySelector('#pane [name=accent]')?.value,document.querySelector('#pane [name=cardDay]')?.value]"))
        pg.wait_for_timeout(1200)
        chk(f'2 {name}：続けて変えても手元・保存先に全部残る（途中で戻らない）',local(pg)==WANT and server(pg)==WANT and all(x==['blue','10'] for x in seen),(local(pg),server(pg),seen))
        c.close()
    # 項目を足して返す・写しを返さない：受け取ったあと5秒までは手元、5秒たったら写しを使う
    c,pg=ctx(b,init=[S0]+routines,mock=LAG2,cfg={'xf':'addTs','fire':False});pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-chip=accent][data-v=blue]');pg.wait_for_timeout(600)
    pg.evaluate("window.__ext({...window.__docs.get('settings'),cardDay:5})");pg.wait_for_timeout(200);r1=local(pg)
    pg.clock.fast_forward(5000);pg.evaluate("window.__ext({...window.__docs.get('settings'),cardDay:6})");pg.wait_for_timeout(200);r2=local(pg)
    chk('2 一致しないときは受け取って5秒たったら写しを使う',r1==['auto','blue','27'] and r2==['auto','blue','6'],(r1,r2))
    c.close()
    # 項目を足して返す・写しを返す：受け取ったあと写しを2回受け取ったら写しを使う
    c,pg=ctx(b,init=[S0]+routines,mock=LAG2,cfg={'xf':'addTs'});pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-chip=accent][data-v=blue]');pg.wait_for_timeout(600)
    pg.evaluate("window.__ext({...window.__docs.get('settings'),cardDay:5})");pg.wait_for_timeout(200)
    chk('2 一致しないときは受け取ったあと写し2回目で写しを使う',local(pg)==['auto','blue','5'],local(pg))
    c.close()
    # 返事が来ない：60秒までは手元、60秒たったら写し（ほかの端末の変更）を使う
    c,pg=ctx(b,init=[S0]+routines,mock=LAG2,cfg={'noAck':True});pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-chip=mode][data-v=dark]');pg.wait_for_timeout(300)
    pg.evaluate("window.__ext({...window.__docs.get('settings'),cardDay:5})");pg.wait_for_timeout(200);r1=local(pg)
    pg.clock.fast_forward(61000);pg.evaluate("window.__ext({...window.__docs.get('settings'),cardDay:6})");pg.wait_for_timeout(300);r2=local(pg)
    chk('2 返事が来ない：60秒までは手元、60秒たったら写しを使う',r1[0]=='dark' and r2==['auto','pink','6'],(r1,r2))
    c.close()
    # 保存が速い改善案2（t23 のまね）でも今までどおり
    MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]
    c,pg=ctx(b,init=[S0]+routines,mock=MOCK);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-chip=mode][data-v=dark]');pg.click('#pane [data-chip=accent][data-v=blue]');pg.wait_for_timeout(500)
    s=pg.evaluate("window.__docs.get('settings')")
    chk('2 速い保存でも両方残る',s.get('mode')=='dark' and s.get('accent')=='blue',s)
    c.close()

    # ===== 3 7日目のバックアップの帯を×で閉じる =====
    sa=DN('2026-12-13')*1440+600
    arr=[{'id':'settings','kind':'settings','budget':0,'startAt':sa}]+[{'id':'y%d'%i,'kind':'tx','type':'out','amt':100,'mc':'food','memo':'','date':'2026-12-1%d'%(3+i)} for i in range(5)]
    c,pg=ctx(b);load(pg,arr,NOW)
    x=pg.locator(BN+' [data-a=bkShut]')
    chk('3 帯に×がある（44px に近い押しやすさ・帯の中）',x.count()==1 and x.bounding_box()['width']>=36,x.count())
    pg.screenshot(path='tests/out/t39_backup_banner.png')
    x.click();pg.wait_for_timeout(300)
    chk('3 ×で帯が消える',pg.locator(BN).count()==0)
    pg.reload();pg.wait_for_timeout(600)
    chk('3 開き直しても出ない・印は ll-bk7・記録は変わらない',pg.locator(BN).count()==0 and pg.evaluate("localStorage.getItem('ll-bk7')")=='1' and srt(pg.evaluate(LS))==srt(arr))
    c.close()
    # 30件のルールで出ている帯には×を出さない（閉じても30件のルールは残る）
    many=[{'id':'z%d'%i,'kind':'tx','type':'out','amt':100,'mc':'food','memo':'','date':'2026-12-0%d'%(1+i%9)} for i in range(35)]
    arr2=[{'id':'settings','kind':'settings','budget':0,'startAt':DN('2026-12-01')*1440}]+many
    c,pg=ctx(b);load(pg,arr2,NOW);pg.evaluate("localStorage.setItem('ll-bk7','1')");pg.reload();pg.wait_for_timeout(600)
    chk('3 閉じたあとも30件のルールの帯は出る（×なし）',pg.locator(BN).count()==1 and pg.locator('[data-a=bkShut]').count()==0)
    c.close()

    # ===== 4 読み込んだ直後 =====
    old=[{'id':'settings','kind':'settings','budget':0,'startAt':DN('2026-12-01')*1440}]+[{'id':'y%d'%i,'kind':'tx','type':'out','amt':100,'mc':'food','memo':'','date':'2026-12-0%d'%(i+2)} for i in range(5)]
    c,pg=ctx(b);load(pg,None,NOW)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=importForm]');pg.wait_for_timeout(200)
    pg.fill('#pane [name=j]',json.dumps({'app':'LIFELENS','v':1,'items':old}));pg.click('#pane form button.pri');pg.wait_for_timeout(400);pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(600)
    s=st(pg)
    chk('4 読み込んだ直後に帯が出ない・lastBackup は読み込んだ時刻・ほかの設定はそのまま',pg.locator(BN).count()==0 and abs(s.get('lastBackup',0)-pg.evaluate('Date.now()'))<60000 and s['startAt']==old[0]['startAt'],s)
    c.close()
    # 控えに lastBackup があればそのまま使う
    old2=[{**old[0],'lastBackup':1790000000000}]+old[1:]
    c,pg=ctx(b);load(pg,None,NOW)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=importForm]');pg.wait_for_timeout(200)
    pg.fill('#pane [name=j]',json.dumps(old2));pg.click('#pane form button.pri');pg.wait_for_timeout(400);pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(600)
    chk('4 控えの lastBackup は変えない',st(pg).get('lastBackup')==1790000000000,st(pg))
    c.close()

    # 控えに設定が入っていなければ書かない
    c,pg=ctx(b);load(pg,[ST('2026-12-01')],NOW)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=importForm]');pg.wait_for_timeout(200)
    pg.fill('#pane [name=j]',json.dumps(old[1:]));pg.click('#pane form button.pri');pg.wait_for_timeout(400);pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(600)
    chk('4 控えに設定がなければ lastBackup を書かない','lastBackup' not in st(pg),st(pg))
    c.close()

    # ===== 5 予算の欄 =====
    c,pg=ctx(b);load(pg,[ST('2026-12-01',budget=110000,lastBackup=1797000000000)],NOW)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=setTab][data-v=goal]')
    B='#pane [name=budget]';E=lambda:pg.locator('#pane #err').inner_text()
    for v in ['-5000','1e5','abc','1.5']:
        leave(pg,B,v);chk(f'5 「{v}」はエラーで保存しない',E()!='' and st(pg)['budget']==110000,(v,E(),st(pg)['budget']))
    leave(pg,B,'１２，０００');chk('5 全角・カンマは読む／欄は保存した値',st(pg)['budget']==12000 and pg.input_value(B)=='12000' and E()=='',(st(pg)['budget'],pg.input_value(B),E()))
    leave(pg,B,'');chk('5 空欄は 0（予算なし）',st(pg)['budget']==0 and pg.input_value(B)=='0',(st(pg)['budget'],pg.input_value(B)))
    pg.evaluate("document.querySelector('#pane details.more').open=true")
    cb=pg.locator('#pane [name^=cb_]').first;nm=cb.get_attribute('name')
    leave(pg,f'#pane [name={nm}]','-300');chk('5 使いみちの予算もマイナスはエラー',E()!='' and not st(pg).get('catBud'),(E(),st(pg).get('catBud')))
    leave(pg,f'#pane [name={nm}]','３,０００');chk('5 使いみちの予算：全角・カンマを読む',(st(pg).get('catBud') or {}).get(nm[3:])==3000 and E()=='',(st(pg).get('catBud'),E()))
    c.close()

    # ===== 6 入力中に閉じても保存 =====
    c,pg=ctx(b);load(pg,[ST('2026-12-01',budget=110000,lastBackup=1797000000000)],NOW)
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=setTab][data-v=goal]')
    pg.fill('#pane [name=budget]','80000');pg.keyboard.press('Escape');pg.wait_for_timeout(300)
    chk('6 入力中のままシートを閉じても保存される',st(pg)['budget']==80000 and not pg.evaluate("document.querySelector('#sh').classList.contains('open')"),st(pg)['budget'])
    chk('6 保存できたときは「保存できませんでした」を出さない','保存できませんでした' not in pg.locator('#toast').inner_text())
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=setTab][data-v=goal]')
    pg.fill('#pane [name=budget]','-1');pg.keyboard.press('Escape');pg.wait_for_timeout(300)
    chk('6 エラーのまま閉じたら「保存できませんでした」・値は前のまま',pg.locator('#toast').inner_text()=='保存できませんでした' and st(pg)['budget']==80000,(pg.locator('#toast').inner_text(),st(pg)['budget']))
    c.close()
    b.close()
if errs:print('page errors:',errs)
print('no errors' if not errs and not fails else f'{len(fails)} fail')
if errs or fails:raise SystemExit(1)
