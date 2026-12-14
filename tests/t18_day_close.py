# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t18_day_close.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
import json
U=APP
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.install(time='2026-12-14T21:30:00+09:00');pg.goto(U);pg.wait_for_timeout(900)
        print(th,'dc card:',pg.locator('[data-a=dcOpen]').count(),'quick card:',pg.locator('h2:text("よく使う支出")').count(),'month card:',pg.locator('h2:text("月のようす")').count())
        pg.locator('[data-a=dcOpen]').screenshot(path=f'tests/out/dc_btn_{th}.png')
        pg.click('[data-a=dcOpen]');pg.wait_for_timeout(300);pg.locator('#pane').screenshot(path=f'tests/out/dc0_{th}.png')
        n0=pg.locator('#pane [data-a=dcPlan][data-v=ok]').count()
        if n0:pg.click('#pane [data-a=dcPlan][data-v=ok] >> nth=0');pg.wait_for_timeout(300)
        print(th,'step0 rows',n0,'->',pg.locator('#pane [data-a=dcPlan][data-v=ok]').count())
        pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(300);pg.locator('#pane').screenshot(path=f'tests/out/dc1_{th}.png')
        if pg.locator('#pane [data-a=dcTx]').count():pg.click('#pane [data-a=dcTx] >> nth=0');pg.wait_for_timeout(300)
        print(th,'step1:',pg.locator('#pane h3').inner_text())
        pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(300);pg.locator('#pane').screenshot(path=f'tests/out/dc2_{th}.png')
        print(th,'step2:',pg.locator('#pane').inner_text()[:80].replace('\n',' '))
        if pg.locator('#pane form[data-f=dcw]').count():pg.click('#pane form[data-f=dcw] button.pri');pg.wait_for_timeout(300)
        else:pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(300)
        pg.fill('#pane [name=t]','ジムの予約');pg.press('#pane [name=t]','Enter');pg.wait_for_timeout(300);pg.locator('#pane').screenshot(path=f'tests/out/dc3_{th}.png')
        print(th,'step3:',pg.locator('#pane').inner_text()[:120].replace('\n',' '))
        pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(300);pg.locator('#pane').screenshot(path=f'tests/out/dc4_{th}.png')
        print(th,'step4:',pg.locator('#pane').inner_text()[:160].replace('\n',' '))
        pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300);print(th,'after:',pg.locator('[data-a=dcOpen]').inner_text().replace('\n',' '))
        # review tab: sample-> week shows current; money records folded
        pg.click('nav [data-tab=review]');pg.wait_for_timeout(300);print(th,'sbar:',pg.locator('.sbar').count())
        pg.click('.seg [data-v=money]');pg.wait_for_timeout(300);print(th,'tx folded:',pg.locator('details[data-fold=tx]').get_attribute('open'))
        c.close()
    print(errs or 'no errors')
