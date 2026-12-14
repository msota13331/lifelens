# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t12_goal.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th);pg=c.new_page()
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(APP);pg.wait_for_timeout(700)
        pg.click('nav [data-tab=body]');pg.wait_for_timeout(400)
        pg.locator('.card').first.screenshot(path=f'tests/out/g0_{th}.png')
        pg.click('.goalrow [data-a=goalForm]');pg.wait_for_timeout(300);pg.click('#pane [data-step="-0.5"]');pg.fill('#pane [name=by]','2027-03-31')
        pg.locator('#pane').screenshot(path=f'tests/out/gform_{th}.png')
        pg.click('#pane form button.pri');pg.wait_for_timeout(400)
        print(th,'tile:',pg.locator('.goalrow').inner_text().replace('\n',' / '))
        pg.locator('.card').first.screenshot(path=f'tests/out/g1_{th}.png')
        pg.click('.goalrow [data-a=goalForm]');pg.wait_for_timeout(300);pg.click('#pane [data-a=goalClear]');pg.wait_for_timeout(400)
        print(th,'cleared tile:',pg.locator('.goalrow').inner_text().replace('\n',' / '))
        pg.click('nav [data-tab=today]');pg.wait_for_timeout(200);pg.click('[data-a=settings]');pg.wait_for_timeout(300);print(th,'settings has goal field',pg.locator('#pane [name=goalKg]').count())
        pg.click('#pane form[data-f=set] button.pri');pg.wait_for_timeout(200);print(th,'settings save toast',pg.locator('#toast').inner_text()[:12])
        c.close()
    print(errs or 'no errors');b.close()
