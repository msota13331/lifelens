# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t37_quick_fixes_b.py）
# 今すぐの直し 作業B「小さな直し」（2026-12-19。docs/specs/今すぐの直し-2026-12-19.md 7章）
#  #9 設定は触った時点でその項目だけ保存 ／ #10 ホーム画面版は始めて7日目からバックアップの声かけ ／ #11 確認文を短く
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]  # 改善案2のまね（t23 と同じもの）
errs=[]
def ctx(b,w=390,h=844,init=None,th='light'):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo',color_scheme=th);pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    if init is not None:pg.add_init_script(f"({MOCK})({json.dumps(init)})")
    return c,pg
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP)
    if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
    pg.wait_for_timeout(600)
def st(pg):return next(o for o in pg.evaluate(LS) if o['id']=='settings')
def leave(pg,sel,v):pg.fill(sel,v);pg.press(sel,'Tab');pg.wait_for_timeout(200)  # 入れて欄から離れる
NOW='2026-12-19T12:00:00+09:00'
S0={'id':'settings','kind':'settings','budget':110000,'startAt':DN('2026-12-01')*1440,'lastBackup':1797000000000,'home':[{'k':'flow','on':True}],'cats':[{'k':'hobby','n':'趣味','c':'#a86bd9'}],'accent':'pink'}
with sync_playwright() as p:
    b=p.chromium.launch()
    # ================= #9 設定の保存 =================
    arr=[S0]+[x for x in base if x['kind']=='routine']
    c,pg=ctx(b);load(pg,arr,NOW)
    pg.click('.setbtn');pg.wait_for_timeout(300)
    assert pg.evaluate(LS)==arr,'開いただけで変わった'
    assert pg.locator('#pane form[data-f=set] button.pri').count()==0 and 'pane' and '設定を保存' not in pg.locator('#pane').inner_text()
    pg.click('#pane [data-a=close]');pg.wait_for_timeout(200);assert pg.evaluate(LS)==arr,'何も触らず閉じたのに変わった'
    pg.click('.setbtn');pg.wait_for_timeout(300)
    pg.click('#pane [data-chip=mode][data-v=dark]');pg.wait_for_timeout(200)
    assert pg.evaluate('document.documentElement.dataset.mode')=='dark' and st(pg)['mode']=='dark'
    pg.click('#pane [data-chip=accent][data-v=blue]');pg.wait_for_timeout(200);assert st(pg)['accent']=='blue'
    pg.select_option('#pane [name=sumOff]','1');pg.wait_for_timeout(200);assert st(pg)['sumOff'] is True
    pg.select_option('#pane [name=cardDay]','10');pg.wait_for_timeout(200);assert st(pg)['cardDay']==10
    pg.locator('#pane').screenshot(path='tests/out/t37_settings_basic.png')
    pg.click('#pane [data-a=setTab][data-v=goal]');pg.wait_for_timeout(100)
    assert pg.locator('#pane form[data-f=set] button.pri').count()==0
    leave(pg,'#pane [name=budget]','80000');assert st(pg)['budget']==80000 and pg.locator('#sh.open').count()==1
    pg.fill('#pane [name=budget]','90000');pg.press('#pane [name=budget]','Enter');pg.wait_for_timeout(200)
    assert st(pg)['budget']==90000 and pg.locator('#sh.open').count()==1,'Enter で閉じない'
    pg.click('#pane details.more summary');leave(pg,'#pane [name=cb_food]','30000');assert st(pg)['catBud']=={'food':30000}
    leave(pg,'#pane [name=cb_food]','');assert st(pg)['catBud']=={}
    leave(pg,'#pane [name=goalKg]','500');assert pg.locator('#pane #err').inner_text()=='目標体重を確認してください' and st(pg).get('goalKg') is None
    leave(pg,'#pane [name=goalKg]','60');assert st(pg)['goalKg']==60 and pg.locator('#pane #err').inner_text()==''
    pg.select_option('#pane [name=gt_move]','min');pg.wait_for_timeout(200)
    assert not st(pg).get('goals') and pg.locator('#pane #err').inner_text()==''
    leave(pg,'#pane [name=gh_move]','5');assert st(pg)['goals']==[{'cat':'move','type':'min','h':5}],st(pg)
    leave(pg,'#pane [name=gh_move]','200');assert '168' in pg.locator('#pane #err').inner_text() and st(pg)['goals']==[{'cat':'move','type':'min','h':5}]
    leave(pg,'#pane [name=gh_move]','6');assert st(pg)['goals']==[{'cat':'move','type':'min','h':6}] and pg.locator('#pane #err').inner_text()==''
    pg.select_option('#pane [name=gt_move]','');pg.wait_for_timeout(200);assert st(pg)['goals']==[]
    pg.locator('#pane').screenshot(path='tests/out/t37_settings_goal.png')
    s=st(pg);assert all(s.get(k)==S0[k] for k in ('startAt','lastBackup','home','cats')),s
    assert set(s)=={'id','kind','budget','startAt','lastBackup','home','cats','accent','mode','sumOff','cardDay','catBud','goalKg','goalBy','goals'},set(s)
    pg.keyboard.press('Escape');pg.wait_for_timeout(200);pg.click('.setbtn');pg.wait_for_timeout(300)
    assert 'on' in pg.locator('#pane [data-chip=mode][data-v=dark]').get_attribute('class')
    pg.click('#pane [data-a=setTab][data-v=basic]');pg.click('#pane [data-chip=mode][data-v=auto]');pg.wait_for_timeout(200);assert st(pg)['mode'] is None
    pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
    # からだの目標体重で決めた値が設定にも出る
    pg.click('nav [data-tab=body]');pg.wait_for_timeout(300)
    pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='goalForm';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(200)
    pg.fill('#pane [name=kg]','65');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    pg.click('nav [data-tab=today]');pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=setTab][data-v=goal]')
    assert pg.input_value('#pane [name=goalKg]')=='65.0'
    c.close()
    # 改善案2のまね：触った項目ごとに1回だけ書く
    c,pg=ctx(b,init=arr);load(pg,None,NOW)
    pg.click('.setbtn');pg.wait_for_timeout(300);assert pg.evaluate('window.__writes')==[]
    pg.click('#pane [data-chip=mode][data-v=dark]');pg.wait_for_timeout(300);assert pg.evaluate('window.__writes')==['settings']
    pg.click('#pane [data-a=setTab][data-v=goal]');leave(pg,'#pane [name=budget]','80000');pg.wait_for_timeout(200)
    assert pg.evaluate('window.__writes')==['settings','settings'] and pg.evaluate("window.__docs.get('settings')")['budget']==80000
    assert pg.evaluate("window.__docs.get('settings')")['startAt']==S0['startAt']
    c.close()

    # ================= #10 始めて7日目のバックアップ =================
    sa=DN('2026-12-13')*1440+600
    arr=[{'id':'settings','kind':'settings','budget':0,'startAt':sa}]+[{'id':'x%d'%i,'kind':'tx','type':'out','amt':100,'mc':'food','memo':'','date':'2026-12-1%d'%(3+i)} for i in range(5)]
    BN='.banner:has-text("まだバックアップがありません")'
    c,pg=ctx(b);load(pg,arr,'2026-12-18T12:00:00+09:00');assert pg.locator(BN).count()==0,'6日目は出ない';c.close()
    c,pg=ctx(b);load(pg,arr,NOW)
    assert pg.locator(BN).count()==1 and pg.evaluate(LS)==arr,'7日目は出る（出るだけでは変わらない）'
    pg.locator(BN).screenshot(path='tests/out/t37_backup.png')
    pg.evaluate("()=>{navigator.clipboard.writeText=()=>Promise.resolve()}")
    pg.click(BN+' [data-a=exportData]');pg.wait_for_timeout(400)
    assert pg.locator(BN).count()==0 and st(pg).get('lastBackup')
    saved=pg.evaluate(LS);c.close()
    c,pg=ctx(b);load(pg,saved,'2026-12-20T12:00:00+09:00');assert pg.locator('.banner:has-text("バックアップ")').count()==0;c.close()
    c,pg=ctx(b,init=arr);load(pg,None,NOW);assert pg.locator(BN).count()==0,'改善案2では出ない';c.close()
    c,pg=ctx(b);load(pg,None,NOW);assert pg.locator(BN).count()==0,'サンプル表示では出ない';c.close()
    # 記録が30件を超えている人は今まで通り（前回から30日以上で出る）
    many=[{'id':'settings','kind':'settings','budget':0,'startAt':sa,'lastBackup':int(dt.datetime(2026,11,1).timestamp()*1000)}]+[{'id':'y%d'%i,'kind':'tx','type':'out','amt':100,'mc':'food','memo':'','date':'2026-12-14'} for i in range(31)]
    c,pg=ctx(b);load(pg,many,NOW);assert pg.locator('.banner:has-text("前回のバックアップから30日以上たちました")').count()==1;c.close()

    # ================= #11 確認文 =================
    c,pg=ctx(b);load(pg,None,NOW)
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200)
    assert pg.locator('#pane p').all_inner_texts()==['サンプルを消して始めます。'],pg.locator('#pane p').all_inner_texts()
    pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
    rs=[o for o in pg.evaluate(LS) if o['kind']=='routine'];assert len(rs)==4,rs
    assert pg.locator('#sh.open').count()==1  # はじめの設定が開く
    c.close()
    b.close()
print(errs or 'no errors')
