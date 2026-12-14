# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t19_notifications.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
import subprocess,time,sys
from playwright.sync_api import sync_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8765'],cwd='.',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
U='http://localhost:8765/'
try:
 with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.clock.install(time='2026-12-14T10:00:00+09:00')
    pg.goto(U);pg.wait_for_timeout(1000)
    pg.click('[data-a=startReal]');pg.wait_for_timeout(300)
    if pg.locator('[data-a=startRealYes]').count():pg.click('[data-a=startRealYes]');pg.wait_for_timeout(500)
    pg.evaluate("""()=>{const a=JSON.parse(localStorage.getItem('lifelens-v1')||'[]');a.push({id:'pT',kind:'plan',title:'歯医者',cat:'other',date:'2026-12-14',s:660,e:720,rem:{m:30}});a.push({id:'pU',kind:'plan',title:'買い物',cat:'other',date:'2026-12-14',s:690,e:720,rem:{m:15}});localStorage.setItem('lifelens-v1',JSON.stringify(a))}""")
    pg.reload();pg.wait_for_timeout(800);pg.close()
    pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.clock.install(time='2026-12-14T11:40:00+09:00')
    pg.goto(U);pg.wait_for_timeout(1500)
    print('missed banner:',pg.locator('#remind.on').inner_text().replace('\n',' / ') if pg.locator('#remind.on').count() else 'none')
    pg.screenshot(path='tests/out/missed.png',clip={'x':0,'y':0,'width':390,'height':300})
    pg.click('#remind [data-a=remClose]')
    pg.click('.setbtn');pg.wait_for_timeout(300)
    print('settings notif:',pg.locator('#pane').inner_text().split('通知')[1][:80].replace('\n',' / '))
    pg.keyboard.press('Escape');pg.wait_for_timeout(300)
    pg.evaluate("askNotif()") if False else None
    print(errs or 'no errors')
finally:
    srv.terminate()
