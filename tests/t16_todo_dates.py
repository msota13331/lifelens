# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t16_todo_dates.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
U=APP
with sync_playwright() as p:
    b=p.chromium.launch();errs=[]
    for th,t in [('light','2026-12-14T10:00:00+09:00'),('dark','2026-12-14T20:00:00+09:00')]:
        c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.install(time=t);pg.goto(U);pg.wait_for_timeout(800)
        f='form[data-f=quickTask]'
        print(th,'default chip:',pg.locator(f+' .chip.on').inner_text())
        pg.fill(f+' [name=t]','ゴミ出し');pg.press(f+' [name=t]','Enter');pg.wait_for_timeout(300)
        pg.click(f+' [data-v=pick]');pg.wait_for_timeout(200);pg.fill(f+' [name=d]','2026-12-20');pg.fill(f+' [name=t]','年賀状');pg.press(f+' [name=t]','Enter');pg.wait_for_timeout(300)
        card=pg.locator('.card:has(h2:text-is("ToDo"))');card.screenshot(path=f'tests/out/todo_{th}.png')
        print(th,'card:',card.inner_text().replace('\n',' | ')[:300])
        pg.click('[data-a=goTodo]');pg.wait_for_timeout(300);print(th,'todo tab:',pg.locator('form[data-f=quickTask2] .chip.on').inner_text())
        c.close()
    print(errs or 'no errors')
