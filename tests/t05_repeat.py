# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t05_repeat.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th);pg=c.new_page()
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.install(time='2026-12-14T20:00:00+09:00')  # 時刻を固定（12-22 を過ぎても 12-22 が未来の日のまま）
        pg.goto(APP);pg.wait_for_timeout(700)
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(300);pg.click('#pane [data-a=planForm]');pg.wait_for_timeout(300)
        pg.fill('#pane [name=title]','レッスン');pg.fill('#pane [name=date]','2026-12-15');pg.fill('#pane [name=s]','19:00');pg.fill('#pane [name=e]','20:00')
        pg.click('#pane details.more summary') if not pg.locator('#pane details.more[open]').count() else None;pg.click('#pane [data-chip=rep][data-v=weekly]');pg.wait_for_timeout(200)
        print(th,'checked days',[i for i in range(7) if pg.is_checked(f'#pane [name=d{i}]')])
        pg.locator('#pane').screenshot(path=f'tests/out/rep_{th}.png')
        pg.click('#pane form button.pri');pg.wait_for_timeout(300);print(th,'toast',pg.locator('#toast').inner_text()[:30])
        pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);pg.click('[data-a=pick][data-d="2026-12-22"]');pg.wait_for_timeout(300)
        txt=pg.locator('#dayv').inner_text();print(th,'22nd has lesson:','レッスン' in txt)
        pg.click('#dayv [data-a=routines] >> text=レッスン');pg.wait_for_timeout(300);print(th,'opened editor:',pg.locator('#pane h2').inner_text())
        c.close()
    print(errs or 'no errors');b.close()
