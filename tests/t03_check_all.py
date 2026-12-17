# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t03_check_all.py）
import os
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
out='tests/out/'
flows=[('a_today',[]),('b_day',['[data-tab=review]']),('c_week',['[data-tab=review]','[data-v=week]']),('d_money',['[data-tab=review]','[data-v=money]']),('e_body',['[data-tab=body]']),
('f_menu_act',['[data-a=recMenu]','#pane [data-a=actForm]']),('g_act_past',['[data-a=recMenu]','#pane [data-a=actForm]','#pane [data-a=actMode][data-v=past]']),
('h_tx',['[data-a=recMenu]','#pane [data-a=txForm]','#pane details.more summary','#pane [data-fill=tx]']),('i_settings',['[data-a=settings]']),('j_gap_free',['[data-a=freeGap]']),
('k_session',['[data-tab=body]','[data-a=startSes]','[data-a=sesOk]']),('l_endses',['[data-tab=body]','[data-a=startSes]','[data-a=sesOk]','[data-a=endSes]']),
('m_task',['[data-tab=plan]','[data-v=todo]','[data-a=taskForm]','#pane [data-due="1"]']),('n_rec',['[data-tab=review]','[data-v=money]','[data-a=recDo]']),
('o_timer',['[data-a=actForm]','#pane button.pri']),('p_import',['[data-a=settings]','#pane [data-a=importForm]'])]
bad=[]  # 押せなかった・エラーが出た画面。1つでもあれば失敗にする（以前は印字だけで合格になっていた）
with sync_playwright() as p:
    b=p.chromium.launch()
    for scheme in ['light','dark']:
        for name,clicks in flows:
            if scheme=='dark' and name not in ('a_today','c_week'):continue
            c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,color_scheme=scheme,timezone_id='Asia/Tokyo')
            pg=c.new_page();errs=[]
            pg.clock.install(time='2026-12-17T21:20:00+09:00')  # 時刻を固定。サンプルに2時間未満の空きがあり「記録しない」が出る時刻（時刻しだいで押せない日があった）
            pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'fonts.googleapis' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
            pg.goto(APP);pg.wait_for_timeout(800)
            for s in clicks:
                try:pg.click(s,timeout=3000);pg.wait_for_timeout(350)
                except Exception as e:errs.append('CLICK FAIL '+s)
            pg.add_style_tag(content='nav{position:static!important}#app{padding-bottom:16px!important}')
            pg.screenshot(path=out+name+('_dark' if scheme=='dark' else '')+'.png',full_page=not any('pane' in x or 'settings' in x or 'Form' in x for x in clicks))
            print(name,scheme,errs or 'ok');c.close()
            if errs:bad.append((name,scheme,errs))
    b.close()
if bad:
    print('Error: 押せなかった・エラーが出た画面',bad);raise SystemExit(1)
