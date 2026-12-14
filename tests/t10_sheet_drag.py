# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t10_sheet_drag.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,has_touch=True,is_mobile=True);pg=c.new_page()
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(APP);pg.wait_for_timeout(700)
        cdp=c.new_cdp_session(pg)
        def drag(x,y0,y1,steps=10):
            cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y0}]})
            for i in range(1,steps+1):
                cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y0+(y1-y0)*i/steps}]});pg.wait_for_timeout(16)
            cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});pg.wait_for_timeout(400)
        isopen=lambda:pg.evaluate("document.querySelector('#sh').classList.contains('open')")
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(300)
        pg.screenshot(path=f'tests/out/sheet_{th}.png')
        box=pg.locator('#pane').bounding_box()
        drag(195,box['y']+12,box['y']+50);print(th,'small drag stays open:',isopen())
        drag(195,box['y']+12,box['y']+250);print(th,'grab drag closes:',not isopen())
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(300);box=pg.locator('#pane').bounding_box()
        drag(195,box['y']+120,box['y']+360);print(th,'body drag at top closes:',not isopen())
        # long form: scrolled down -> drag down should scroll, not close
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(300);pg.click('#pane [data-a=planForm]');pg.wait_for_timeout(300)
        pg.click('#pane details.more summary');pg.wait_for_timeout(200);pg.evaluate("document.querySelector('#pane').scrollTop=300");pg.wait_for_timeout(100)
        drag(195,500,700);print(th,'scrolled form stays open:',isopen())
        # mouse drag on grab
        box=pg.locator('#pane .grab').bounding_box();pg.mouse.move(195,box['y']+12);pg.mouse.down()
        for i in range(10):pg.mouse.move(195,box['y']+12+25*i);pg.wait_for_timeout(16)
        pg.mouse.up();pg.wait_for_timeout(400);print(th,'mouse grab closes:',not isopen())
        c.close()
    print(errs or 'no errors');b.close()
