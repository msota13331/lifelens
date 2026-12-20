# QA（2026-12-19 その日のページ）：t40 で見ていない使い方の確認。
# run_all.py には入らない名前にしてある（t で始まらない）。
#  「合格／不合格」を1行ずつ出す。不合格はバグか仕様の確認（docs/qa/2026-12-19-その日のページ.md）。
# 実行：リポジトリの一番上で  python3 tests/qa_known_bugs_daypage.py
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]  # 改善案2のまね（t23 と同じ）
LSALL="JSON.stringify(Object.entries(localStorage).sort())"
res=[];errs=[]
def chk(name,ok,detail=''):res.append((name,ok));print(('合格  ' if ok else '不合格 ')+name+('' if ok else '  → '+str(detail)[:300]))
def ST(d,m=0,**k):return {'id':'settings','kind':'settings','budget':0,'startAt':DN(d)*1440+m,**k}
def E(i,d,a,b,cat,title=''):L=DN(d)*1440;return {'id':i,'kind':'entry','a':L+a,'b':L+b,'cat':cat,'title':title}
def TX(i,d,amt,memo='',typ='out',mc='food'):return {'id':i,'kind':'tx','date':d,'amt':amt,'type':typ,'mc':mc,'memo':memo,'fixed':False}
def DAY(d,**k):return {'id':'day:'+d,'kind':'day','date':d,**k}
W=lambda d,kg=62.4:{'id':'w:'+d,'kind':'w','date':d,'kg':kg}
WO=lambda i,d:{'id':i,'kind':'wo','date':d,'ex':[{'n':'ベンチプレス','sets':[{'kg':40,'r':10}]}]}
BASE=[ST('2026-12-10'),DAY('2026-12-08',sc=60),DAY('2026-12-14',sc=80,x=0.35,y=0.6),
 E('e1','2026-12-14',0,420,'sleep','睡眠'),E('e2','2026-12-14',480,970,'work','仕事'),E('e3','2026-12-14',1000,1090,'life'),
 TX('x1','2026-12-14',850,'ランチ'),TX('x2','2026-12-14',630,'コンビニ'),W('2026-12-14'),WO('wo1','2026-12-14')]
with sync_playwright() as p:
    b=p.chromium.launch()
    def ctx(w=390,h=844,th='light',init=None):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,timezone_id='Asia/Tokyo',color_scheme=th,has_touch=True,is_mobile=True);pg=c.new_page()
        pg.on('pageerror',lambda e:errs.append(str(e)))
        if init is not None:pg.add_init_script(f"({MOCK})({json.dumps(init)})")
        return c,pg
    def load(pg,arr,t):
        pg.clock.install(time=t);pg.goto(APP)
        if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
        pg.wait_for_timeout(700)
    def press(pg,a,**ds):
        pg.evaluate("([a,ds])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,ds);document.body.append(b);b.click();b.remove()}",[a,ds]);pg.wait_for_timeout(250)
    def cur(pg):return pg.evaluate("(document.querySelector('#pane #dpg')||{dataset:{}}).dataset.d||null")
    def isopen(pg):return pg.evaluate("document.querySelector('#sh').classList.contains('open')")
    def head(pg):return pg.locator('#pane .datenav b').inner_text()
    def prev(pg):pg.click('#pane [aria-label=前の日]');pg.wait_for_timeout(150)
    def nxt(pg):pg.click('#pane [aria-label=次の日]');pg.wait_for_timeout(150)
    def pdis(pg):return pg.locator('#pane [aria-label=前の日]').is_disabled()
    def ndis(pg):return pg.locator('#pane [aria-label=次の日]').is_disabled()
    def bdclose(pg):pg.click('#sh .bd',position={'x':10,'y':10});pg.wait_for_timeout(250)
    def plan(pg):
        pg.click('nav [data-tab=plan]');pg.wait_for_timeout(250)
        if pg.locator('#dayv').count():pg.click('[data-a=calBack]');pg.wait_for_timeout(200)
    def pick(pg,d,ym=None):  # 予定タブの月のカレンダーで d を押す（月は ‹ › で合わせる）
        plan(pg)
        for _ in range(30):
            t=pg.locator('.calm').locator('xpath=..').locator('.datenav b').inner_text()  # 例 2026年12月
            y,m=int(t.split('年')[0]),int(t.split('年')[1].rstrip('月'))
            ty,tm=int(d[:4]),int(d[5:7])
            if (y,m)==(ty,tm):break
            pg.click('[data-a=calMove][data-n="%s"]'%('-1' if (y,m)>(ty,tm) else '1'));pg.wait_for_timeout(120)
        pg.click(f'.calm [data-a=pick][data-d="{d}"]');pg.wait_for_timeout(300)
    def touch(c,pg):
        cdp=c.new_cdp_session(pg)
        def drag(x0,y0,x1,y1,steps=10):
            cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y0}]})
            for i in range(1,steps+1):
                cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/steps,'y':y0+(y1-y0)*i/steps}]});pg.wait_for_timeout(16)
            cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});pg.wait_for_timeout(350)
        return drag
    def hswipe(drag,pg,dx):
        bx=pg.locator('#pane #dpsw').bounding_box();y=bx['y']+bx['height']/2;w=pg.viewport_size['width'];x=w/2-dx/2;drag(x,y,x+dx,y)
    def hover_x(pg):  # 横にはみ出しているか（シートの中身）
        return pg.evaluate("(()=>{const p=document.querySelector('#pane');const out=[...p.querySelectorAll('*')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&(r.right>innerWidth+0.5||r.left<-0.5)}).map(e=>e.tagName+'.'+e.className);return{sw:p.scrollWidth,cw:p.clientWidth,out:out.slice(0,5)}})()")

    print('==== 1. 月・年・うるう年をまたぐ ‹ › ====')
    arr=[ST('2026-11-20'),TX('a','2026-11-30',300,'月末'),TX('b','2026-12-01',400,'月初')]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00');drag=touch(c,pg)
    pick(pg,'2026-12-01');ok=cur(pg)=='2026-12-01';prev(pg)
    chk('1-1 12/1 のページで ‹ → 11月30日（月）。中身も11/30',ok and cur(pg)=='2026-11-30' and head(pg)=='11月30日（月）' and '月末' in pg.locator('#pane').inner_text(),(cur(pg),head(pg)))
    nxt(pg);hswipe(drag,pg,80);chk('1-2 12/1 から右スワイプでも 11/30',cur(pg)=='2026-11-30',cur(pg))
    hswipe(drag,pg,-80);chk('1-3 11/30 から左スワイプで 12/1',cur(pg)=='2026-12-01',cur(pg))
    bdclose(pg);pick(pg,'2026-11-30');chk('1-4 カレンダーを前の月（11月）にして 11/30 を押すとページ',cur(pg)=='2026-11-30',cur(pg))
    bdclose(pg);pick(pg,'2026-11-20');chk('1-5 記録を始めた日（11/20）＝下限ちょうどはページ・‹ は押せない',cur(pg)=='2026-11-20' and pdis(pg) and not ndis(pg),(cur(pg)))
    bdclose(pg);pick(pg,'2026-11-19');chk('1-6 下限の前の日（11/19）は今のまま1日の画面',not isopen(pg) and pg.locator('#dayv').count()==1)
    c.close()
    # 年をまたぐ
    arr=[ST('2026-12-20'),TX('a','2026-12-31',1000,'大みそか'),DAY('2027-01-01',sc=90)]
    c,pg=ctx();load(pg,arr,'2027-01-02T09:00:00+09:00')
    pick(pg,'2027-01-01');ok=cur(pg)=='2027-01-01' and '90点' in pg.locator('#pane').inner_text();prev(pg)
    chk('1-7 2027/1/1 のページで ‹ → 12月31日（木）（年をまたぐ）',ok and cur(pg)=='2026-12-31' and head(pg)=='12月31日（木）' and '大みそか' in pg.locator('#pane').inner_text(),(ok,cur(pg),head(pg)))
    nxt(pg);nxt(pg);chk('1-8 1/1 → › → 1/2（今日）で › が押せない',cur(pg)=='2027-01-02' and ndis(pg),cur(pg))
    c.close()
    # うるう年
    arr=[ST('2028-02-20'),TX('a','2028-02-29',500,'うるう日')]
    c,pg=ctx();load(pg,arr,'2028-03-02T09:00:00+09:00')
    pick(pg,'2028-03-01');prev(pg)
    chk('1-9 2028/3/1 → ‹ → 2月29日（火）',cur(pg)=='2028-02-29' and head(pg)=='2月29日（火）' and 'うるう日' in pg.locator('#pane').inner_text(),(cur(pg),head(pg)))
    prev(pg);chk('1-10 2/29 → ‹ → 2/28',cur(pg)=='2028-02-28',cur(pg))
    c.close()

    print('==== 2. 下限ちょうど・下限の決まり方 ====')
    # 始めた時刻が夜遅く（23:50）でも、その日はページ
    arr=[ST('2026-12-10',1430),E('e','2026-12-10',1430,1440,'work','仕事')]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00')
    chk('2-1 startAt が 12/10 23:50 → 下限は 12/10',pg.evaluate('dpLo()')=='2026-12-10',pg.evaluate('dpLo()'))
    pick(pg,'2026-12-10');chk('2-2 12/10 はページで ‹ 押せない',cur(pg)=='2026-12-10' and pdis(pg))
    c.close()
    # 点数がおかしい（150点）だけの評価は下限にしない
    arr=[ST('2026-12-10'),DAY('2026-12-01',sc=150)]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00')
    chk('2-3 読めない評価（150点だけ）は下限に入れない',pg.evaluate('dpLo()')=='2026-12-10',pg.evaluate('dpLo()'))
    c.close()
    # 言葉だけの評価は下限に入る・一文が言葉だけ
    arr=[ST('2026-12-10'),DAY('2026-12-05',x=-0.5)]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00')
    pick(pg,'2026-12-05')
    chk('2-4 言葉だけの評価の日（12/5）が下限・一文は「しんどい寄り」だけ',pg.evaluate('dpLo()')=='2026-12-05' and cur(pg)=='2026-12-05' and pg.locator('#pane .dpln').inner_text()=='しんどい寄り',(pg.evaluate('dpLo()'),cur(pg)))
    c.close()
    # 古い版のデータ（settings に startAt がない）：いちばん古い記録の日が下限
    arr=[{'id':'settings','kind':'settings','budget':0},E('e','2026-11-05',600,660,'work'),TX('t','2026-11-03',100,'古い')]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00')
    chk('2-5 startAt のない古いデータ：下限はいちばん古い記録の日（11/3）',pg.evaluate('dpLo()')=='2026-11-03',pg.evaluate('dpLo()'))
    pick(pg,'2026-11-03');chk('2-6 その日はページが開き「古い ¥100」',cur(pg)=='2026-11-03' and '古い ¥100' in pg.locator('#pane').inner_text())
    c.close()
    # 始めた日より前に、あとから足した記録（仕様どおりだと開かない）
    arr=[ST('2026-12-10'),TX('t','2026-12-05',2000,'あとから足した')]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00')
    pick(pg,'2026-12-05');a1=isopen(pg)
    chk('2-7［A で直した］始めた日より前にあとから足したお金の日（12/5）が下限になり、ページが開く',a1 and cur(pg)=='2026-12-05' and pg.evaluate('dpLo()')=='2026-12-05',(a1,cur(pg)))
    c.close()

    print('==== 3. 今日の 0〜4時（前の日を閉じる時間帯） ====')
    arr=BASE+[E('s','2026-12-18',0,420,'sleep'),E('w','2026-12-18',540,1080,'work'),TX('y','2026-12-18',1200,'夕食'),
              E('n','2026-12-18',1380,1500,'sleep')]  # 12/18 23:00〜12/19 1:00 の睡眠
    c,pg=ctx();load(pg,arr,'2026-12-19T02:00:00+09:00')
    card=pg.locator('[data-a=dcOpen]').count() and '12月18日' in pg.locator('[data-a=dcOpen]').inner_text()
    ls0=pg.evaluate(LSALL)
    pick(pg,'2026-12-18')
    t=pg.locator('#pane').inner_text()
    chk('3-1 2:00 に 12/18（昨日）を押すとページ。仕事 9時間・夕食 ¥1,200',cur(pg)=='2026-12-18' and '9時間' in t and '¥1,200' in t,t[:120].replace('\n','|'))
    nxt(pg);chk('3-2 › で 12/19（今日・2時）に進み、› は押せない',cur(pg)=='2026-12-19' and ndis(pg))
    t=pg.locator('#pane').inner_text()
    chk('3-3［B で変えた］今日 2:00 のページ：睡眠しかない → 時間の欄に睡眠 1時間（「記録はありません」は出さない）',('記録はありません' not in t) and '睡眠' in t and '1時間' in t,t[:80].replace('\n','|'))
    bdclose(pg)
    chk('3-4 ページを開いて閉じても ll-closed などは変わらない（前の日を閉じたことにならない）',pg.evaluate(LSALL)==ls0)
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(200)
    chk('3-5 今日タブの「今日を閉じる 12月18日」は残る',bool(card) and '12月18日' in pg.locator('[data-a=dcOpen]').inner_text())
    # ページの「直す」で 12/18 に点を付けてから、前の日を閉じるを開くと同じ点
    pick(pg,'2026-12-18');pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(250)
    pg.locator('#pane .scl').focus();pg.keyboard.press('End');pg.wait_for_timeout(150);pg.click('#pane [data-a=close]');pg.wait_for_timeout(250)
    ok=cur(pg)=='2026-12-18' and pg.locator('#pane .dpln').inner_text().startswith('100点');bdclose(pg)
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(200);pg.click('[data-a=dcOpen]');pg.wait_for_timeout(300)
    for _ in range(6):
        if pg.locator('#pane [data-evbox]').count():break
        l=pg.locator('#pane [data-a=dcGo][data-n="1"]')
        (l if l.count() else pg.locator('#pane form button.pri')).first.click();pg.wait_for_timeout(200)
    ev=pg.locator('#pane [data-evbox] .evv').inner_text() if pg.locator('#pane [data-evbox]').count() else ''
    chk('3-6 ページで付けた 100点 が、前の日を閉じる（12/18）の点数にも出る',ok and '100' in ev and pg.locator('#pane [data-evbox="2026-12-18"]').count()==1,(ok,ev))
    c.close()

    print('==== 4. 開いたまま日付をまたぐ ====')
    arr=BASE+[TX('t19','2026-12-19',300,'夜食')]
    c,pg=ctx();load(pg,arr,'2026-12-19T23:59:00+09:00');drag=touch(c,pg)
    press(pg,'dayPage',d='2026-12-19');ok=cur(pg)=='2026-12-19' and ndis(pg)
    pg.clock.run_for(90_000);pg.wait_for_timeout(200)  # 0:00:30 を過ぎる（シートが開いている間は描き直さない）
    stale=ndis(pg)
    hswipe(drag,pg,-80);a=cur(pg)
    chk('4-1 23:59 に今日のページ → 0時を過ぎたら左スワイプで 12/20（新しい今日）へ進める',ok and a=='2026-12-20' and ndis(pg),(ok,a))
    chk('4-2［小］0時を過ぎても、開いていたページの › は押せないまま（スワイプでは進めるのに）',not stale,'› disabled のまま')
    bdclose(pg);pick(pg,'2026-12-19')
    chk('4-3 0時を過ぎてから 12/19 を押すとページ（昨日になった）',cur(pg)=='2026-12-19')
    c.close()
    # 23:59 に描いたカレンダーで、0時を過ぎてから「今日だった日」を押す
    c,pg=ctx();load(pg,arr,'2026-12-19T23:59:40+09:00');plan(pg)
    pg.clock.run_for(30_000);pg.wait_for_timeout(100)
    pg.click('.calm [data-a=pick][data-d="2026-12-19"]');pg.wait_for_timeout(300)
    chk('4-4 23:59 に描いた月のカレンダーで、0時を過ぎてから 12/19 を押すとページ',cur(pg)=='2026-12-19')
    c.close()

    print('==== 5. 長い文字・大きな金額・絵文字 ====')
    LONG='あ'*60;LAT='A'*70;EMO='🍜🍺😀👨‍👩‍👧‍👦'*6
    cats=[{'k':'c1','n':'とても長いカテゴリの名前ですよ本当に長い','c':'#5b74d6'}]
    arr=[ST('2026-12-10',cats=cats),DAY('2026-12-14',sc=100,x=1,y=-1),
         E('e1','2026-12-14',0,300,'c1','長い'),E('e2','2026-12-14',300,1439,'work','x'*200),
         TX('x1','2026-12-14',1000000000,LONG),TX('x2','2026-12-14',999999999,EMO),TX('x3','2026-12-14',1,LAT),
         W('2026-12-14',299.95),WO('wo','2026-12-14')]
    for w,h,th in [(375,667,'light'),(375,667,'dark'),(412,915,'dark')]:
        c,pg=ctx(w,h,th);load(pg,arr,'2026-12-19T12:00:00+09:00')
        pick(pg,'2026-12-14');pg.screenshot(path=f'tests/out/qa_dp_long_{w}_{th}.png')
        t=pg.locator('#pane').inner_text()
        ox=hover_x(pg)
        chk(f'5-1 {w}×{h} {th}：長いメモ・10億円・絵文字で横にはみ出さない',ox['sw']<=ox['cw'] and not ox['out'],ox)
        chk(f'5-2 {w}×{h} {th}：支出の合計 ¥2,000,000,000（10億＋9億9999万9999＋1）・大きい順2件',('¥2,000,000,000' in t) and t.index('¥1,000,000,000')<t.index('¥999,999,999'),t[:200].replace('\n','|'))
        pb=pg.locator('#pane').bounding_box();vb=min(pb['y']+pb['height'],h)
        bb=pg.locator('#pane [data-a=goDay]').bounding_box()
        chk(f'5-3 {w}×{h} {th}：長い中身でもボタンまでスクロールで届く（シートの中でスクロール）',pg.evaluate("document.querySelector('#pane').scrollHeight")>=0 and bb is not None,bb)
        hb=pg.locator('#pane .datenav').bounding_box()
        chk(f'5-4 {w}×{h} {th}：見出しの ‹ › が画面の中',hb['x']>=0 and hb['x']+hb['width']<=w+0.5,hb)
        c.close()
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00');pick(pg,'2026-12-14')
    t=pg.locator('#pane').inner_text()
    chk('5-5 体重 299.95 → 小数1けたで表示（「体重 300.0 kg」か「299.9」）',('体重 300.0 kg' in t) or ('体重 299.9 kg' in t),t[-80:].replace('\n','|'))
    chk('5-6 カテゴリの長い名前・自分で作ったカテゴリが時間の上位に出る',('とても長いカテゴリ' in t),t[:200].replace('\n','|'))
    hs=pg.evaluate("[...document.querySelectorAll('#pane .dptm li b')].map(e=>[e.textContent,e.getClientRects().length,Math.round(e.getBoundingClientRect().height)])")
    lh=hs[0][2]
    chk('5-9［小］カテゴリの名前が長いと、右の「5時間」が「5時／間」と2行に割れる',all(h<=lh+2 for _,_,h in hs),hs)
    chk('5-7 一文が 100点 · 楽しい寄り・のんびり寄り',pg.locator('#pane .dpln').inner_text()=='100点 · 楽しい寄り・のんびり寄り',pg.locator('#pane .dpln').inner_text())
    c.close()
    # 0点の日・点が真ん中（x=0,y=0）
    arr=[ST('2026-12-10'),DAY('2026-12-14',sc=0,x=0,y=0)]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00');pick(pg,'2026-12-14')
    chk('5-8 0点の日は一文「0点」（0 を「なし」と読まない）',pg.locator('#pane .dpln').count()==1 and pg.locator('#pane .dpln').inner_text()=='0点',pg.locator('#pane').inner_text()[:80])
    c.close()

    print('==== 6. 時間だけ／お金だけ／体重だけ／収入だけ の日 ====')
    arr=[ST('2026-12-10'),E('a','2026-12-11',540,600,'work'),TX('b','2026-12-12',500,'昼'),W('2026-12-13',70),WO('c','2026-12-15'),
         TX('d','2026-12-16',300000,'給料',typ='in'),E('s','2026-12-17',0,480,'sleep'),E('f','2026-12-17',600,700,'free')]
    c,pg=ctx();load(pg,arr,'2026-12-19T12:00:00+09:00')
    def heads():return pg.evaluate("[...document.querySelectorAll('#pane h3.subh')].map(e=>e.textContent)")
    pick(pg,'2026-12-11');chk('6-1 時間だけの日：「時間」だけ・仕事 1時間',heads()==['時間'] and '仕事' in pg.locator('#pane .dptm').inner_text() and '1時間' in pg.locator('#pane .dptm').inner_text(),heads())
    nxt(pg);chk('6-2 お金だけの日：「お金」だけ',heads()==['お金'],heads())
    nxt(pg);chk('6-3 体重だけの日：「からだ」だけ・「体重 70.0 kg」',heads()==['からだ'] and '体重 70.0 kg' in pg.locator('#pane').inner_text(),pg.locator('#pane').inner_text()[:80])
    nxt(pg);nxt(pg);chk('6-4 トレーニングだけの日：「からだ」に「トレーニング」だけ',heads()==['からだ'] and 'トレーニング' in pg.locator('#pane').inner_text() and '体重' not in pg.locator('#pane').inner_text())
    nxt(pg);t=pg.locator('#pane').inner_text()
    chk('6-5［B で直した］収入だけの日：お金の欄に「収入 ¥300,000」「給料 ¥300,000」・「記録はありません」は出ない',heads()==['お金'] and '記録はありません' not in t and '収入' in t and '給料 ¥300,000' in t and '支出' not in t,t[:80])
    nxt(pg);t=pg.locator('#pane').inner_text()
    li=[x.replace('\n',' ').strip() for x in pg.locator('#pane .dptm li').all_inner_texts()]
    chk('6-6［B で直した］睡眠と「記録しない時間」だけの日：時間の欄に睡眠 8時間・記録しない時間 1時間40分',heads()==['時間'] and '記録はありません' not in t and len(li)==2 and li[0].endswith('8時間') and li[1].endswith('1時間40分'),(t[:80],li))
    c.close()

    print('==== 7. ダーク・375×667 の見た目 ====')
    for th in ['light','dark']:
        c,pg=ctx(375,667,th);load(pg,BASE,'2026-12-19T20:00:00+09:00');pick(pg,'2026-12-14')
        pg.screenshot(path=f'tests/out/qa_dp_375_{th}.png')
        col=pg.evaluate("(()=>{const s=getComputedStyle(document.querySelector('#pane .dpln')),p=getComputedStyle(document.querySelector('#pane'));return[s.color,p.backgroundColor]})()")
        ox=hover_x(pg)
        pb=pg.locator('#pane').bounding_box();bb=pg.locator('#pane [data-a=goDay]').bounding_box()
        chk(f'7-1 375×667 {th}：ボタン2つまで画面に入り、横にはみ出さない',bb['y']+bb['height']<=min(pb['y']+pb['height'],667)+0.5 and ox['sw']<=ox['cw'],(bb,pb,ox))
        chk(f'7-2 375×667 {th}：一文の文字色と背景色が違う',col[0]!=col[1],col)
        c.close()
    for w,h in [(375,667),(320,568)]:
        c,pg=ctx(w,h);load(pg,BASE,'2026-12-19T20:00:00+09:00');pick(pg,'2026-12-14');pg.screenshot(path=f'tests/out/qa_dp_{w}.png')
        r=pg.evaluate("(()=>{const b=document.querySelector('#pane [data-a=goDay]'),r=b.getBoundingClientRect();return{sw:b.scrollWidth,cw:b.clientWidth,h:Math.round(r.height),right:r.right}})()")
        chk(f'7-4 {w}×{h}：「予定と実際をくわしく ›」がボタンの中に収まる（狭いときは2行）',r['sw']<=r['cw'] and r['h']<=60 and r['right']<=w,r)
        c.close()
    # 時間の円（小さな円）の中は今日も過去も「◯%」で時刻は出さない（2026-12-20 案B）
    c,pg=ctx();load(pg,BASE+[E('t','2026-12-19',600,700,'work')],'2026-12-19T20:00:00+09:00')
    pick(pg,'2026-12-14');a=pg.locator('#pane .dptm svg').text_content()
    press(pg,'dayPage',d='2026-12-19');t=pg.locator('#pane .dptm svg').text_content() if pg.locator('#pane .dptm svg').count() else ''
    chk('7-3 小さな円の中は過去も今日も「◯%」（時刻なし）',a.endswith('%') and t.endswith('%') and '時' not in a+t,(a,t))
    c.close()

    print('==== 8. 改善案2のまね（window.claude） ====')
    c,pg=ctx(init=BASE);pg.clock.install(time='2026-12-19T20:00:00+09:00');pg.goto(APP);pg.wait_for_timeout(1200)
    w0=pg.evaluate("window.__writes.length")
    pick(pg,'2026-12-14');pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(250)
    pg.locator('#pane .scl').focus();pg.keyboard.press('Home');pg.wait_for_timeout(150);pg.click('#pane [data-a=close]');pg.wait_for_timeout(800)
    ws=pg.evaluate("window.__writes.slice(%d)"%w0);doc=pg.evaluate("window.__docs.get('day:2026-12-14')")
    chk('8-1 改善案2：ページの「直す」で 0点 → 書き込みは day:2026-12-14 だけ・中身 sc=0',set(ws)=={'day:2026-12-14'} and doc and doc.get('sc')==0,(ws,doc))
    chk('8-2 改善案2：閉じるとページに戻り「0点 · …」',cur(pg)=='2026-12-14' and pg.locator('#pane .dpln').inner_text().startswith('0点'),pg.locator('#pane').inner_text()[:60])
    w1=pg.evaluate("window.__writes.length")
    pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300);pg.click('[data-a=dpRet]');pg.wait_for_timeout(300);prev(pg);bdclose(pg)
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(500)
    chk('8-3 改善案2：くわしく → ‹ 戻る → ‹ → 閉じる → 別のタブ で書き込み0',pg.evaluate("window.__writes.length")==w1,pg.evaluate("window.__writes"))
    c.close()

    print('==== 9. 古いバックアップを読み込んだあと ====')
    def imp(pg,txt):
        pg.click('.setbtn');pg.wait_for_timeout(300);press(pg,'importForm')
        pg.fill('#pane [name=j]',txt);pg.click('#pane form button.pri');pg.wait_for_timeout(400);pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(600)
    # 古い形：評価の x・y が -1/1 の端、settings に startAt がない、11月の記録
    old=[{'id':'settings','kind':'settings','budget':50000},DAY('2026-11-10',sc=70,x=-1,y=1),E('o1','2026-11-10',540,1020,'work','仕事'),
         TX('o2','2026-11-10',780,'弁当'),W('2026-11-10',65.25)]
    # 9-a 初めて開いた（サンプル表示中）端末に読み込む
    c,pg=ctx();load(pg,None,'2026-12-19T12:00:00+09:00');imp(pg,json.dumps({'app':'LIFELENS','v':1,'items':old}))
    lo=pg.evaluate('dpLo()');pick(pg,'2026-11-10');t=pg.locator('#pane').inner_text() if isopen(pg) else ''
    chk('9-1 サンプル中に古いバックアップを読み込む → 下限 11/10・ページに「70点 · しんどい寄り・いそがしい寄り」「弁当 ¥780」「体重 65.2/65.3 kg」',lo=='2026-11-10' and '70点 · しんどい寄り・いそがしい寄り' in t and '弁当 ¥780' in t and ('65.2 kg' in t or '65.3 kg' in t),(lo,t[:200].replace('\n','|')))
    c.close()
    # 9-b 12/10 から使っている端末に、settings なしの古い記録を足す
    c,pg=ctx();load(pg,BASE,'2026-12-19T12:00:00+09:00');imp(pg,json.dumps([o for o in old if o['kind']!='settings']))
    lo=pg.evaluate('dpLo()');pick(pg,'2026-11-10');a=cur(pg)
    chk('9-2 使っている端末に古い記録（評価つき）を足す → 下限が 11/10 に下がりページが開く（評価の日が下限に入る）',lo=='2026-11-10' and a=='2026-11-10',(lo,a))
    c.close()
    old2=[o for o in old if o['kind'] not in('settings','day')]
    c,pg=ctx();load(pg,BASE,'2026-12-19T12:00:00+09:00');imp(pg,json.dumps(old2))
    lo=pg.evaluate('dpLo()');pick(pg,'2026-11-10');a=cur(pg)
    chk('9-3［A で直した］評価のない古い記録を足すと、下限が 11/10（いちばん古い記録の日）に下がりページが開く',lo=='2026-11-10' and a=='2026-11-10',(lo,a))
    c.close()

    print('==== 10. サンプル → 自分の記録を始めた直後 ====')
    c,pg=ctx();load(pg,None,'2026-12-19T12:00:00+09:00')
    pick(pg,'2026-12-17');ok1=cur(pg)=='2026-12-17'
    pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300);ok2=pg.locator('[data-a=dpRet]').count()==1
    press(pg,'startReal');press(pg,'startRealYes');pg.wait_for_timeout(300)
    if isopen(pg):pg.keyboard.press('Escape');pg.wait_for_timeout(200)  # 最初の設定のシート
    lo=pg.evaluate('dpLo()');pick(pg,'2026-12-18')
    chk('10-1 サンプルでページ→くわしく のあと「始める」→ 下限は今日・昨日を押すと1日の画面（ページにならない）',ok1 and ok2 and lo=='2026-12-19' and not isopen(pg) and pg.locator('#dayv').count()==1,(ok1,ok2,lo,isopen(pg)))
    chk('10-2 始めた直後の1日の画面に「‹ 戻る」が残っていない',pg.locator('[data-a=dpRet]').count()==0)
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(200);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(300)
    btn=pg.locator('#view [data-a=dayPage]')
    if btn.count():
        btn.first.click();pg.wait_for_timeout(300)
        chk('10-3 始めた直後に1日の評価の「この日を見る ›」→ 今日のページ・‹ › とも押せない・「記録はありません」',cur(pg)=='2026-12-19' and pdis(pg) and ndis(pg) and '記録はありません' in pg.locator('#pane').inner_text(),(cur(pg),pg.locator('#pane').inner_text()[:80]))
    else:chk('10-3 始めた直後の1日の評価に「この日を見る ›」がある',False,'ボタンなし')
    # 評価の地図・推移で今週の過去の日（始める前）を選んで「この日を見る ›」
    bdclose(pg)
    dd=pg.evaluate("[...document.querySelectorAll('#view [data-a=evSel]')].map(e=>e.dataset.d)")
    past=[d for d in dd if d<'2026-12-19']
    if past:
        pg.evaluate("d=>{const e=document.querySelector(`#view [data-a=evSel][data-d=\"${d}\"]`);e.dispatchEvent(new MouseEvent('click',{bubbles:true}))}",past[-1]);pg.wait_for_timeout(250)
        pg.click('#view [data-a=dayPage]');pg.wait_for_timeout(300)
        chk('10-4［仕様の確認］始める前の日（下限より前）を1日の評価で選ぶと「この日を見る ›」でページが開く（カレンダーでは開かない日）',cur(pg) is None,(past[-1],cur(pg)))
    else:print('  （10-4 は評価の推移で選べる過去の日がないので飛ばす）')
    c.close()

    print('==== 11. 「直す」で点を消したとき ====')
    # 12/08 は評価だけで下限になっている日。点を消すと下限が 12/10 に上がる
    c,pg=ctx();load(pg,BASE,'2026-12-19T20:00:00+09:00')
    pick(pg,'2026-12-08');ok=cur(pg)=='2026-12-08' and pdis(pg)
    pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(250);pg.click('#pane [data-a=evClr]');pg.wait_for_timeout(200);pg.click('#pane [data-a=close]');pg.wait_for_timeout(300)
    gone=not any(o['id']=='day:2026-12-08' for o in json.loads(pg.evaluate("localStorage.getItem('lifelens-v1')")))
    t=pg.locator('#pane').inner_text() if isopen(pg) else ''
    chk('11-1 下限の日（評価だけ）で点を消す → 記録が消え、ページに戻って「記録はありません」',ok and gone and cur(pg)=='2026-12-08' and '記録はありません' in t,(ok,gone,cur(pg),t[:60]))
    dis=ndis(pg);press(pg,'dayPage',d='2026-12-09',f='n');a=cur(pg)  # 押せない › を押したことにしても進まない
    chk('11-2［小］点を消した後、そのページから › で下限より前の日（12/09）に入れない（› は押せない）',dis and a=='2026-12-08',(dis,a))
    bdclose(pg);pick(pg,'2026-12-08')
    chk('11-3 閉じたあとカレンダーの 12/08 は1日の画面（下限が 12/10 に上がった）',not isopen(pg) and pg.locator('#dayv').count()==1)
    c.close()
    # 点だけ消す（言葉は残る）→ 一文が言葉だけ
    c,pg=ctx();load(pg,BASE,'2026-12-19T20:00:00+09:00');pick(pg,'2026-12-14')
    pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(250);pg.click('#pane [data-a=evClr]');pg.wait_for_timeout(200)
    pg.click('#sh .bd',position={'x':10,'y':10});pg.wait_for_timeout(300)
    chk('11-4 点だけ消して背景を押して閉じる → ページに戻り一文が「楽しい寄り・いそがしい寄り」',cur(pg)=='2026-12-14' and pg.locator('#pane .dpln').inner_text()=='楽しい寄り・いそがしい寄り',(cur(pg),pg.locator('#pane').inner_text()[:60]))
    pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(250);pg.click('#pane [data-a=evAxClr]');pg.wait_for_timeout(200);pg.click('#pane [data-a=close]');pg.wait_for_timeout(300)
    chk('11-5 言葉も消す → 一文の行がなくなる（時間・お金・からだは残る）',cur(pg)=='2026-12-14' and pg.locator('#pane .dpln').count()==0 and pg.locator('#pane h3.subh').count()==3)
    c.close()
    # 今日のページの直す（今日は何点？）
    c,pg=ctx();load(pg,BASE,'2026-12-19T20:00:00+09:00');press(pg,'dayPage',d='2026-12-19');pg.click('#pane [data-a=dpEv]');pg.wait_for_timeout(250)
    chk('11-6 今日のページの「直す」は「今日は何点？」',('今日は何点' in pg.locator('#pane').inner_text()))
    pg.locator('#pane .scl').focus();pg.keyboard.press('End');pg.wait_for_timeout(100);pg.keyboard.press('Escape');pg.wait_for_timeout(300)
    chk('11-7 今日のページ：直す → Escape で戻ると「100点」',cur(pg)=='2026-12-19' and pg.locator('#pane .dpln').inner_text()=='100点')
    c.close()

    print('==== 12. くわしく → ‹ 戻る → 別のタブ ====')
    c,pg=ctx();load(pg,BASE,'2026-12-19T20:00:00+09:00')
    pick(pg,'2026-12-14');pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300)
    pg.click('[data-a=dpRet]');pg.wait_for_timeout(300);prev(pg)  # 戻ったページで 12/13 へ
    bdclose(pg)
    chk('12-1 ‹ 戻る → ‹ で 12/13 → 閉じると後ろは 12/14 の1日の画面・‹ 戻る はまだある',pg.locator('#dayv').count()==1 and pg.locator('[data-a=dpRet]').count()==1)
    pg.click('[data-a=dpRet]');pg.wait_for_timeout(300)
    chk('12-2 もう一度 ‹ 戻る → 12/14（同じ日）のページ',cur(pg)=='2026-12-14')
    bdclose(pg)
    for tb in ['review','body','today']:
        pg.click(f'nav [data-tab={tb}]');pg.wait_for_timeout(250)
        chk(f'12-3 別のタブ（{tb}）で画面が出てエラーなし',pg.locator('#view').inner_text().strip()!='' and not errs,errs[-1:] )
    pg.click('nav [data-tab=plan]');pg.wait_for_timeout(250)
    chk('12-4 予定タブに戻ると 12/14 の1日の画面・‹ 戻る は消えている',pg.locator('#dayv').count()==1 and pg.locator('[data-a=dpRet]').count()==0)
    # 1日の評価から開いた → くわしく → ‹ 戻る → 閉じる → ふりかえりタブ（評価の画面が残っている）
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(200);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(250)
    pg.click('#view [data-a=dayPage]');pg.wait_for_timeout(300);pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300)
    h1=pg.evaluate('location.hash');pg.click('[data-a=dpRet]');pg.wait_for_timeout(300);bdclose(pg)
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(250)
    chk('12-5 評価から → くわしく → ‹ 戻る → 閉じる → ふりかえりタブで1日の評価の画面',pg.locator('#view .exd').count()==1,h1)
    # スマホの「戻る」（履歴を戻る）
    pick(pg,'2026-12-14');pg.click('#pane [data-a=goDay]:text("予定と実際をくわしく")');pg.wait_for_timeout(300)
    pg.go_back();pg.wait_for_timeout(400)
    chk('12-6 くわしく のあとスマホの「戻る」（履歴）→ エラーなし・‹ 戻る は残らないか同じ日',not errs and (pg.locator('[data-a=dpRet]').count()==0 or pg.locator('#dayv').count()==1),(pg.evaluate('location.hash'),errs[-1:]))
    c.close()

    print('==== 13. データが多いとき（3年分） ====')
    if os.path.exists('tests/perf/data.json'):
        data=json.load(open('tests/perf/data.json'))
        c,pg=ctx();load(pg,data,'2026-12-19T20:00:00+09:00')
        last=max(o['date'] for o in data if o.get('kind')=='tx' and o.get('date','')<'2026-12-19')
        plan(pg);ms=pg.evaluate("""d=>{const t=performance.now();const b=document.createElement('button');b.dataset.a='dayPage';b.dataset.d=d;document.body.append(b);b.click();b.remove();
          for(let i=0;i<10;i++)document.querySelector('#pane [aria-label=前の日]').click();return performance.now()-t}""",last)
        chk('13-1 3年分のデータで ‹ を10回（1回 0.25秒以内）',ms/11<250,round(ms/11,1))
        c.close()
    else:print('  （tests/perf/data.json がないので飛ばす）')

    print('\n'+('エラーなし' if not errs else '画面のエラー: '+' / '.join(errs[:5])))
    ng=[n for n,o in res if not o];print(f'合格 {len(res)-len(ng)} / 不合格 {len(ng)}')
    b.close()
