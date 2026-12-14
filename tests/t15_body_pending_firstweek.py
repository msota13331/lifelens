# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t15_body_pending_firstweek.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
import json
data=json.load(open('tests/perf/data.json'))
small=[x for x in data if x['kind'] in('settings','routine')]+[x for x in data if x['kind']=='entry' and x['a']>=(20800-2)*1440][:6]
U=APP
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.install(time='2026-12-14T21:00:00+09:00')
        pg.goto(U);pg.wait_for_timeout(700)
        pg.click('nav [data-tab=body]');pg.wait_for_timeout(300)
        pg.locator('#view .card').first.screenshot(path=f'tests/out/b_{th}.png')
        pg.click('nav [data-tab=review]');pg.click('[data-a=day][data-n="-7"]');pg.wait_for_timeout(300)
        f=pg.locator('details.fold');print(th,'fold open?',f.get_attribute('open'))
        pg.locator('details.fold summary').click();pg.wait_for_timeout(200);print(th,'after click open?',f.get_attribute('open') is not None)
        pg.locator('.card:has(h2:text("予定と実際"))').screenshot(path=f'tests/out/vp6_{th}.png')
        pg.click('.setbtn');pg.wait_for_timeout(300);pg.locator('#pane').screenshot(path=f'tests/out/set_{th}.png')
        c.close()
    # real mode: 3 years data -> pending banner + sheet
    c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.clock.install(time='2026-12-14T21:00:00+09:00')
    pg.goto(U);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(data));pg.reload();pg.wait_for_timeout(1500)
    bn=pg.locator('[data-a=pendSheet]');print('pend banner:',bn.count(), bn.inner_text() if bn.count() else '')
    if bn.count():
        bn.click();pg.wait_for_timeout(300);pg.locator('#pane').screenshot(path='tests/out/pend.png')
        pg.click('#pane [data-a=confirmDays]');pg.wait_for_timeout(800);print('after confirm banner:',pg.locator('[data-a=pendSheet]').count(),pg.locator('[data-a=goDay].banner').count())
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(500)
    pg.click('[data-a=day][data-n="-7"]');pg.wait_for_timeout(500)
    print('real head:',pg.locator('#view .card p').first.inner_text())
    c.close()
    # first week
    c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.clock.install(time='2026-12-14T21:00:00+09:00')
    pg.goto(U);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(small));pg.reload();pg.wait_for_timeout(1000)
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(300)
    pg.screenshot(path='tests/out/fw.png')
    print(errs or 'no errors')
