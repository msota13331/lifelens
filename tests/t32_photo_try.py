# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t32_photo_try.py）
# 写真で1日を残す（試作・お試し版だけ）：保存の土台・本番に触れない
#  1) 組み立て前の index.html（＝万一 main に混ざった場合）には写真の部品も IndexedDB も出ない
#  2) お試し版は本番の localStorage（lifelens-v1・ll-*）を読み書きしない
#  3) 改善案2のまね：書き込み先が .../items-try
#  4) IndexedDB が使えない（ない／開けない）ときは写真の部品を出さず、エラーも出さない
#  5) 縮小：見る用は長い辺1280px以下・一覧用240×240・縦の写真は縦のまま・Exif／GPS が残らない（ArrayBuffer で保存）
#  6) 設定：「写真を使う」オフで部品が消え、IndexedDB を読まない。オンで戻る
#  7) 開き直しても写真が残る  8) すべての記録を削除で写真も消える
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from photo_util import *
from playwright.sync_api import sync_playwright
errs=[]
NOLS="JSON.stringify(Object.fromEntries(Object.keys(localStorage).filter(k=>!k.includes('try')).sort().map(k=>[k,localStorage.getItem(k)])))"
with sync_playwright() as p:
    b=p.chromium.launch()
    JPG=make_jpeg(b)  # 横 1600×1200、向き＝6（90度回す）・GPS 入り
    assert JPG[2:4]==b'\xff\xe1' and b'GPS' in JPG
    # ---- 1) 組み立て前の index.html ----
    c,pg=ctx(b,errs);load(pg,PROD,base,'2026-12-18T21:00:00+09:00')
    to_step4(pg);assert pg.locator('[data-ph]').count()==0;pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(150)
    pg.click('nav [data-tab=review]');pg.click('.seg [data-v=eval]');pg.wait_for_timeout(200)
    assert pg.locator('[data-ph]').count()==0 and pg.locator('#view [data-a=goDay]').count()==1  # 「この日を見る ›」は今のまま
    pg.click('#view [data-a=evEdit]');pg.wait_for_timeout(150);assert pg.locator('[data-ph]').count()==0;pg.click('#pane [data-a=close]')
    pg.click('nav [data-tab=plan]');pg.wait_for_timeout(200);assert pg.locator('[data-ph]').count()==0 and pg.locator('[data-a=phDay]').count()==0
    pg.click('.setbtn');pg.wait_for_timeout(200);assert pg.locator('[data-ph]').count()==0
    assert DBNAME not in pg.evaluate("indexedDB.databases().then(x=>x.map(d=>d.name))")
    assert pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('try'))")==[] and pg.evaluate("typeof window.__llPhoto")=='undefined'
    c.close()
    # ---- 2) 本番の記録に触れない（同じ場所に本番の記録がある状態でお試し版を使う） ----
    c,pg=ctx(b,errs);pg.clock.install(time='2026-12-18T21:00:00+09:00');pg.goto(TRY)
    prod=json.dumps(base+[{'id':'w:2026-12-17','kind':'w','date':'2026-12-17','kg':60.5}])
    pg.evaluate("d=>{localStorage.setItem('lifelens-v1',d);localStorage.setItem('ll-closed','2026-12-17');localStorage.setItem('ll-inst-hide','1');localStorage.setItem('ll-remLast','123')}",prod)
    before=pg.evaluate(NOLS);pg.reload();pg.wait_for_timeout(700)
    assert '保存されません' in pg.locator('#view').inner_text()  # お試し版の記録は空なのでサンプル表示
    pg.evaluate("d=>localStorage.setItem('lifelens-try-v1',d)",json.dumps(base));pg.reload();pg.wait_for_timeout(700)
    pg.fill('#view form[data-f=quickTask] input[name=t]','お試しのToDo');pg.press('#view form[data-f=quickTask] input[name=t]','Enter');pg.wait_for_timeout(150)
    to_step4(pg);pg.click('#pane [data-a=evW][data-ax=x][data-v="1"]');pg.wait_for_timeout(100)
    api_put(pg,'2026-12-18',JPG);pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(150)
    pg.click('.setbtn');pg.wait_for_timeout(200);pg.click('#pane [data-a=phOn]');pg.wait_for_timeout(100);pg.click('#pane [data-a=phOn]');pg.wait_for_timeout(100)
    assert pg.evaluate(NOLS)==before,'お試し版が本番の localStorage を変えた'
    tr=json.loads(pg.evaluate("localStorage.getItem('lifelens-try-v1')"))
    assert any(o.get('title')=='お試しのToDo' for o in tr) and any(o['id']=='day:2026-12-18' for o in tr)
    assert pg.evaluate("localStorage.getItem('ll-try-closed')")=='2026-12-18'
    assert all('thumb' not in o and 'slot' not in o for o in tr)  # 写真は記録に入らない
    c.close()
    # ---- 3) 改善案2のまね：書き込み先はすべて .../items-try ----
    c,pg=ctx(b,errs,init=base,mock=True);load(pg,TRY,None,'2026-12-18T21:00:00+09:00')
    pg.fill('#view form[data-f=quickTask] input[name=t]','改善案2のToDo');pg.press('#view form[data-f=quickTask] input[name=t]','Enter');pg.wait_for_timeout(200)
    paths=pg.evaluate("window.__paths");assert len(paths)>=2 and all(x.startswith('data/users/u1/lists/items-try') for x in paths),paths
    c.close()
    # ---- 4) IndexedDB が使えない（2通り） ----
    for name,js in [('ない',"Object.defineProperty(window,'indexedDB',{value:undefined,configurable:true})"),
                    ('開けない',"indexedDB.open=function(){const r={};setTimeout(()=>{r.onerror&&r.onerror({})},10);return r}")]:
        c,pg=ctx(b,errs);pg.add_init_script(js);load(pg,TRY,base,'2026-12-18T21:00:00+09:00');pg.wait_for_timeout(300)
        to_step4(pg);assert pg.locator('[data-ph]').count()==0,name;pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(100)
        pg.click('.setbtn');pg.wait_for_timeout(200);assert pg.locator('[data-ph]').count()==0 and '写真' not in pg.locator('#pane').inner_text(),name
        pg.click('#pane [data-a=close]');pg.click('nav [data-tab=plan]');pg.wait_for_timeout(200);assert pg.locator('[data-ph]').count()==0,name
        c.close()
    # ---- 5) 縮小・写真の情報が残らない ----
    c,pg=ctx(b,errs);load(pg,TRY,base,'2026-12-18T21:00:00+09:00')
    api_put(pg,'2026-12-18',JPG);r=read_db(pg,'2026-12-18|day')
    assert r['slot']=='day' and r['date']=='2026-12-18' and r['v']==1 and r['at'].startswith('2026-12-18T21:'),r['at']
    assert r['thumbIsBuf'] and r['fullIsBuf']  # Blob では保存しない（iPhone の枠の中で表示が壊れるため）
    assert (r['fw'],r['fh'])==(960,1280) and (r['w'],r['h'])==(960,1280),(r['fw'],r['fh'])  # 縦の写真のまま・長い辺1280
    assert (r['tw'],r['th'])==(240,240)
    assert r['bytes']==len(r['thumb'])+len(r['full'])
    for k in ['thumb','full']:
        bb=bytes(r[k]);assert bb[:2]==b'\xff\xd8'
        assert b'\xff\xe1' not in bb and b'GPS' not in bb and b'Exif' not in bb,k+' に写真の情報が残っている'
    assert sorted(r['keys'])==['at','bytes','date','h','id','slot','thumb','type','v','w'],r['keys']
    sm=make_jpeg(b,300,200,False);api_put(pg,'2026-12-17',sm);r2=read_db(pg,'2026-12-17|day')
    assert (r2['fw'],r2['fh'])==(300,200)  # 小さい写真は大きくしない
    # ---- 6) 設定：写真を使う ----
    pg.reload();pg.wait_for_timeout(700);pg.click('.setbtn');pg.wait_for_timeout(200)
    t=pg.locator('#pane').inner_text();assert '写真を使う' in t and '写真 2枚 · 1MB' in t and '写真はバックアップに入りません' in t,t
    shot(pg,'t32_set')
    pg.click('#pane [data-a=phOn]');pg.wait_for_timeout(150);assert pg.locator('#pane [data-a=phOn]').inner_text()=='オフ'
    assert pg.evaluate("localStorage.getItem('ll-try-photo-off')")=='1'
    pg.click('#pane [data-a=close]');n0=reads(pg)
    pg.click('nav [data-tab=plan]');pg.wait_for_timeout(200)
    for _ in range(3):pg.click('[data-a=calMove][data-n="-1"]');pg.wait_for_timeout(100)
    pg.click('[data-a=calToday]');pg.wait_for_timeout(100)
    assert reads(pg)==n0,'オフなのに IndexedDB を読んだ'
    pg.click('.setbtn');pg.wait_for_timeout(200);pg.click('#pane [data-a=phOn]');pg.wait_for_timeout(300)
    assert pg.evaluate("localStorage.getItem('ll-try-photo-off')") is None and count_db(pg)==2  # 写真は消えていない
    pg.click('#pane [data-a=close]')
    # ---- 7) 開き直しても残る ----
    pg.reload();pg.wait_for_timeout(800);assert count_db(pg)==2 and read_db(pg,'2026-12-18|day')['bytes']==r['bytes']
    # ---- 8) すべての記録を削除で写真も消える ----
    pg.click('.setbtn');pg.wait_for_timeout(200);pg.click('#pane [data-a=wipeAsk]');pg.wait_for_timeout(150);pg.click('#pane [data-a=wipeYes]');pg.wait_for_timeout(400)
    assert count_db(pg)==0 and pg.evaluate("localStorage.getItem('lifelens-try-v1')")=='[]'
    c.close()
    b.close()
print(errs[:3] or 'no errors')
