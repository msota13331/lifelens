# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t09_weight_pan.py）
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
        r=lambda:pg.locator('#wrange').inner_text()
        print(th,'start',r(),pg.locator('#wnext').is_disabled())
        pg.click('#wprev');pg.wait_for_timeout(200);print(th,'prev',r())
        pg.locator('.card').first.screenshot(path=f'tests/out/wpan_{th}.png')
        pg.click('#wback');pg.wait_for_timeout(200);print(th,'back',r())
        bx=pg.locator('#wchart').bounding_box();x=bx['x']+bx['width']*.3;y=bx['y']+bx['height']*.5
        pg.mouse.move(x,y);pg.mouse.down()
        for i in range(12):pg.mouse.move(x+15*i,y);pg.wait_for_timeout(25)
        pg.mouse.up();pg.wait_for_timeout(300);print(th,'swipe',r())
        pg.click('[data-a=wr][data-v="0"]');pg.wait_for_timeout(300);print(th,'all nav hidden',pg.locator('#wnav').is_hidden())
        c.close()
    print(errs or 'no errors');b.close()
