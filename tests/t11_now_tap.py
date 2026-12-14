# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t11_now_tap.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        for t in ['08:43','10:00']:
            c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.clock.install(time=f'2026-12-14T{t}:00+09:00')
            pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.goto(APP);pg.wait_for_timeout(700)
            card=pg.locator('.card').first
            if t=='08:43':card.screenshot(path=f'tests/out/nowtap_{th}.png')
            btns=card.locator('[data-a=routines],[data-a=editPlan]')
            print(th,t,'tappable rows:',btns.count())
            btns.first.click();pg.wait_for_timeout(300);print(th,t,'opened:',pg.locator('#pane h2').inner_text())
            c.close()
    print(errs or 'no errors');b.close()
