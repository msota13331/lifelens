# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t36_quick_fixes_a.py）
# 今すぐの直し 作業A「宿題を減らす」（2026-12-19。docs/specs/今すぐの直し-2026-12-19.md 6章）
#  #5 未確認の帯は昨日だけ ／ #6 今日を閉じるは使っている手順だけ ／ #7 0〜4時は前の日を閉じる ／ #8 活動のカテゴリの初期値は前回と同じ
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
srt=lambda a:sorted(a,key=lambda o:o['id'])
errs=[]
def ctx(b,w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP)
    if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
    pg.wait_for_timeout(600)
def press(pg,a,**ds):  # 画面にないボタンを押したことにする
    pg.evaluate("([a,ds])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,ds);document.body.append(b);b.click();b.remove()}",[a,ds]);pg.wait_for_timeout(250)
def by(pg,kind):return [o for o in pg.evaluate(LS) if o['kind']==kind]
def nxt(pg):pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(150)
def dots(pg):return pg.locator('#pane .dcdots i').count()
def step(pg):  # 今いる手順（0〜4）
    t=pg.locator('#pane').inner_text()
    if pg.locator('#pane [data-a=dcEnd]').count():return 4
    if pg.locator('#pane form[data-f=dcw]').count():return 2
    if pg.locator('#pane form[data-f=dct]').count():return 3
    return 1 if '今日の支出' in t else 0
def plan(i,d,s,e,title='会議'):return {'id':i,'kind':'plan','title':title,'cat':'other','date':d,'s':s,'e':e}
ST=lambda d,m=0:{'id':'settings','kind':'settings','budget':0,'startAt':DN(d)*1440+m}
with sync_playwright() as p:
    b=p.chromium.launch()
    # ================= #5 未確認の帯は「昨日」だけ =================
    NOW='2026-12-19T12:00:00+09:00'
    arr=[ST('2026-12-01'),plan('y1','2026-12-18',600,660),plan('y2','2026-12-18',840,900),*[plan('o%d'%i,'2026-12-16',480+i*60,520+i*60) for i in range(4)]]
    c,pg=ctx(b);load(pg,arr,NOW)
    bn=pg.locator('[data-a=goDay].banner')
    assert bn.count()==1 and '昨日の予定が 2件 未確認です。' in bn.inner_text(),bn.all_inner_texts()
    assert 'この' not in pg.locator('#view').inner_text().split('今日の流れ')[0] and pg.locator('[data-a=pendSheet]').count()==0
    assert pg.evaluate(LS)==arr,'開いただけで保存データが変わった'
    bn.click();pg.wait_for_timeout(300)
    v=pg.locator('#view').inner_text();assert '10:00–11:00' in v and '未確認の予定\n2件' in v,v[:600]  # 昨日の1日の画面
    c.close()
    # 昨日は未確認なし・3日前にだけ → 帯は出ない。3日前はその日の画面で確認できる
    arr2=[x for x in arr if not x['id'].startswith('y')]
    c,pg=ctx(b);load(pg,arr2,NOW)
    assert pg.locator('[data-a=goDay].banner').count()==0
    press(pg,'goDay',d='2026-12-16')
    card=pg.locator('.card:has(h2:text("未確認の予定"))');assert card.count()==1,pg.locator('#view').inner_text()[:300]
    card.locator('[data-a=confirm]').first.click();pg.wait_for_timeout(300)
    assert any(e.get('planId')=='o0' for e in by(pg,'entry')),by(pg,'entry')
    c.close()
    # 今日の流れの「未確認N件を予定どおりに」は今まで通り
    c,pg=ctx(b);load(pg,[ST('2026-12-01'),plan('t1','2026-12-19',540,600),plan('t2','2026-12-19',600,660)],NOW)
    assert pg.locator('#flow [data-a=confirmAll]').inner_text()=='未確認2件を予定どおりに'
    c.close()
    # サンプル表示：帯なし・今まで通り
    c,pg=ctx(b);load(pg,None,NOW);assert pg.locator('[data-a=goDay].banner').count()==0 and pg.locator('.sbar').count()>0;c.close()
    # 友人の3年分：開いただけでは1バイトも変わらない
    c,pg=ctx(b);load(pg,data,'2026-12-14T21:00:00+09:00')
    for t in ['plan','review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(150)
    assert srt(pg.evaluate(LS))==srt(data)
    c.close()

    # ================= #6 使っている手順だけ =================
    NOW='2026-12-18T21:30:00+09:00'
    def open_dc(arr,t=NOW):
        c,pg=ctx(b);load(pg,arr,t);pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200);return c,pg
    c,pg=open_dc(base);before=pg.evaluate(LS)
    assert dots(pg)==3 and step(pg)==0
    nxt(pg);assert step(pg)==1 and dots(pg)==3
    nxt(pg);assert step(pg)==4,'②の次は⑤'
    pg.click('#pane [data-a=dcGo][data-n="-1"]');pg.wait_for_timeout(150);assert step(pg)==1,'⑤から戻ると②'
    nxt(pg);pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300)
    assert pg.evaluate(LS)==before and pg.evaluate("localStorage.getItem('ll-closed')")=='2026-12-18'
    c.close()
    W=lambda d,kg=70.0:{'id':'w:'+d,'kind':'w','date':d,'kg':kg}
    c,pg=open_dc(base+[W('2026-12-05')]);assert dots(pg)==4;nxt(pg);nxt(pg);assert step(pg)==2;c.close()  # 13日前
    c,pg=open_dc(base+[W('2026-12-04')]);assert dots(pg)==3;c.close()                                    # 14日前（範囲の外）
    c,pg=open_dc(base+[W('2026-12-03')]);assert dots(pg)==3;c.close()                                    # 15日前
    TK={'id':'tk1','kind':'task','title':'牛乳','due':None,'done':False}
    c,pg=open_dc(base+[TK]);assert dots(pg)==4;nxt(pg);nxt(pg);assert step(pg)==3;c.close()
    old_done=int(dt.datetime(2026,11,28,12,tzinfo=dt.timezone(dt.timedelta(hours=9))).timestamp()*1000)  # 20日前
    c,pg=open_dc(base+[{**TK,'done':True,'doneAt':old_done}]);assert dots(pg)==3;c.close()
    new_done=int(dt.datetime(2026,12,10,12,tzinfo=dt.timezone(dt.timedelta(hours=9))).timestamp()*1000)  # 8日前
    c,pg=open_dc(base+[{**TK,'done':True,'doneAt':new_done}]);assert dots(pg)==4;c.close()
    # ③で記録して次へ → ④（あれば）／⑤
    c,pg=open_dc(base+[W('2026-12-10'),TK]);assert dots(pg)==5;nxt(pg);nxt(pg)
    pg.fill('#pane [name=kg]','70.3');pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(300);assert step(pg)==3
    pg.fill('#pane [name=t]','ジムの予約');pg.press('#pane [name=t]','Enter');pg.wait_for_timeout(300)
    assert step(pg)==3 and 'ジムの予約' in pg.locator('#pane').inner_text()
    c.close()
    c,pg=open_dc(base+[W('2026-12-10')]);nxt(pg);nxt(pg)
    pg.fill('#pane [name=kg]','70.3');pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(300);assert step(pg)==4
    c.close()
    # 開いた後に体重を記録しても、その回の手順は変わらない
    c,pg=open_dc(base);pg.evaluate("put({id:'w:2026-12-18',kind:'w',date:'2026-12-18',kg:70})");pg.wait_for_timeout(200)
    nxt(pg);assert dots(pg)==3;nxt(pg);assert step(pg)==4
    c.close()
    # サンプル表示 → 5つ
    c,pg=open_dc(None);assert dots(pg)==5;c.close()

    # ================= #7 0時〜4時は前の日を閉じる =================
    D='2026-12-18';NOW='2026-12-19T01:30:00+09:00'
    sleep=[x for x in base if x['kind']=='routine' and x['title']=='睡眠']
    arr=[ST(D,480)]+sleep+[plan('pa',D,1200,1260),W('2026-12-17'),TK,
         {'id':'x1','kind':'tx','type':'out','amt':300,'mc':'food','memo':'コーヒー','date':'2026-12-17'},{'id':'x2','kind':'tx','type':'out','amt':300,'mc':'food','memo':'コーヒー','date':'2026-12-17'}]
    c,pg=ctx(b);load(pg,arr,NOW)
    card=pg.locator('[data-a=dcOpen]');assert card.count()==1 and '今日を閉じる' in card.inner_text() and '12月18日（金）' in card.inner_text(),card.all_inner_texts()
    pg.locator('[data-a=dcOpen]').screenshot(path='tests/out/t36_dc_night.png')
    card.click();pg.wait_for_timeout(200)
    t=pg.locator('#pane').inner_text();assert '会議' in t and '睡眠' not in t,t
    pg.click('#pane [data-a=dcPlan][data-v=ok]');pg.wait_for_timeout(300)
    e=[x for x in by(pg,'entry') if x.get('planId')=='pa'];assert len(e)==1 and e[0]['a']==DN(D)*1440+1200,e
    nxt(pg);assert step(pg)==1
    pg.click('#pane [data-a=dcTx] >> nth=0');pg.wait_for_timeout(300)
    nt=[x for x in by(pg,'tx') if x['id'] not in('x1','x2')];assert len(nt)==1 and nt[0]['date']==D,nt
    assert '今日の支出 ¥300' in pg.locator('#pane').inner_text().replace('\u00a0',' ') or '300' in pg.locator('#pane h3').inner_text()
    nxt(pg);assert step(pg)==2
    pg.fill('#pane [name=kg]','70.5');pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(300)
    ws={x['id']:x for x in by(pg,'w')};assert ws.get('w:'+D,{}).get('kg')==70.5 and 'w:2026-12-19' not in ws,ws
    assert step(pg)==3
    pg.fill('#pane [name=t]','買い物');pg.press('#pane [name=t]','Enter');pg.wait_for_timeout(300)
    tk=[x for x in by(pg,'task') if x['title']=='買い物'];assert len(tk)==1 and tk[0]['due']=='2026-12-19',tk
    nxt(pg);assert step(pg)==4 and '何点？' in pg.locator('#pane').inner_text()
    pg.focus('#pane .scl');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(200)
    dy=[x for x in by(pg,'day')];assert [x['id'] for x in dy]==['day:'+D],dy
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300)
    assert '今日は閉じました' in pg.locator('[data-a=dcOpen]').inner_text() and pg.evaluate("localStorage.getItem('ll-closed')")==D
    # ②の「ほかの支出…」も前の日の日付
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200);nxt(pg);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200)
    assert pg.input_value('#pane [name=date]')==D
    c.close()
    # 時間帯：3:59 出る、4:00 出ない、16:59 出ない、17:00 は今日の分
    for tm,want in [('03:59',D),('04:00',None),('16:59',None),('17:00','2026-12-19'),('00:00',D)]:
        c,pg=ctx(b);load(pg,arr,f'2026-12-19T{tm}:00+09:00')
        n=pg.locator('[data-a=dcOpen]').count()
        if want is None:assert n==0,tm
        else:
            txt=pg.locator('[data-a=dcOpen]').inner_text();assert n==1 and (('12月18日（金）' in txt) if want==D else ('1分で、今日の記録をしめくくる' in txt)),(tm,txt)
        c.close()
    # 12/19 0:30 に初めて「自分の記録を始める」→ カードは出ない
    c,pg=ctx(b);load(pg,None,'2026-12-19T00:30:00+09:00')
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
    pg.keyboard.press('Escape');pg.wait_for_timeout(300)
    assert pg.locator('[data-a=dcOpen]').count()==0
    c.close()
    # サンプル表示は夜中でも今日の分（今まで通り）
    c,pg=ctx(b);load(pg,None,NOW);assert '1分で、今日の記録をしめくくる' in pg.locator('[data-a=dcOpen]').inner_text();c.close()

    # ================= #8 活動のカテゴリの初期値 =================
    NOW='2026-12-18T21:30:00+09:00';lo=DN('2026-12-18')*1440
    ent=[{'id':'e1','kind':'entry','a':lo+420,'b':lo+450,'cat':'move','title':'ジョギング','planId':None},
         {'id':'e2','kind':'entry','a':lo+600,'b':lo+660,'cat':'hobby','title':'読書','planId':None},
         {'id':'e3','kind':'entry','a':lo+700,'b':lo+760,'cat':'work','title':'仕事','planId':'r:p3:2026-12-18'},
         {'id':'e4','kind':'entry','a':lo+800,'b':lo+810,'cat':'free','title':''}]
    cat=lambda pg:pg.input_value('#pane form[data-f=act] [name=cat]')
    def open_act(arr):
        c,pg=ctx(b);load(pg,arr,NOW);pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=actForm]');pg.wait_for_timeout(200);return c,pg
    c,pg=open_act(base+ent);before=pg.evaluate(LS)
    assert cat(pg)=='hobby',cat(pg)
    pg.fill('#pane [name=title]','ジョギング');assert cat(pg)=='move'
    pg.fill('#pane [name=title]','散歩');assert cat(pg)=='hobby'  # 同じ名前がなければ最新
    pg.click('#pane [data-a=actMode][data-v=past]');pg.wait_for_timeout(200);assert cat(pg)=='hobby'
    pg.click('#pane [data-chip=cat][data-v=study]');pg.click('#pane [data-a=actMode][data-v=now]');pg.wait_for_timeout(200);assert cat(pg)=='study'
    pg.fill('#pane [name=title]','ジョギング');assert cat(pg)=='study','自分で選んだ後は変えない'
    pg.click('#pane [data-a=close]');pg.wait_for_timeout(200);assert pg.evaluate(LS)==before
    c.close()
    c,pg=open_act(base+ent);pg.click('#pane [data-chip=cat][data-v=study]');pg.fill('#pane [name=title]','ジョギング');assert cat(pg)=='study';c.close()
    c,pg=open_act(base+[ent[2]]);assert cat(pg)=='other';c.close()  # 予定どおりの記録だけ
    hid=[{**base[0],'cats':[{'k':'hobby','n':'趣味','c':'#a86bd9','hidden':True}]}]+base[1:]
    c,pg=open_act(hid+ent);assert cat(pg)=='other';pg.fill('#pane [name=title]','ジョギング');assert cat(pg)=='move';c.close()
    # 保存すると選んだカテゴリで入る
    c,pg=open_act(base+ent);pg.click('#pane [data-a=actMode][data-v=past]');pg.wait_for_timeout(200)
    pg.fill('#pane [name=title]','ジョギング');pg.fill('#pane [name=s]','20:00');pg.fill('#pane [name=e]','20:30');pg.click('#pane form[data-f=act] button.pri');pg.wait_for_timeout(300)
    ne=[x for x in by(pg,'entry') if x['id'] not in('e1','e2','e3','e4')];assert len(ne)==1 and ne[0]['cat']=='move',ne
    c.close()
    b.close()
print(errs or 'no errors')
