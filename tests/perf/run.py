from playwright.sync_api import sync_playwright
import json,sys
data=open('tests/perf/data.json').read()
U='file://'+__import__('os').path.abspath('index.html')
T="""async(sel)=>{const el=document.querySelector(sel);if(!el)return -1;const t=performance.now();el.click();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return Math.round(performance.now()-t)}"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for rate in [1,4]:
        c=b.new_context(viewport={'width':390,'height':844},timezone_id='Asia/Tokyo');pg=c.new_page();pg.clock.install(time='2026-12-14T20:00:00+09:00')
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(U);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",data)
        cdp=c.new_cdp_session(pg);cdp.send('Emulation.setCPUThrottlingRate',{'rate':rate})
        pg.reload();pg.wait_for_timeout(200)
        lt=pg.evaluate("""async()=>{await new Promise(r=>{const ch=()=>document.querySelector('nav [data-tab=plan]')&&document.querySelector('#view .card')?r():setTimeout(ch,20);ch()});return Math.round(performance.now())}""")
        res={'load(ms since nav)':lt,'items':pg.evaluate("JSON.parse(localStorage.getItem('lifelens-v1')).length")}
        for name,sel in [('予定タブ','nav [data-tab=plan]'),('日付を開く','[data-a=pick][data-d="2026-12-09"]'),('ふりかえり週','nav [data-tab=review]'),('月','[data-a=sub][data-v=month]'),('お金','[data-a=sub][data-v=money]'),('からだ','nav [data-tab=body]'),('体重1年','[data-a=wr][data-v="365"]'),('体重全期間','[data-a=wr][data-v="0"]'),('種目の推移','[data-a=exView]'),('今日','nav [data-tab=today]')]:
            if name=='種目の推移':pg.click('nav [data-tab=body]') if False else None
            res[name]=pg.evaluate(T,sel)
            if name=='日付を開く' and res[name]==-1:pass
        # save timing: add tx via function
        pg.evaluate("document.querySelector('#sh').classList.remove('open')")
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(200);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200);pg.fill('#pane [name=amt]','500')
        res['お金を保存']=pg.evaluate(T,'#pane form button.pri')
        res['保存サイズMB']=round(pg.evaluate("localStorage.getItem('lifelens-v1').length")*2/1e6,2)
        print('CPU x%d'%rate,json.dumps(res,ensure_ascii=False),errs[:3] or 'no errors')
        c.close()
    b.close()
