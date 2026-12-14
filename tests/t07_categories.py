# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t07_categories.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th);pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(APP);pg.wait_for_timeout(700)
        pg.click('[data-a=settings]');pg.wait_for_timeout(300)
        # rename 交流 -> 人と会う, new color
        pg.click('#pane [data-a=catEdit][data-k=social]');pg.wait_for_timeout(300)
        pg.fill('#pane [name=n]','人と会う');pg.click('#pane .colr >> nth=8');pg.locator('#pane').screenshot(path=f'tests/out/catform_{th}.png');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        # add new
        pg.click('#pane [data-a=catEdit][data-k=""]');pg.wait_for_timeout(300);pg.fill('#pane [name=n]','習い事');pg.click('#pane .colr >> nth=9');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        # hide 勉強
        pg.click('#pane [data-a=catEdit][data-k=study]');pg.wait_for_timeout(300);pg.check('#pane [name=hidden]');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        txt=pg.locator('#pane').inner_text();print(th,'settings list has:',[x for x in ['人と会う','習い事','（使わない）'] if x in txt])
        pg.evaluate("document.querySelector('#sh').classList.remove('open')");pg.wait_for_timeout(200)
        # plan form chips
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(250);pg.click('#pane [data-a=planForm]');pg.wait_for_timeout(250)
        chips=pg.locator('#pane [data-chip=cat]').all_inner_texts();print(th,'chips:',chips)
        pg.fill('#pane [name=title]','ピアノ');pg.locator('#pane [data-chip=cat]',has_text='習い事').click();pg.fill('#pane [name=s]','19:00');pg.fill('#pane [name=e]','20:00');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300);print(th,'calendar shows piano:','ピアノ' in pg.locator('.calm').inner_text())
        # week view legend uses names
        pg.click('nav [data-tab=review]');pg.wait_for_timeout(300);print(th,'week has 人と会う or 勉強 still for past:',[x for x in ['人と会う','勉強','交流'] if x in pg.locator('#app').inner_text()])
        c.close()
    print(errs or 'no errors');b.close()
