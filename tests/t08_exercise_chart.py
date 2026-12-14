# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t08_exercise_chart.py）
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
        pg.click('nav [data-tab=body]');pg.wait_for_timeout(300);pg.click('[data-a=exView] >> nth=0');pg.wait_for_timeout(400)
        r=lambda:pg.locator('#exrange').inner_text()+' | pts '+str(pg.locator('#exchart [data-a=exDay]').count())+' '+pg.locator('#exdelta').inner_text()
        print(th,'start',r(),'next disabled',pg.locator('#exnext').is_disabled())
        pg.click('#pane [data-a=expan][data-n="-1"]');pg.wait_for_timeout(200);print(th,'prev',r())
        pg.locator('#pane').screenshot(path=f'tests/out/expan_{th}.png')
        pg.click('#exback');pg.wait_for_timeout(200);print(th,'back',r())
        bx=pg.locator('#exchart').bounding_box();x=bx['x']+bx['width']*.3;y=bx['y']+bx['height']*.5
        pg.mouse.move(x,y);pg.mouse.down()
        for i in range(12):pg.mouse.move(x+15*i,y);pg.wait_for_timeout(25)
        pg.mouse.up();pg.wait_for_timeout(300);print(th,'swipe right',r(),'daybox',('トレーニング' in pg.locator('#exday').inner_text()))
        pg.click('#exchart [data-a=exDay] >> nth=2');pg.wait_for_timeout(500);print(th,'tap after swipe opens day:',('のトレーニング' in pg.locator('#exday').inner_text()))
        for i in range(6):pg.click('#pane [data-a=expan][data-n="-1"]') if not pg.locator('#pane [data-a=expan][data-n="-1"]').is_disabled() else None
        print(th,'oldest',r())
        c.close()
    print(errs or 'no errors');b.close()
