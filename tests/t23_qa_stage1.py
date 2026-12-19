# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t23_qa_stage1.py）
# 第1段階 QA（2026-12-17）：t20〜t22 で見ていない所
#  1) 古いデータ（startAt なし）のバックアップ書き出し → 別の端末に読み込み：全件そのまま・startAt を書かない
#  2) 日付の境目：年末 23:50 に始めて元日／月末に始めて月初め／うるう日
#  3) お金：金額の境目・既存の記録の編集（副収入・定期・趣味・カード）で中身が変わらない
#  4) 改善案2（window.claude のデータ保存）をまねした環境で、始める・古いデータ・バックアップ
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
FLOW='.card:has(h2:text("今日の流れ"))'
KEYS={'id','kind','type','amt','mc','fixed','card','memo','date'}  # 趣味（hobby）は削除済み。新しい記録には書かない
errs=[]
def ctx(b,w=390,h=844,init=None):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,timezone_id='Asia/Tokyo');pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    if init is not None:pg.add_init_script(f"({MOCK})({json.dumps(init)})")
    return c,pg
def start_real(pg):
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(700)
def press(pg,a,**ds):  # 画面にないボタンを押したことにする
    pg.evaluate("([a,ds])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,ds);document.body.append(b);b.click();b.remove()}",[a,ds]);pg.wait_for_timeout(300)
def open_tx(pg):pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200)
def txs(pg):return [o for o in pg.evaluate(LS) if o['kind']=='tx']
def srt(a):return sorted(a,key=lambda o:o['id'])
# 改善案2の保存（Claude のDB）をまねする。書いたらすぐ onSnapshot で全件を返す
MOCK="""(init)=>{const docs=new Map((init||[]).map(o=>[o.id,JSON.parse(JSON.stringify(o))]));const L=[];let t=null;
const fire=()=>{clearTimeout(t);t=setTimeout(()=>{const snap={docs:[...docs.values()].map(o=>({data:()=>JSON.parse(JSON.stringify(o))})),metadata:{fromCache:false}};L.forEach(cb=>cb(snap))},5)};
window.__docs=docs;window.__writes=[];
const db={collection:p=>({onSnapshot:(cb,er)=>{L.push(cb);fire();return()=>{}}}),doc:p=>{const id=p.split('/').pop();return{set:async o=>{window.__writes.push(id);docs.set(id,JSON.parse(JSON.stringify(o)));fire()},delete:async()=>{window.__writes.push('-'+id);docs.delete(id);fire()}}}};
window.claude={use:async n=>n==='db'?db:n==='user'?{id:async()=>'u1'}:n==='downloads'?{save:async o=>{window.__dl=o}}:null}}"""
DOCS="Object.fromEntries([...window.__docs])"
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- 1) バックアップの書き出し → 読み込み（3年分・startAt なし） ----
    c,pg=ctx(b);load(pg,data,'2026-12-14T20:00:00+09:00')
    for t in ['plan','review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(200)
    assert srt(pg.evaluate(LS))==srt(data),'開いただけで保存データが変わった'
    pg.evaluate("()=>{navigator.clipboard.writeText=()=>Promise.reject(new Error('no'))}")  # 文字で出す経路にする
    pg.click('.setbtn');pg.wait_for_timeout(300);press(pg,'exportData');pg.wait_for_timeout(300)
    txt=pg.locator('#pane textarea').input_value()
    assert srt(json.loads(txt)['items'])==srt(data),'書き出しの中身が元と違う'
    c.close()
    c,pg=ctx(b);pg.clock.install(time='2026-12-14T20:00:00+09:00');pg.goto(APP);pg.wait_for_timeout(600)  # 別の端末（サンプル表示）
    pg.click('.setbtn');pg.wait_for_timeout(300);press(pg,'importForm');pg.fill('#pane [name=j]',txt);pg.click('#pane form button.pri');pg.wait_for_timeout(500)
    pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(1500)
    now=pg.evaluate(LS);by={o['id']:o for o in now}
    lb=by['settings'].pop('lastBackup',None);assert lb,'読み込んだ時刻が前回のバックアップとして入っていない'  # 控えに lastBackup がないときは読み込んだ時刻を入れる（2026-12-19 の手直し）
    assert len(now)==len(data) and all(by.get(o['id'])==o for o in data),'読み込みで記録が変わった'
    assert 'startAt' not in by['settings']
    for t in ['review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(200)
    c.close()
    # ---- 2) 日付の境目 ----
    # 年末 23:50 に始める → 元日 8:10
    c,pg=ctx(b);pg.clock.install(time='2026-12-31T23:50:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert st['startAt']==DN('2026-12-31')*1440+1430,st
    pg.clock.fast_forward('08:20:00');pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
    assert pg.locator('[data-a=goDay].banner').count()==0  # 12/31 は 23:50 より後に終わる予定がない
    sl=pg.locator(FLOW+' .tl',has=pg.locator('b',has_text='睡眠')).first
    assert sl.locator('[data-a=confirm]').count()==1  # 23:30〜7:00 はまたいでいるのでふつうの予定
    press(pg,'goDay',d='2026-12-31');assert '00:00–' not in pg.locator('#view').inner_text()
    pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=month]');pg.wait_for_timeout(300)
    assert 'この月はまだ記録がありません' in pg.locator('#view').inner_text()
    pg.click('[data-a=revMon][data-n="-1"]');pg.wait_for_timeout(300)
    pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(400)
    pv=pg.locator('[data-a=mpan][data-n="-1"]');assert not pv.is_disabled();pv.click();pg.wait_for_timeout(200)
    assert pv.is_disabled(),'使い始めた月（12月）より前へ動けた'
    c.close()
    # 月末 11/30 23:00 に始めて 23:00〜23:30 を記録 → 12/1 に11月を見る
    c,pg=ctx(b);pg.clock.install(time='2026-11-30T23:00:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg)
    lo=DN('2026-11-30')*1440
    pg.evaluate("e=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));a.push(e);localStorage.setItem('lifelens-v1',JSON.stringify(a))}",{'id':'e30','kind':'entry','a':lo+1380,'b':lo+1410,'cat':'study','title':'勉強'})
    pg.clock.fast_forward('08:30:00');pg.reload();pg.wait_for_timeout(600)
    pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=month]');pg.wait_for_timeout(300);pg.click('[data-a=revMon][data-n="-1"]');pg.wait_for_timeout(300)
    assert '記録した日 1/1日' in pg.locator('#view').inner_text(),pg.locator('#view').inner_text()[:300]
    c.close()
    # うるう日 2028-02-29 10:00 に始める → 3/1
    c,pg=ctx(b);pg.clock.install(time='2028-02-29T10:00:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert st['startAt']==DN('2028-02-29')*1440+600,st
    pg.clock.fast_forward('24:00:00')
    for t in ['today','review','body']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(200)
    pg.click('[data-a=sub][data-v=money]') if pg.locator('[data-a=sub][data-v=money]').count() else None
    c.close()
    # ---- 3) お金：金額の境目・既存の記録の編集 ----
    old=base+[{'id':'in1','kind':'tx','type':'in','amt':30000,'mc':'side','fixed':False,'card':False,'memo':'','date':'2026-12-10','hobby':'','recId':'r9'},
              {'id':'in2','kind':'tx','type':'in','amt':250000,'mc':'salary','fixed':False,'card':False,'memo':'','date':'2026-12-15','hobby':''},
              {'id':'o1','kind':'tx','type':'out','amt':5000,'mc':'hobby','fixed':False,'card':True,'memo':'','date':'2026-12-17','hobby':'ゴルフ'},
              {'id':'o2','kind':'tx','type':'out','amt':800,'mc':'food','memo':'','date':'2026-12-17'}]
    c,pg=ctx(b);load(pg,old,'2026-12-17T21:00:00+09:00')
    n0=len(txs(pg))
    for v,msg in [('0','金額を入れてください'),('1000000001','金額を確認してください'),('99999999999999999999','金額を確認してください')]:
        open_tx(pg);pg.fill('#pane [name=amt]',v);pg.click('#pane form button.pri');pg.wait_for_timeout(200)
        assert pg.locator('#pane #err').inner_text()==msg and len(txs(pg))==n0,(v,pg.locator('#pane #err').inner_text())
        pg.click('#pane [data-a=close]');pg.wait_for_timeout(150)
    open_tx(pg);pg.click('#pane [data-chip=mc][data-v=food]');pg.fill('#pane [name=amt]','1000000000');pg.click('#pane details.more summary');pg.fill('#pane [name=memo]','🍙'*3+'長いメモ'*60);pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    t=txs(pg)[-1];assert t['amt']==1000000000 and t['memo'].startswith('🍙🍙🍙') and set(t)==KEYS,t
    pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(300)
    assert pg.evaluate('document.documentElement.scrollWidth')<=390
    press(pg,'txForm',id='in1')  # 定期から入った副収入
    on=pg.locator('#pane [data-chip=mci].on');assert on.count()==1 and on.inner_text()=='副収入'
    pg.fill('#pane [name=amt]','32000');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    t=[x for x in txs(pg) if x['id']=='in1'][0];assert t['mc']=='side' and t.get('recId')=='r9' and t['amt']==32000,t
    press(pg,'txForm',id='in2');pg.click('#pane [data-type=out]');pg.click('#pane [data-type=in]');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    t=[x for x in txs(pg) if x['id']=='in2'][0];assert t['mc']=='salary' and t['type']=='in',t
    press(pg,'txForm',id='o1')  # カード払い・趣味：詳しくが開き、趣味のチップが見える。開いて保存しただけでは変わらない
    assert pg.locator('#pane details.more').get_attribute('open') is not None and pg.locator('#pane [data-chip=mc][data-v=hobby]').is_visible()
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    t=[x for x in txs(pg) if x['id']=='o1'][0];assert (t['mc'],t['card'],t['hobby'],t['amt'],t['fixed'])==('hobby',True,'ゴルフ',5000,False),t
    press(pg,'txForm',id='o2');assert pg.locator('#pane details.more').get_attribute('open') is None
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    t=[x for x in txs(pg) if x['id']=='o2'][0];assert (t['amt'],t['mc'],t['date'],t['fixed'],t['card'])==(800,'food','2026-12-17',False,False),t
    c.close()
    # ---- 4) 改善案2（window.claude）をまねした環境 ----
    c,pg=ctx(b,init=[]);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(800)
    assert pg.locator('[data-a=startReal]').count()>0  # 空のDBはサンプル表示
    start_real(pg);pg.wait_for_timeout(200)
    st=pg.evaluate(DOCS)['settings'];assert st.get('startAt')==DN('2026-12-17')*1440+750 and st.get('budget')==0,st
    pg.clock.fast_forward('08:30:00');pg.click('nav [data-tab=today]');pg.wait_for_timeout(400)
    assert '00:00〜' not in pg.locator(FLOW).inner_text()
    open_tx(pg);assert pg.evaluate('document.activeElement.name')=='amt'
    pg.fill('#pane [name=amt]','680');pg.click('#pane form button.pri');pg.wait_for_timeout(400)
    tx=[o for o in pg.evaluate(DOCS).values() if o.get('kind')=='tx'];assert len(tx)==1 and set(tx[0])==KEYS,tx
    saved=list(pg.evaluate(DOCS).values());c.close()
    c,pg=ctx(b,init=saved);pg.clock.install(time='2026-12-18T08:00:00+09:00');pg.goto(APP);pg.wait_for_timeout(800)  # 次の朝に開き直す
    assert pg.locator('[data-a=startReal]').count()==0 and pg.evaluate('window.__writes')==[]
    bn=pg.locator('[data-a=goDay].banner');assert bn.count()==1 and '2件' in bn.inner_text(),bn.all_inner_texts()
    c.close()
    lo=DN('2026-12-10')*1440
    old2=base+[{'id':'e1','kind':'entry','a':lo+540,'b':lo+600,'cat':'work','title':'仕事'},{'id':'in1','kind':'tx','type':'in','amt':30000,'mc':'side','fixed':False,'card':False,'memo':'','date':'2026-12-12','hobby':''}]
    c,pg=ctx(b,init=old2);pg.clock.install(time='2026-12-14T21:00:00+09:00');pg.goto(APP);pg.wait_for_timeout(800)
    for t in ['plan','review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(250)
    assert pg.evaluate('window.__writes')==[],'開いただけでDBに書いた'
    press(pg,'goDay',d='2026-12-10');gc=pg.locator('.card:has(h2:text("記録のない時間"))')
    assert gc.count()==1 and '00:00–' not in gc.inner_text(),gc.all_inner_texts()
    press(pg,'txForm',id='in1');pg.fill('#pane [name=amt]','31000');pg.click('#pane form button.pri');pg.wait_for_timeout(400)
    d=pg.evaluate(DOCS);assert d['in1']['mc']=='side' and d['in1']['amt']==31000,d['in1']
    assert all(d[o['id']]==o for o in old2 if o['id']!='in1') and 'startAt' not in d['settings']
    pg.click('.setbtn');pg.wait_for_timeout(300);press(pg,'exportData');pg.wait_for_timeout(400)
    dl=pg.evaluate('window.__dl');assert dl and len(json.loads(dl['data'])['items'])==len(old2)
    assert 'startAt' not in pg.evaluate(DOCS)['settings']
    c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
