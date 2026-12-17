# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t24_qa_fixes.py）
# 第1段階 QA（2026-12-17）で見つかったバグ B1〜B7 と iPhone SE の2件を直したことの確認
# くわしくは docs/qa/2026-12-17-第1段階.md
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
FLOW='.card:has(h2:text("今日の流れ"))'
def ctx(b,w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo');return c,c.new_page()
def start_real(pg,t='2026-12-17T12:30:00+09:00'):
    pg.clock.install(time=t);pg.goto(APP);pg.wait_for_timeout(600)
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(700)
def open_tx(pg):pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200)
def tx(pg,amt,mc=None,date=None):
    open_tx(pg)
    if mc:
        if not pg.locator(f'#pane [data-chip=mc][data-v={mc}]').is_visible():pg.click('#pane [data-a=mcAll]')
        pg.click(f'#pane [data-chip=mc][data-v={mc}]')
    if date:pg.click('#pane details.more summary');pg.fill('#pane [name=date]',date)
    pg.fill('#pane [name=amt]',amt);pg.click('#pane form button.pri');pg.wait_for_timeout(300)
def txs(pg):return [o for o in pg.evaluate(LS) if o['kind']=='tx']
with sync_playwright() as p:
    b=p.chromium.launch()
    # B1：家賃（住居）のあと、使いみちを触らずに入れた支出は固定費にならない（食費）
    c,pg=ctx(b);start_real(pg)
    tx(pg,'80000','home');tx(pg,'680')
    t=txs(pg)[-1];assert t['mc']=='food' and t['fixed'] is False,t
    c.close()
    # B2：startAt が未来（時計を戻した）でも、終わった予定にボタンが出る。データは書きかえない（計算で読みかえる）
    fut=[dict(x) for x in base]
    for x in fut:
        if x['id']=='settings':x['startAt']=DN('2026-12-20')*1440+600
    c,pg=ctx(b);load(pg,fut,'2026-12-17T21:00:00+09:00')
    assert pg.locator(FLOW+' [data-a=confirm]').count()>0,pg.locator(FLOW).inner_text()[:200]
    assert pg.evaluate('startAbs()')==DN('2026-12-17')*1440  # 記録がなければ今日の0時
    assert pg.evaluate(LS)==fut  # 何も書き込まない
    c.close()
    # 記録があれば、いちばん古い記録から。翌日に前日の未確認バナーが出る
    lo=DN('2026-12-17')*1440
    fut2=fut+[{'id':'e1','kind':'entry','a':lo+780,'b':lo+840,'cat':'study','title':'勉強'}]
    c,pg=ctx(b);load(pg,fut2,'2026-12-17T21:00:00+09:00')
    assert pg.evaluate('startAbs()')==lo+780
    pg.clock.fast_forward('24:00:00');pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
    assert pg.locator('[data-a=goDay].banner').count()==1
    # 時計が startAt を過ぎたら元の扱い（startAt）に戻る
    pg.clock.set_system_time('2026-12-20T12:00:00+09:00');pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
    assert pg.evaluate('startAbs()')==DN('2026-12-20')*1440+600
    assert pg.evaluate(LS)==fut2
    c.close()
    # 時計が進んだ端末で始めた → 時計を直した。くり返しの予定も今日から出る（from は書きかえない）
    c,pg=ctx(b);start_real(pg,'2026-12-20T10:00:00+09:00')
    arr=pg.evaluate(LS)
    pg.clock.set_system_time('2026-12-17T21:00:00+09:00');pg.reload();pg.wait_for_timeout(700)
    assert pg.locator(FLOW+' [data-a=confirm]').count()>0 and pg.evaluate(LS)==arr
    assert all(o['from']=='2026-12-20' for o in arr if o['kind']=='routine')
    c.close()
    # 時差のある所（ロサンゼルス）で同じデータを開いても、何も書き込まれず予定が出る
    c,pg=ctx(b);start_real(pg);arr=pg.evaluate(LS);c.close()
    c=b.new_context(viewport={'width':390,'height':844},timezone_id='America/Los_Angeles');pg=c.new_page()
    pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(700)
    assert pg.locator(FLOW+' [data-a=confirm]').count()>0,pg.locator(FLOW).inner_text()[:200]
    for t in ['plan','review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(200)
    assert pg.evaluate(LS)==arr
    c.close()
    # ふつうに始めたデータ（startAt が過去）は書きかえない
    c,pg=ctx(b);start_real(pg);a1=pg.evaluate(LS);pg.reload();pg.wait_for_timeout(500);assert pg.evaluate(LS)==a1
    c.close()
    # B3：予算0・収入0のホーム「今月のようす」は「支出 ¥680」
    c,pg=ctx(b);start_real(pg);tx(pg,'680','food')
    pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));const s=a.find(o=>o.id==='settings');s.home=[{k:'flow',on:true},{k:'month',on:true}];localStorage.setItem('lifelens-v1',JSON.stringify(a))}")
    pg.reload();pg.wait_for_timeout(600)
    mc=pg.locator('.card:has(h2:text("12月のようす"))').inner_text()
    assert '−¥680' not in mc and '支出' in mc and '¥680' in mc and '収支' not in mc,mc
    c.close()
    # B4：お金・体重だけの人の週ふりかえりは「まだ活動の記録がありません」
    mo=base+[{'id':'w:2026-12-15','kind':'w','date':'2026-12-15','kg':70.1},{'id':'x1','kind':'tx','type':'out','amt':500,'mc':'food','date':'2026-12-16','memo':''},{'id':'x2','kind':'tx','type':'out','amt':500,'mc':'food','date':'2026-12-17','memo':''}]
    c,pg=ctx(b);load(pg,mo,'2026-12-17T21:00:00+09:00');pg.click('nav [data-tab=review]');pg.wait_for_timeout(300);v=pg.locator('#view').inner_text()
    assert '記録をはじめて 3日' in v and 'この週はまだ活動の記録がありません' in v and 'この週はまだ記録がありません' not in v,v[:300]
    c.close()
    # B5：始めたあとに先月の日付で入れた支出が月ごとの収支に出て、平均もその月から
    c,pg=ctx(b);start_real(pg);tx(pg,'80000','home','2026-11-25')
    pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(400)
    t=pg.locator('#mchart').text_content();assert '11月' in t and '10月' not in t,t
    assert '8万 足りない' in pg.locator('#mrange').inner_text(),pg.locator('#mrange').inner_text()
    pg.click('[data-a=mpan][data-n="-1"]');pg.wait_for_timeout(200)
    assert pg.locator('[data-a=mpan][data-n="-1"]').is_disabled()  # 右端が11月まで。それより前へは動かない
    c.close()
    # B6：始める前の日に記録を足すと、その日の円は最初の記録からの割合（2時間÷10時間＝20%）
    c,pg=ctx(b);start_real(pg)
    lo=DN('2026-12-16')*1440
    pg.evaluate("e=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));a.push(e);localStorage.setItem('lifelens-v1',JSON.stringify(a))}",{'id':'pre','kind':'entry','a':lo+840,'b':lo+960,'cat':'study','title':'勉強'})
    pg.reload();pg.wait_for_timeout(600)
    pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='goDay';b.dataset.d='2026-12-16';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(300)
    svg=pg.locator('#view svg[aria-label^="24時間の円"]').first.text_content()
    assert '—' not in svg and '20%' in svg,svg
    c.close()
    # B7：小数・マイナスははじく。全角数字・カンマは受け付ける
    c,pg=ctx(b);start_real(pg)
    for amt,err in [('1.5','小数は入れられません'),('-500','マイナスは入れられません')]:
        open_tx(pg);pg.fill('#pane [name=amt]',amt);pg.click('#pane form button.pri');pg.wait_for_timeout(200)
        assert pg.locator('#pane .err').first.inner_text()==err,pg.locator('#pane .err').first.inner_text()
        pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
    assert txs(pg)==[]
    tx(pg,'１２００','food');tx(pg,'3,400','food')
    assert sorted(x['amt'] for x in txs(pg))==[1200,3400],txs(pg)
    c.close()
    # iPhone SE：キーボードが出た高さ（320×308）でも保存ボタンが見える／初日のふりかえりで「今日の予定を確認する」が見える
    c,pg=ctx(b,320,568);start_real(pg)
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(300)
    assert pg.locator('h2:has-text("記録をはじめて")').count()==0  # 0日のカードは出さない
    bb=pg.locator('[data-a=goFlow]').bounding_box();nv=pg.locator('nav').bounding_box()
    assert bb['y']+bb['height']<=nv['y'],(bb,nv)
    pg.screenshot(path='tests/out/t24_se_review.png')
    pg.click('nav [data-tab=today]');pg.set_viewport_size({'width':320,'height':308});open_tx(pg)
    sv=pg.locator('#pane form button.pri').bounding_box()
    assert sv['y']+sv['height']<=308,sv
    pg.screenshot(path='tests/out/t24_se_keyboard.png')
    c.close()
    b.close()
print('no errors')
