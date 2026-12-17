# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t22_quick_money_setup.py）
# 第1段階 作業3：お金の記録を短く・はじめの設定を短く・体重の1回目
import os,json
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
KEYS={'id','kind','type','amt','mc','fixed','card','memo','date'}  # 趣味（hobby）は削除済み。新しい記録には書かない
errs=[]
def ctx(b,th='light',w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def open_tx(pg):pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200)
def vis_mc(pg):return [b.inner_text() for b in pg.locator('#pane [data-chip=mc]').all() if b.is_visible()]
def txs(pg):return [o for o in pg.evaluate(LS) if o['kind']=='tx']
with sync_playwright() as p:
    b=p.chromium.launch()
    for th,w,h in [('light',390,844),('dark',320,568)]:
        c,pg=ctx(b,th,w,h);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(700)
        # はじめの設定：予算・目標体重を聞かない
        pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
        assert pg.locator('#pane [name=budget]').count()==0 and pg.locator('#pane [name=goal]').count()==0
        pg.locator('#pane').screenshot(path=f'tests/out/t22_setup_{th}.png')
        pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0]
        assert st['budget']==0 and st.get('goalKg') is None and isinstance(st.get('startAt'),int),st
        # お金を記録：金額にすぐ入れられる・よく使う4つ＋…・詳しくは閉じている
        open_tx(pg)
        assert pg.evaluate('document.activeElement.name')=='amt'
        assert vis_mc(pg)==['食費','日用品','交際','交通'],vis_mc(pg)
        assert pg.locator('#pane [data-a=mcAll]').is_visible()
        assert pg.locator('#pane details.more').get_attribute('open') is None
        sv=pg.locator('#pane form button.pri').bounding_box();am=pg.locator('#pane [name=amt]').bounding_box()
        assert sv['y']+sv['height']-am['y']<=200,(sv,am)
        assert sv['y']+sv['height']<=h  # スクロールなしで見える
        pg.locator('#pane').screenshot(path=f'tests/out/t22_tx_{th}.png')
        # 「…」で全部。住居を選んで保存 → mc=home・固定費
        pg.click('#pane [data-a=mcAll]');pg.wait_for_timeout(100)
        assert len(vis_mc(pg))==10 and pg.locator('#pane [data-a=mcAll]').count()==0
        pg.fill('#pane [name=amt]','80000');pg.click('#pane [data-chip=mc][data-v=home]');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        t=txs(pg)[-1];assert t['mc']=='home' and t['fixed'] is True and t['type']=='out' and set(t)==KEYS,t
        # ふつうの支出（食費のまま）
        open_tx(pg);assert vis_mc(pg)==['住居','食費','日用品','交際'],vis_mc(pg)  # 直近の記録で並びが変わる
        pg.fill('#pane [name=amt]','680');pg.click('#pane [data-chip=mc][data-v=food]');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        t=[x for x in txs(pg) if x['amt']==680][0];assert t['mc']=='food' and t['fixed'] is False and t['card'] is False and t['date']=='2026-12-17' and set(t)==KEYS,t
        # 収入：3つのチップ（…なし）。副収入を選んで保存
        open_tx(pg);pg.click('#pane [data-type=in]');pg.wait_for_timeout(100)
        assert [x.inner_text() for x in pg.locator('#pane [data-chip=mci]').all() if x.is_visible()]==['給与','副収入','その他'] and not pg.locator('#pane [data-a=mcAll]').is_visible()
        pg.fill('#pane [name=amt]','30000');pg.click('#pane [data-chip=mci][data-v=side]');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        t=[x for x in txs(pg) if x['type']=='in'][0];assert t['mc']=='side' and set(t)==KEYS,t
        # メモ付きを直す → 詳しくが開いている。保存しても元の項目は残る
        pid=[x for x in txs(pg) if x['amt']==680][0]['id']
        pg.evaluate("id=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));const x=a.find(o=>o.id===id);x.memo='昼食';x.extra='keep';localStorage.setItem('lifelens-v1',JSON.stringify(a))}",pid)
        pg.reload();pg.wait_for_timeout(600);pg.evaluate("id=>{const b=document.createElement('button');b.dataset.a='txForm';b.dataset.id=id;document.body.append(b);b.click();b.remove()}",pid);pg.wait_for_timeout(300)
        assert pg.locator('#pane details.more').get_attribute('open') is not None and pg.locator('#pane [name=memo]').input_value()=='昼食'
        pg.fill('#pane [name=amt]','700');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        t=[x for x in txs(pg) if x['id']==pid][0];assert t['amt']==700 and t['memo']=='昼食' and t['extra']=='keep' and set(t)==KEYS|{'extra'},t
        # 今日を閉じるの体重：1回目は空欄
        pg.clock.fast_forward('08:30:00');pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
        pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200);pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(200);pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(200)
        assert pg.locator('#pane form[data-f=dcw] [name=kg]').input_value()=='' and pg.locator('#pane form[data-f=dcw] [data-step]').count()==0
        pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(200)
        assert pg.locator('#pane #err').inner_text()=='体重を入れてください'
        pg.click('#pane [data-a=dcGo][data-n="1"]');pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(200);pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(200)
        # 体重の1回目：空欄。空で保存しない。62.4 を入れたら次は 62.4 から ±
        pg.click('nav [data-tab=body]');pg.click('#view [data-a=weightForm]');pg.wait_for_timeout(200)
        assert pg.locator('#pane [name=kg]').input_value()=='' and pg.locator('#pane [data-step]').count()==0
        assert pg.locator('#pane [name=kg]').get_attribute('inputmode')=='decimal' and pg.evaluate('document.activeElement.name')=='kg'
        pg.click('#pane form button.pri');pg.wait_for_timeout(200)
        assert pg.locator('#pane #err').inner_text()=='体重を入れてください' and not [o for o in pg.evaluate(LS) if o['kind']=='w']
        pg.fill('#pane [name=kg]','62.4');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        pg.click('#view .card [data-a=weightForm]');pg.wait_for_timeout(200)
        assert pg.locator('#pane [name=kg]').input_value()=='62.4' and pg.locator('#pane [data-step]').count()==2
        pg.click('#pane [data-step="0.1"]');assert pg.locator('#pane [name=kg]').input_value()=='62.5'
        pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
        # 設定の目標タブから予算・目標体重を今まで通り決められる
        pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=setTab][data-v=goal]');pg.fill('#pane [name=budget]','80000');pg.fill('#pane [name=goalKg]','60');pg.click('#pane form[data-f=set] button.pri');pg.wait_for_timeout(300)
        st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert st['budget']==80000 and st['goalKg']==60 and isinstance(st.get('startAt'),int),st
        c.close()
    # よく使う4つ：交通を5件入れたデータでは交通が先頭
    base=[x for x in data if x['kind'] in('settings','routine')]+[{'id':'tr%d'%i,'kind':'tx','type':'out','amt':200,'mc':'trans','date':'2026-12-1%d'%i,'memo':''} for i in range(5)]
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T21:00:00+09:00');pg.goto(APP)
    pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(base));pg.reload();pg.wait_for_timeout(600)
    open_tx(pg);assert vis_mc(pg)==['交通','食費','日用品','交際'],vis_mc(pg)
    assert pg.locator('#pane [data-chip=mc].on').get_attribute('data-v')=='trans'
    c.close()
    print(errs or 'no errors')
    assert not errs
