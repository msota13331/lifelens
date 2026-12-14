# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t17_rhythm.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
U=APP
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.install(time='2026-12-14T21:00:00+09:00');pg.goto(U);pg.wait_for_timeout(800)
        pg.click('[data-a=startReal]');pg.wait_for_timeout(300)
        if pg.locator('[data-a=startRealYes]').count():pg.click('[data-a=startRealYes]');pg.wait_for_timeout(500)
        pg.click('#pane form button.pri');pg.wait_for_timeout(400)  # first setup with defaults
        pg.click('.setbtn');pg.wait_for_timeout(300)
        print(th,'row:',pg.locator('#pane [data-a=rhythm]').inner_text().replace('\n',' '))
        pg.locator('#pane').screenshot(path=f'tests/out/rh_set_{th}.png')
        pg.click('#pane [data-a=rhythm]');pg.wait_for_timeout(300)
        print(th,'prefill wake:',pg.input_value('#pane [name=wake]'),'ws:',pg.input_value('#pane [name=ws]'))
        pg.fill('#pane [name=wake]','06:30');pg.fill('#pane [name=bed]','23:00');pg.click('#pane form button.pri');pg.wait_for_timeout(400)
        print(th,'after:',pg.locator('#pane [data-a=rhythm]').inner_text().replace('\n',' '))
        n=pg.evaluate("JSON.parse(localStorage.getItem('lifelens-v1')).filter(x=>x.kind==='routine').map(x=>x.title+':'+x.s+'-'+x.e+':'+(x.from||'')+'~'+(x.until||'')).join(' | ')")
        print(th,'routines:',n)
        c.close()
    print(errs or 'no errors')
