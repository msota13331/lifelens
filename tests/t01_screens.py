# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t01_screens.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
U=APP
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.clock.install(time='2026-12-14T10:05:00+09:00')
        pg.on('pageerror',lambda e:errs.append(th+' '+str(e)))
        pg.goto(U);pg.wait_for_timeout(700)
        h2=lambda:[x for x in pg.locator('#view .card h2').all_inner_texts()]
        print(th,'home cards:',h2())
        # plan form folded
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(250);pg.click('#pane [data-a=planForm]');pg.wait_for_timeout(250)
        print(th,'rep visible when folded:',pg.locator('#pane [data-chip=rep]').first.is_visible())
        pg.locator('#pane').screenshot(path=f'tests/out/plan_{th}.png')
        pg.click('#pane details.more summary');pg.wait_for_timeout(200);print(th,'rep visible when open:',pg.locator('#pane [data-chip=rep]').first.is_visible())
        pg.fill('#pane [name=title]','テスト');pg.click('#pane [data-chip=rem][data-v="10"]');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        # home order: move todo to top, hide quick
        pg.click('.setbtn');pg.wait_for_timeout(300);pg.click('#pane [data-a=homeForm]');pg.wait_for_timeout(300)
        pg.click('#pane [data-a=homeMv][data-i="1"][data-n="-1"]');pg.wait_for_timeout(200);pg.uncheck('#pane [data-hk=quick]');pg.wait_for_timeout(200)
        pg.locator('#pane').screenshot(path=f'tests/out/homeform_{th}.png')
        pg.click('#pane [data-a=close]');pg.wait_for_timeout(300);print(th,'home cards after:',h2())
        # setup flow
        pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(400)
        print(th,'setup opened:',pg.locator('#pane h2').inner_text())
        pg.locator('#pane').screenshot(path=f'tests/out/setup_{th}.png')
        pg.fill('#pane [name=wake]','06:30');pg.fill('#pane [name=bed]','23:00');pg.fill('#pane [name=budget]','80000');pg.fill('#pane [name=goal]','64.5');pg.click('#pane form button.pri');pg.wait_for_timeout(400)
        print(th,'after setup toast:',pg.locator('#toast').inner_text()[:20])
        pg.click('nav [data-tab=body]');pg.wait_for_timeout(300);print(th,'goal row:',pg.locator('.goalrow').inner_text().replace('\n',' ') if pg.locator('.goalrow').count() else '（体重0件なので出さない）')
        pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-15"]');pg.wait_for_timeout(300);print(th,'15th has 23:00 sleep:','23:00' in pg.locator('#app').inner_text(), '06:30' in pg.locator('#app').inner_text())
        c.close()
    print(errs or 'no errors');b.close()
