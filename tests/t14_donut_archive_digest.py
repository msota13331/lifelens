# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t14_donut_archive_digest.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(APP);pg.wait_for_timeout(800)
        d=pg.locator('.dig');print(th,'digest on today:',d.count())
        if d.count():d.screenshot(path=f'tests/out/dig_{th}.png')
        pg.click('nav [data-tab=review]');pg.wait_for_timeout(200)
        pg.click('[data-a=day][data-n="-7"]');pg.wait_for_timeout(200)
        pg.locator('.card:has(h2:text("何に使ったか"))').screenshot(path=f'tests/out/dn_{th}.png')
        pg.click('[data-a=dnAwake][data-v="1"]');pg.wait_for_timeout(200)
        pg.locator('.card:has(h2:text("何に使ったか"))').screenshot(path=f'tests/out/dn2_{th}.png')
        pg.locator('.card:has(h2:text("これまでのまとめ"))').screenshot(path=f'tests/out/arc_{th}.png')
        pg.click('.seg2 [data-v=month]');pg.wait_for_timeout(200)
        pg.screenshot(path=f'tests/out/mo_{th}.png',full_page=True)
        pg.click('.seg [data-v=money]');pg.wait_for_timeout(300)
        pg.locator('#catcard').screenshot(path=f'tests/out/cc_{th}.png')
        pg.click('#catcard [data-a=catVar][data-v="1"]');pg.wait_for_timeout(300)
        pg.locator('#catcard').screenshot(path=f'tests/out/cc2_{th}.png')
        pg.click('nav [data-tab=today]');pg.wait_for_timeout(200)
        if pg.locator('.dig').count():
            pg.click('.dig [data-a=digDone] >> nth=1');pg.wait_for_timeout(300);print(th,'after read:',pg.locator('.dig').count())
        c.close()
    print(errs or 'no errors')
