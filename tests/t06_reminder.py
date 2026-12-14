# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t06_reminder.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.clock.install(time='2026-12-14T10:00:00+09:00')
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(APP);pg.wait_for_timeout(700)
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(250);pg.click('#pane [data-a=planForm]');pg.wait_for_timeout(250)
        pg.fill('#pane [name=title]','歯医者');pg.fill('#pane [name=date]','2026-12-14');pg.fill('#pane [name=s]','10:15');pg.fill('#pane [name=e]','11:00')
        pg.click('#pane details.more summary') if not pg.locator('#pane details.more[open]').count() else None;pg.click('#pane [data-chip=rem][data-v="10"]');pg.locator('#pane').screenshot(path=f'tests/out/rem_form_{th}.png')
        pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        # weekly lesson with 'at' reminder 前日 21:00
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(250);pg.click('#pane [data-a=planForm]');pg.wait_for_timeout(250)
        pg.fill('#pane [name=title]','英会話');pg.fill('#pane [name=date]','2026-12-15');pg.fill('#pane [name=s]','19:00');pg.fill('#pane [name=e]','20:00');pg.click('#pane details.more summary') if not pg.locator('#pane details.more[open]').count() else None;pg.click('#pane [data-chip=rep][data-v=weekly]')
        pg.click('#pane details.more summary') if not pg.locator('#pane details.more[open]').count() else None;pg.click('#pane [data-chip=rem][data-v=at]');pg.select_option('#pane [name=remd]','-1');pg.fill('#pane [name=remt]','21:00');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        print(th,'remind visible before:',pg.locator('#remind.on').count())
        pg.clock.run_for(6*60*1000);pg.wait_for_timeout(300)
        print(th,'after 6min:',pg.locator('#remind.on').count(),pg.locator('#remind').inner_text().replace('\n',' ') if pg.locator('#remind').count() else '')
        pg.screenshot(path=f'tests/out/rem_toast_{th}.png')
        pg.click('#remind [data-a=remClose]');pg.wait_for_timeout(300)
        # edit lesson from calendar -> reminder preserved
        pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-22"]');pg.wait_for_timeout(300)
        print(th,'list shows bell:','🔔' in pg.locator('#app').inner_text())
        pg.click('[data-a=routines] >> text=英会話');pg.wait_for_timeout(300)
        print(th,'routine form rem:',pg.input_value('#pane [name=rem]'),pg.input_value('#pane [name=remd]'),pg.input_value('#pane [name=remt]'))
        pg.click('#pane [data-a=close]') if pg.locator('#pane [data-a=close]').count() else None
        c.close()
    print(errs or 'no errors');b.close()
