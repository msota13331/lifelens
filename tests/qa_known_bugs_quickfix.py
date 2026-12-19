# QA（2026-12-19 今すぐの直し #5〜#16）で見つけたバグの再現テストと、境界の追加確認。
# run_all.py には入らない名前にしてある（t で始まらない）。
#  前半「バグ」：今は「不合格」になる。直したら「合格」になるはず。全部合格したら t36〜t38 に移す。
#  後半「追加確認」：今も合格する境界のテスト（直しのあとで壊れていないかを見る用）。
# 実行：リポジトリの一番上で  python3 tests/qa_known_bugs_quickfix.py
# くわしくは docs/qa/2026-12-19-今すぐの直し.md
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
routines=[x for x in data if x['kind']=='routine']
sleep=[x for x in routines if x['title']=='睡眠']
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
srt=lambda a:sorted(a,key=lambda o:o['id'])
MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]  # 改善案2のまね（t23 と同じ）
# 改善案2のまね（遅い版）：書き込みが届くまで 300ms かかり、届いてから全体の写しが返ってくる
LAG="""(init)=>{const docs=new Map((init||[]).map(o=>[o.id,JSON.parse(JSON.stringify(o))]));const L=[];
const fire=()=>{const snap={docs:[...docs.values()].map(o=>({data:()=>JSON.parse(JSON.stringify(o))})),metadata:{fromCache:false}};L.forEach(cb=>cb(snap))};
window.__docs=docs;window.__writes=[];
const db={collection:p=>({onSnapshot:(cb,er)=>{L.push(cb);setTimeout(fire,5);return()=>{}}}),doc:p=>{const id=p.split('/').pop();return{set:o=>new Promise(r=>setTimeout(()=>{window.__writes.push(id);docs.set(id,JSON.parse(JSON.stringify(o)));fire();r()},300)),delete:async()=>{docs.delete(id);fire()}}}};
window.claude={use:async n=>n==='db'?db:n==='user'?{id:async()=>'u1'}:null}}"""
res=[];errs=[]
def chk(name,ok,detail=''):res.append(ok);print(('合格  ' if ok else '不合格 ')+name+('' if ok else '  → '+str(detail)[:240]))
def ST(d,m=0,**k):return {'id':'settings','kind':'settings','budget':0,'startAt':DN(d)*1440+m,**k}
def plan(i,d,s,e,title='会議'):return {'id':i,'kind':'plan','title':title,'cat':'other','date':d,'s':s,'e':e}
W=lambda d,kg=70.0:{'id':'w:'+d,'kind':'w','date':d,'kg':kg}
TK={'id':'tk1','kind':'task','title':'牛乳','due':None,'done':False}
def ms(y,mo,d,h=0,mi=0,s=0):return int(dt.datetime(y,mo,d,h,mi,s,tzinfo=dt.timezone(dt.timedelta(hours=9))).timestamp()*1000)
COF=[{'id':'x1','kind':'tx','type':'out','amt':300,'mc':'food','memo':'コーヒー','date':'2026-12-17'},{'id':'x2','kind':'tx','type':'out','amt':300,'mc':'food','memo':'コーヒー','date':'2026-12-17'}]
with sync_playwright() as p:
    b=p.chromium.launch()
    def ctx(w=390,h=844,th='light',init=None,mock=MOCK,touch=False):
        c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo',color_scheme=th,has_touch=touch,is_mobile=touch);pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        if init is not None:pg.add_init_script(f"({mock})({json.dumps(init)})")
        return c,pg
    def load(pg,arr,t):
        pg.clock.install(time=t);pg.goto(APP)
        if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
        pg.wait_for_timeout(600)
    def by(pg,kind):return [o for o in pg.evaluate(LS) if o['kind']==kind]
    def st(pg):return next(o for o in pg.evaluate(LS) if o['id']=='settings')
    def leave(pg,sel,v):pg.fill(sel,v);pg.press(sel,'Tab');pg.wait_for_timeout(200)
    def nxt(pg):  # 次へ（③で体重がある日は form の「次へ」）
        l=pg.locator('#pane [data-a=dcGo][data-n="1"]')
        (l if l.count() else pg.locator('#pane form[data-f=dcw] button.pri')).click();pg.wait_for_timeout(150)
    def dots(pg):return pg.locator('#pane .dcdots i').count()
    def imp(pg,txt):  # 設定 → 読み込み（貼り付け）→ 読み込む
        pg.click('.setbtn');pg.wait_for_timeout(300);pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='importForm';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(200)
        pg.fill('#pane [name=j]',txt);pg.click('#pane form button.pri');pg.wait_for_timeout(400);pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(600)

    print('==== バグ（今は不合格になる）====')
    # 中1：3:59 に出た「今日を閉じる 12月18日（金）」を 4:00 を過ぎてから押すと、12/19 の分が開く
    #  （画面は60秒ごとにしか描き直さないので、3:59 に開いていた・裏から戻した直後はカードが残っている）
    arr=[ST('2026-12-01')]+sleep+[plan('pa','2026-12-18',1200,1260),W('2026-12-17')]
    c,pg=ctx();load(pg,arr,'2026-12-19T03:59:30+09:00')
    shown='12月18日（金）' in pg.locator('[data-a=dcOpen]').inner_text()
    pg.clock.set_system_time('2026-12-19T04:00:20+09:00')  # 時計だけ進める（描き直しはまだ）
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    t=pg.locator('#pane').inner_text()
    for _ in range(dots(pg)-1):nxt(pg)
    cl=pg.evaluate("localStorage.getItem('ll-closed')")
    chk('中1 カードに「12月18日」と出ていたら、4:00 を過ぎて押しても 12/18 を閉じる',shown and '会議' in t and cl=='2026-12-18',(shown,t[:80].replace('\n','|'),cl))
    c.close()

    # 中2：改善案2で保存が遅いとき（300ms）、設定を続けて触ると前の変更が消える
    #  （1項目ずつ保存するようになり、同じ settings を何度も書く。先の書き込みの写しが戻ってきて、手元の settings が古くなる）
    S0=ST('2026-12-01',budget=110000,accent='pink')
    c,pg=ctx(init=[S0]+routines,mock=LAG);pg.clock.install(time='2026-12-19T12:00:00+09:00');pg.goto(APP);pg.wait_for_timeout(800)
    pg.click('.setbtn');pg.wait_for_timeout(300)
    pg.click('#pane [data-chip=mode][data-v=dark]');pg.wait_for_timeout(100)
    pg.click('#pane [data-chip=accent][data-v=blue]');pg.wait_for_timeout(250)
    pg.select_option('#pane [name=cardDay]','10');pg.wait_for_timeout(1500)
    s=pg.evaluate("window.__docs.get('settings')")
    chk('中2 改善案2・通信が遅いとき：明るさ→アクセント→引き落とし日を続けて変えても全部残る',s.get('mode')=='dark' and s.get('accent')=='blue' and s.get('cardDay')==10,{k:s.get(k) for k in('mode','accent','cardDay')})
    c.close()

    # 中3：#10 司令塔の決定4「バックアップを取るか帯を閉じるまで出す」→ 帯を閉じる手段がない
    sa=DN('2026-12-13')*1440+600
    arr=[{'id':'settings','kind':'settings','budget':0,'startAt':sa}]+[{'id':'x%d'%i,'kind':'tx','type':'out','amt':100,'mc':'food','memo':'','date':'2026-12-1%d'%(3+i)} for i in range(5)]
    BN='.banner:has-text("まだバックアップがありません")'
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00')
    n_close=pg.locator(BN+' button:not([data-a=exportData])').count()
    ok=False
    if n_close:
        pg.locator(BN+' button:not([data-a=exportData])').first.click();pg.wait_for_timeout(300);pg.reload();pg.wait_for_timeout(600)
        ok=pg.locator(BN).count()==0 and srt(pg.evaluate(LS))==srt(arr)
    chk('中3 7日目のバックアップの帯を閉じられる（閉じたら出ない・記録は変わらない）',ok,'帯に「今すぐ保存」以外のボタンがない' if not n_close else '閉じても出る／記録が変わった')
    c.close()

    # 小1：バックアップを読み込んだ直後に「まだバックアップがありません」が出る（初めてのバックアップは中に lastBackup がない）
    old=[{'id':'settings','kind':'settings','budget':0,'startAt':DN('2026-12-01')*1440}]+[{'id':'y%d'%i,'kind':'tx','type':'out','amt':100,'mc':'food','memo':'','date':'2026-12-0%d'%(i+2)} for i in range(5)]
    c,pg=ctx();load(pg,None,'2026-12-19T12:00:00+09:00')
    imp(pg,json.dumps({'app':'LIFELENS','v':1,'items':old}))
    chk('小1 バックアップを読み込んだ直後に「まだバックアップがありません」を出さない',pg.locator(BN).count()==0,'帯が出た')
    c.close()

    # 小2：予算の欄に「-5000」「1e5」→ 5000円・15円で保存され、欄の表示と保存した値がずれる（前からある yenNum の読み方。#9 で欄が閉じなくなり目立つ）
    c,pg=ctx();load(pg,[ST('2026-12-01',budget=110000)],'2026-12-19T12:00:00+09:00')
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=setTab][data-v=goal]')
    got=[]
    for v in ['-5000','1e5']:
        leave(pg,'#pane [name=budget]',v);got.append((v,st(pg).get('budget'),pg.input_value('#pane [name=budget]'),pg.locator('#pane #err').inner_text()))
    chk('小2 予算におかしな値を入れたら、エラーを出すか欄の表示を保存した値にそろえる',all(e or str(sv) in shown_v.replace(',','') for v,sv,shown_v,e in got),got)
    c.close()

    print('==== 追加確認（今も合格のはず）====')
    # 23:59 に開いて 0:00 をまたいで最後まで → すべて 12/18 の分
    arr=[ST('2026-12-01')]+sleep+[plan('pa','2026-12-18',1200,1260),W('2026-12-17'),TK]+COF
    c,pg=ctx();load(pg,arr,'2026-12-18T23:59:00+09:00')
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    pg.clock.set_system_time('2026-12-19T00:00:30+09:00')
    pg.click('#pane [data-a=dcPlan][data-v=ok] >> nth=0');pg.wait_for_timeout(300)
    t0=pg.locator('#pane').inner_text()
    nxt(pg);pg.click('#pane [data-a=dcTx] >> nth=0');pg.wait_for_timeout(300)
    nxt(pg);pg.fill('#pane [name=kg]','70.5');pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(300)
    pg.fill('#pane [name=t]','買い物');pg.press('#pane [name=t]','Enter');pg.wait_for_timeout(300)
    nxt(pg);pg.focus('#pane .scl');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(200)
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300)
    tx=[x['date'] for x in by(pg,'tx') if x['id'] not in('x1','x2')];ws=sorted(x['id'] for x in by(pg,'w'));tk=[x.get('due') for x in by(pg,'task') if x['title']=='買い物'];dy=[x['id'] for x in by(pg,'day')]
    chk('23:59→0:00 をまたいでも、お金・体重・評価・閉じた印は 12/18、ToDo の期限は 12/19',
        tx==['2026-12-18'] and ws==['w:2026-12-17','w:2026-12-18'] and tk==['2026-12-19'] and dy==['day:2026-12-18'] and pg.evaluate("localStorage.getItem('ll-closed')")=='2026-12-18' and '今日は閉じました' in pg.locator('[data-a=dcOpen]').inner_text(),(tx,ws,tk,dy))
    chk('0:00 を過ぎたら①に夜の睡眠（続いている予定）は出ない',t0.count('睡眠')<=1 and '会議' in t0,t0[:120].replace('\n','|'))
    c.close()
    # 23:59 に出たカードを 0:00 過ぎに押す → 12/18 の分
    c,pg=ctx();load(pg,arr,'2026-12-18T23:59:30+09:00');pg.clock.set_system_time('2026-12-19T00:00:20+09:00')
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for _ in range(dots(pg)-1):nxt(pg)
    chk('23:59 のカードを 0:00 過ぎに押しても 12/18 を閉じる',pg.evaluate("localStorage.getItem('ll-closed')")=='2026-12-18')
    c.close()
    # 年末・うるう年
    for now,D,txt,wd,want in [('2027-01-01T01:00:00+09:00','2026-12-31','12月31日（木）','2026-12-18',4),
                              ('2028-03-01T02:00:00+09:00','2028-02-29','2月29日（火）','2028-02-16',4),
                              ('2028-03-01T02:00:00+09:00','2028-02-29','2月29日（火）','2028-02-15',3)]:
        c,pg=ctx();load(pg,[ST('2026-12-01')]+sleep+[W(wd)],now)
        t=pg.locator('[data-a=dcOpen]').inner_text();pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
        chk(f'{now[:10]} の深夜：カードは「{txt}」、体重 {wd} で手順{want}つ',txt in t and dots(pg)==want,(t,dots(pg)))
        c.close()
    # 年をまたぐ ToDo の期限
    c,pg=ctx();load(pg,[ST('2026-12-01')]+sleep+[TK],'2027-01-01T01:00:00+09:00')
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200);nxt(pg);nxt(pg)
    pg.fill('#pane [name=t]','初詣');pg.press('#pane [name=t]','Enter');pg.wait_for_timeout(300)
    chk('12/31 を 1/1 深夜に閉じる：明日のToDo の期限は 2027-01-01',[x.get('due') for x in by(pg,'task') if x['title']=='初詣']==['2027-01-01'])
    c.close()
    # ToDo の完了14日のちょうど境目（深夜に 12/18 を閉じる → 12/05 0:00 以降の完了なら出す）
    for done,want in [(ms(2026,12,5,0,0,0),4),(ms(2026,12,4,23,59,59),3)]:
        c,pg=ctx();load(pg,[ST('2026-12-01')]+sleep+[{**TK,'done':True,'doneAt':done}],'2026-12-19T01:30:00+09:00')
        pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
        chk(f'深夜：ToDo の完了が {dt.datetime.fromtimestamp(done/1000,dt.timezone(dt.timedelta(hours=9))):%m/%d %H:%M:%S} → 手順{want}つ',dots(pg)==want,dots(pg))
        c.close()
    # 始めた日の深夜：12/18 23:00 に始めた → 12/19 1:30 は 12/18 を閉じる（①は始めた後の予定だけ）
    c,pg=ctx();load(pg,[ST('2026-12-18',23*60)]+sleep+[plan('pa','2026-12-18',1200,1260),plan('pb','2026-12-18',1380,1410,'夜の片付け')],'2026-12-19T01:30:00+09:00')
    t=pg.locator('[data-a=dcOpen]').inner_text();pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200);t2=pg.locator('#pane').inner_text()
    chk('始めた日の深夜：カードは前の日、①は始めた後の予定だけ','12月18日（金）' in t and '夜の片付け' in t2 and '会議' not in t2,(t,t2[:100]))
    c.close()
    # 改善案2のまね：深夜に開くだけでは書かない。前の日を閉じる流れで書くのは決まった物だけ
    arr=[ST('2026-12-01')]+sleep+[plan('pa','2026-12-18',1200,1260),W('2026-12-17'),TK]+COF
    c,pg=ctx(init=arr);load(pg,None,'2026-12-19T01:30:00+09:00')
    w0=pg.evaluate('window.__writes');pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    pg.click('#pane [data-a=dcPlan][data-v=ok]');pg.wait_for_timeout(300);nxt(pg)
    pg.click('#pane [data-a=dcTx] >> nth=0');pg.wait_for_timeout(300);nxt(pg)
    pg.fill('#pane [name=kg]','70.5');pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(300)
    pg.fill('#pane [name=t]','買い物');pg.press('#pane [name=t]','Enter');pg.wait_for_timeout(300);nxt(pg)
    pg.focus('#pane .scl');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(1500);pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(500)
    w=pg.evaluate('window.__writes');keys=pg.evaluate("[...window.__docs.keys()]")
    chk('改善案2：深夜に開くだけでは書かない／閉じる流れの書き込みは5回（実績・お金・体重・ToDo・評価）',w0==[] and len(w)==5 and 'w:2026-12-18' in w and 'day:2026-12-18' in w and 'w:2026-12-19' not in keys and 'settings' not in w,(w0,w))
    c.close()
    # 友人の3年分：深夜に前の日を閉じる（何も触らず最後まで）→ 記録は変わらない
    c,pg=ctx();load(pg,data,'2026-12-15T01:30:00+09:00')
    t=pg.locator('[data-a=dcOpen]').inner_text();pg.click('[data-a=dcOpen]');pg.wait_for_timeout(300)
    for _ in range(dots(pg)-1):nxt(pg)
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300)
    chk('3年分のデータ：深夜に前の日を何も触らず閉じても記録は変わらない','12月14日（月）' in t and srt(pg.evaluate(LS))==srt(data) and pg.evaluate("localStorage.getItem('ll-closed')")=='2026-12-14')
    c.close()
    # 375×667・ダーク：深夜の⑤で「閉じる」が画面の中
    c,pg=ctx(375,667,'dark');load(pg,base+[W('2026-12-17'),TK],'2026-12-19T01:30:00+09:00')
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for _ in range(dots(pg)-1):nxt(pg)
    e=pg.locator('#pane [data-a=dcEnd]').bounding_box();chk('375×667・ダーク：⑤の「閉じる」がスクロールなしで見える',e and e['y']+e['height']<=667,e)
    c.close()
    # #12 友人の3年分（目標あり・一文が長め）を 375×667 ライト／ダーク
    for th in ['light','dark']:
        c,pg=ctx(375,667,th);load(pg,data,'2026-12-14T21:00:00+09:00');pg.click('nav [data-tab=body]');pg.wait_for_timeout(400)
        bt=pg.locator('#view [data-a=weightForm]:not([data-id])');bb=bt.first.bounding_box();nav=pg.locator('nav').bounding_box();rc=pg.locator('[data-a=recMenu]').bounding_box()
        chk(f'#12 3年分・375×667・{th}：「体重を記録」が1つでナビと＋に重ならない',bt.count()==1 and bb['y']+bb['height']<=min(nav['y'],rc['y']),(bb,nav,rc))
        c.close()
    # #9 書きかけの予算：シートを下に引いて閉じても保存される（スマホの操作）
    c,pg=ctx(touch=True);load(pg,[ST('2026-12-01',budget=110000)],'2026-12-19T12:00:00+09:00');cdp=c.new_cdp_session(pg)
    pg.tap('.setbtn');pg.wait_for_timeout(300);pg.tap('#pane [data-a=setTab][data-v=goal]');pg.wait_for_timeout(100);pg.tap('#pane [name=budget]');pg.fill('#pane [name=budget]','80000')
    y0=pg.locator('#pane').bounding_box()['y']+12
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':195,'y':y0}]})
    for i in range(1,11):cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':195,'y':y0+30*i}]});pg.wait_for_timeout(16)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});pg.wait_for_timeout(600)
    chk('#9 予算を入れてすぐシートを下に引いて閉じても 80000 が残る',st(pg)['budget']==80000 and not pg.evaluate("document.querySelector('#sh').classList.contains('open')"),st(pg).get('budget'))
    c.close()
    # #8 絵文字・後ろの空白・自分で作ったカテゴリ・古い形（planId なし）の記録
    lo=DN('2026-12-18')*1440
    S1=ST('2026-12-01',cats=[{'k':'c1','n':'ピアノ','c':'#123456'}])
    ent=[{'id':'e1','kind':'entry','a':lo+420,'b':lo+450,'cat':'move','title':'📚読書','planId':None},{'id':'e2','kind':'entry','a':lo+600,'b':lo+660,'cat':'c1','title':'ピアノ練習'}]
    c,pg=ctx();load(pg,[S1]+ent,'2026-12-18T21:30:00+09:00');pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=actForm]');pg.wait_for_timeout(200)
    cat=lambda:pg.input_value('#pane form[data-f=act] [name=cat]');r=[cat()]
    pg.fill('#pane [name=title]','📚読書 ');r.append(cat());pg.fill('#pane [name=title]','あ'*300);r.append(cat())
    chk('#8 自分で作ったカテゴリ・絵文字の名前（後ろに空白）・とても長い名前',r==['c1','move','c1'],r)
    c.close()
    # 古い形のバックアップ（startAt なし・趣味の項目つき）を深夜に読み込む → 前の日を閉じられる・エラーなし
    lw=DN('2026-12-08')*1440
    old2=routines+[{'id':'settings','kind':'settings','budget':110000,'hobbies':['ゴルフ']},{'id':'e1','kind':'entry','a':lw+19*60,'b':lw+21*60,'cat':'hobby','title':'ゴルフ練習','hobby':'ゴルフ','planId':None},W('2026-12-10')]
    c,pg=ctx();load(pg,None,'2026-12-19T01:30:00+09:00');imp(pg,json.dumps(old2))
    t=pg.locator('[data-a=dcOpen]').all_inner_texts();pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200);n=dots(pg);pg.keyboard.press('Escape');pg.wait_for_timeout(200)
    pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=actForm]');pg.wait_for_timeout(200)
    chk('古いバックアップ（startAt なし）を深夜に読み込む：12/18 を閉じられ（体重9日前で手順4つ）、活動の初期値は趣味',t and '12月18日（金）' in t[0] and n==4 and cat()=='hobby',(t,n,cat()))
    c.close()
    b.close()
chk('ページのエラーがない',not errs,errs)
print(f'\n{sum(res)}/{len(res)} 合格')
