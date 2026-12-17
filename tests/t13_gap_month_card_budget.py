# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t13_gap_month_card_budget.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th in ['light','dark']:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.clock.install(time='2026-12-14T17:50:00+09:00')
        pg.on('pageerror',lambda e:errs.append(th+' '+str(e)))
        pg.goto(APP);pg.wait_for_timeout(700)
        print(th,'small gap rows:',pg.locator('.tl.gap.small').count(),pg.locator('.tl.gap.small').first.inner_text().replace('\n',' ') if pg.locator('.tl.gap.small').count() else '')
        pg.locator('.tl').first.locator('xpath=..').screenshot(path=f'tests/out/flow_{th}.png')
        # month review
        pg.click('nav [data-tab=review]');pg.wait_for_timeout(300);pg.click('[data-a=sub][data-v=month]');pg.wait_for_timeout(400)
        pg.screenshot(path=f'tests/out/month_{th}.png',full_page=True)
        print(th,'month rows:',pg.locator('.mrow').count(),pg.locator('.datenav b').first.inner_text())
        pg.click('[data-a=revMon][data-n="-1"]');pg.wait_for_timeout(300);print(th,'prev month:',pg.locator('.datenav b').first.inner_text(),pg.locator('.mrow').count())
        # settings: card day + category budget
        pg.click('.setbtn');pg.wait_for_timeout(300);pg.select_option('#pane [name=cardDay]','10')
        pg.click('#pane [data-a=setTab][data-v=goal]');pg.click('#pane details.more summary');pg.fill('#pane [name=cb_food]','30000');pg.fill('#pane [name=cb_social]','5000')
        pg.locator('#pane').screenshot(path=f'tests/out/catbud_{th}.png')
        pg.click('#pane form[data-f=set] button.pri');pg.wait_for_timeout(300);pg.evaluate("document.querySelector('#sh').classList.remove('open')")
        # card expense
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(250);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(250)
        pg.fill('#pane [name=amt]','12000');pg.click('#pane details.more summary');pg.click('#pane [data-chip=pay][data-v=card]');pg.locator('#pane').screenshot(path=f'tests/out/card_{th}.png');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(400)
        pg.locator('#catcard').screenshot(path=f'tests/out/catcard_{th}.png')
        print(th,'catcard text:',pg.locator('#catcard').inner_text().replace('\n',' ')[:160])
        c.close()
    print(errs or 'no errors');b.close()
