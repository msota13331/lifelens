# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t04_plan_form.py）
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
        def openf():
            pg.click('[data-a=recMenu]');pg.wait_for_timeout(250);pg.click('#pane [data-a=planForm]');pg.wait_for_timeout(250)
        openf();pg.locator('#pane').screenshot(path=f'tests/out/pf_{th}.png')
        # timed multi-day trip
        pg.fill('#pane [name=title]','京都旅行');pg.fill('#pane [name=date]','2026-12-14');pg.fill('#pane [name=s]','10:00');pg.fill('#pane [name=end]','2026-12-16');pg.fill('#pane [name=e]','18:00')
        pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        # overnight normal
        openf();pg.fill('#pane [name=title]','夜勤');pg.fill('#pane [name=date]','2026-12-17');pg.fill('#pane [name=s]','23:00');pg.fill('#pane [name=end]','2026-12-18');pg.fill('#pane [name=e]','06:00');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        # same-day end before start, should be treated as next day
        openf();pg.fill('#pane [name=title]','飲み会');pg.fill('#pane [name=date]','2026-12-18');pg.fill('#pane [name=s]','22:00');pg.fill('#pane [name=end]','2026-12-18');pg.fill('#pane [name=e]','01:00');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        print(th,'err after same-day reversed:',pg.locator('#pane #err').inner_text() if pg.locator('#pane #err').count() else 'closed')
        if pg.locator('#pane #err').count():pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
        # allday toggle
        openf();pg.fill('#pane [name=title]','休み');pg.fill('#pane [name=date]','2026-12-25');pg.check('#pane [name=allday]');pg.wait_for_timeout(100)
        print(th,'times hidden',pg.locator('#pane [name=s]').is_hidden());pg.locator('#pane').screenshot(path=f'tests/out/pf_ad_{th}.png');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        # dur chip sets end date
        openf();pg.fill('#pane [name=date]','2026-12-20');pg.fill('#pane [name=s]','23:00');pg.click('#pane [data-dur="120"]');print(th,'dur->',pg.input_value('#pane [name=end]'),pg.input_value('#pane [name=e]'));pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
        pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300)
        cal=pg.locator('.calm').inner_text();print(th,'cal has',[x for x in ['京都旅行','夜勤','休み'] if x in cal])
        pg.locator('.card').filter(has=pg.locator('.calm')).screenshot(path=f'tests/out/pf_cal_{th}.png')
        pg.evaluate("d=>{const b=document.createElement('button');b.dataset.a='goDay';b.dataset.d=d;document.body.append(b);b.click();b.remove()}",'2026-12-15');pg.wait_for_timeout(300);print(th,'day15 banner:',pg.locator('#app').inner_text().count('京都旅行'),'ring?',pg.locator('#dayv svg').count())
        pg.click('[data-a=editPlan] >> nth=0');pg.wait_for_timeout(300);print(th,'edit values',pg.input_value('#pane [name=date]'),pg.input_value('#pane [name=s]'),pg.input_value('#pane [name=end]'),pg.input_value('#pane [name=e]'))
        c.close()
    print(errs or 'no errors');b.close()
