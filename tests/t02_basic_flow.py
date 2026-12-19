# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t02_basic_flow.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
out='tests/out/'
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,color_scheme=th);pg=c.new_page()
        pg.on('pageerror',lambda e:errs.append(th+' '+str(e)))
        pg.goto(APP);pg.wait_for_timeout(800)
        css='nav{position:static!important}#app{padding-bottom:16px!important}'
        pg.add_style_tag(content=css);pg.screenshot(path=out+f'home_{th}.png',full_page=True)
        if th=='light':
            pg.click('[data-a=dcOpen]');pg.wait_for_timeout(300);pg.click('#pane [data-a=dcGo][data-n="1"]');pg.wait_for_timeout(300);n0=len(pg.locator('#pane [data-a=dcTx]').all());pg.click('#pane [data-a=dcTx]');pg.wait_for_timeout(300);print('quickTx chips',n0,'toast',pg.locator('#toast').inner_text()[:40]);pg.keyboard.press('Escape');pg.wait_for_timeout(300)
            pg.click('[data-a=goDay]');pg.wait_for_timeout(400);print('goDay -> tab plan dayv:',pg.locator('#dayv').count(),pg.evaluate('location.hash'))
        pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300)
        pg.evaluate("d=>{const b=document.createElement('button');b.dataset.a='goDay';b.dataset.d=d;document.body.append(b);b.click();b.remove()}",'2026-12-09');  # 過去の日はカレンダーからだと「その日のページ」なので、1日の画面は goDay で開く
        pg.wait_for_timeout(400);pg.add_style_tag(content=css);pg.screenshot(path=out+f'past_{th}.png',full_page=True)
        pg.click('[data-a=calToday]');pg.wait_for_timeout(400);pg.add_style_tag(content=css);pg.screenshot(path=out+f'todayday_{th}.png',full_page=True)
        pg.click('[data-a=calBack]');pg.wait_for_timeout(300);pg.evaluate("d=>{const b=document.createElement('button');b.dataset.a='goDay';b.dataset.d=d;document.body.append(b);b.click();b.remove()}",'2026-12-16');pg.wait_for_timeout(400);print(th,'future has ring?',pg.locator('#dayv svg').count())
        pg.click('nav [data-tab=review]');pg.wait_for_timeout(300);print(th,'review segs',pg.locator('.seg').first.inner_text().replace('\n','/'))
        pg.add_style_tag(content=css);pg.screenshot(path=out+f'week_{th}.png',full_page=True)
        pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(400)
        pg.locator('#mchart').scroll_into_view_if_needed();bx=pg.locator('#mchart').bounding_box()
        pg.mouse.click(bx['x']+bx['width']*0.45,bx['y']+bx['height']*0.6);pg.wait_for_timeout(400)
        print(th,'cat title after bar tap:',pg.locator('#catcard h2').inner_text())
        pg.add_style_tag(content=css);pg.screenshot(path=out+f'money_{th}.png',full_page=True)
        c.close()
    print(errs or 'no errors');b.close()
