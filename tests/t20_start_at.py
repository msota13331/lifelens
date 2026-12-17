# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t20_start_at.py）
# 第1段階 作業1：始めた時刻（startAt）より前を数えない・古いデータを壊さない・お知らせの位置
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
data=json.load(open('tests/perf/data.json'))
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
FLOW='.card:has(h2:text("今日の流れ"))'
def ctx(b,th='light',w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def start_real(pg):
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
def flow_row(pg,title):return pg.locator(FLOW+' .tl',has=pg.locator('b',has_text=title)).first
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    # 1) 12:30 に始める → startAt が入る。21:00 に開いて、前の時間を責めない
    for th in ['light','dark']:
        c,pg=ctx(b,th)
        pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(700)
        start_real(pg)
        st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0]
        assert st.get('startAt')==DN('2026-12-17')*1440+750,st
        pg.clock.fast_forward('08:30:00');pg.wait_for_timeout(100);pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
        ft=pg.locator(FLOW).inner_text()
        assert '00:00〜' not in ft,ft
        assert flow_row(pg,'朝食・身支度').locator('[data-a=confirm]').count()==0  # 始める前に終わった予定：ボタンなし
        assert 'tlp' in flow_row(pg,'朝食・身支度').get_attribute('class')          # 薄い
        assert flow_row(pg,'仕事').locator('[data-a=confirm]').count()==1          # 12:30 をまたぐ予定：ボタンあり
        assert flow_row(pg,'夕食').locator('[data-a=confirm]').count()==1
        assert '未確認2件' in ft,ft                                                  # 仕事・夕食の2件だけ
        flow_row(pg,'朝食・身支度').locator('.tl-main').click();pg.wait_for_timeout(300)  # 押すと編集はできる
        assert pg.locator('#sh.open').count()==1;pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
        pg.locator(FLOW).screenshot(path=f'tests/out/t20_flow_{th}.png')
        # ふりかえりの未記録：13:00〜14:00 を1件記録 → 12:30〜21:00（510分）のうち60分
        lo=DN('2026-12-17')*1440
        pg.evaluate("e=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));a.push(e);localStorage.setItem('lifelens-v1',JSON.stringify(a))}",{'id':'t20e','kind':'entry','a':lo+780,'b':lo+840,'cat':'study','title':'勉強'})
        pg.reload();pg.wait_for_timeout(600);pg.click('nav [data-tab=review]');pg.wait_for_timeout(400)
        dn_=pg.locator('.card:has(h2:text("何に使ったか"))').inner_text()
        assert '未記録\n88%' in dn_,dn_
        # 翌朝：昨日の未確認は始めた時刻より後の2件だけ（夕食・仕事。勉強の記録は仕事と重なるが仕事の9割未満）
        pg.clock.fast_forward('12:00:00');pg.wait_for_timeout(100);pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
        bn=pg.locator('[data-a=goDay].banner')
        assert bn.count()==1 and '2件' in bn.inner_text(),bn.all_inner_texts()
        c.close()
    # 2) startAt のない古いデータ：いちばん古い記録（12/10 9:00）より前を「記録のない時間」にしない
    lo=DN('2026-12-10')*1440
    old=[x for x in data if x['kind'] in('settings','routine')]+[{'id':'e1','kind':'entry','a':lo+540,'b':lo+600,'cat':'work','title':'仕事'}]
    c,pg=ctx(b);pg.clock.install(time='2026-12-14T21:00:00+09:00');pg.goto(APP)
    pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(old));pg.reload();pg.wait_for_timeout(700)
    # 12/10 の日の画面を開く（ボタンを作って押す）
    pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='goDay';b.dataset.d='2026-12-10';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(400)
    gc=pg.locator('.card:has(h2:text("記録のない時間"))')
    assert gc.count()==1 and '00:00–' not in gc.inner_text() and '10:00–' in gc.inner_text(),gc.all_inner_texts()
    assert all('startAt' not in o for o in pg.evaluate(LS)),'古いデータに startAt を書いた'
    c.close()
    # 3) 記録0件・startAt なし：今と同じ（00:00〜 の「記録していません」が出る）
    none=[x for x in data if x['kind'] in('settings','routine')]
    c,pg=ctx(b);pg.clock.install(time='2026-12-14T21:00:00+09:00');pg.goto(APP)
    pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(none));pg.reload();pg.wait_for_timeout(700)
    assert '00:00〜21:00 は記録していません' in pg.locator(FLOW).inner_text()
    c.close()
    # 4) 古いデータ（3年分・startAt なし）を壊さない・勝手に書き込まない
    c,pg=ctx(b);pg.clock.install(time='2026-12-14T20:00:00+09:00');pg.goto(APP)
    pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(data));pg.reload();pg.wait_for_timeout(1500)
    for t in ['plan','review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(300)
    pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=month]');pg.wait_for_timeout(300);pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(300)
    pg.click('[data-a=recMenu]');pg.wait_for_timeout(200);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200);pg.fill('#pane [name=amt]','500');pg.click('#pane form button.pri');pg.wait_for_timeout(400)
    now=pg.evaluate(LS);byid={o['id']:o for o in now}
    assert len(now)==len(data)+1,(len(now),len(data))
    assert all(byid.get(o['id'])==o for o in data),'元の記録が変わった'
    assert 'startAt' not in byid['settings']
    # 5) お知らせ：ナビ（＋ボタン）より上。シートを開くと消える
    tb=pg.locator('#toast').bounding_box();rb=pg.locator('nav .rec span').bounding_box()
    assert 'on' in pg.locator('#toast').get_attribute('class')
    assert tb['y']+tb['height']<=rb['y'],(tb,rb)
    pg.click('[data-a=recMenu]');pg.wait_for_timeout(200)
    assert 'on' not in pg.locator('#toast').get_attribute('class')
    pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
    # 元に戻す付きは7秒後も出ていて押せる
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
    sk=pg.locator(FLOW+' [data-a=skip]').first;sk.click();pg.wait_for_timeout(200)
    pg.clock.run_for(7000);pg.wait_for_timeout(100)
    assert 'on' in pg.locator('#toast').get_attribute('class') and pg.locator('#toast button').count()==1
    pg.locator('#toast').screenshot(path='tests/out/t20_toast.png')
    pg.clock.run_for(3000);pg.wait_for_timeout(100)
    assert 'on' not in pg.locator('#toast').get_attribute('class')
    c.close()
    # 6) iPhone SE・ダークで今日の画面がくずれない（スクリーンショット）
    for th in ['light','dark']:
        c,pg=ctx(b,th,320,568);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg)
        pg.clock.fast_forward('08:30:00');pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
        assert pg.evaluate('document.documentElement.scrollWidth')<=320
        pg.screenshot(path=f'tests/out/t20_se_{th}.png',full_page=True);c.close()
    print(errs or 'no errors')
    assert not errs
