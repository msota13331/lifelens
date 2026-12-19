from playwright.sync_api import sync_playwright
import json,sys
data=open('tests/perf/data.json').read()
# 1日の評価：3年分の day をその場で足す（data.json は変えない）
import datetime as _dt
_d=[];_t=_dt.date(2026,12,14)
for i in range(3*365):
    _x=_t-_dt.timedelta(i);o={'id':'day:'+_x.isoformat(),'kind':'day','date':_x.isoformat()}
    if i%7!=3:o['sc']=30+(i*37)%70//5*5
    if i%3:o['x']=1 if i%5 else -1
    if i%4:o['y']=1 if i%2 else -1
    _d.append(o)
data=json.dumps(json.loads(data)+_d)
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
        for name,sel in [('予定タブ','nav [data-tab=plan]'),('その日のページ','[data-a=pick][data-d="2026-12-09"]'),('日付を開く','[data-a=pick][data-d="2026-12-14"]'),('ふりかえり週','nav [data-tab=review]'),('月','[data-a=sub][data-v=month]'),('お金','[data-a=sub][data-v=money]'),('1日の評価週','.seg [data-v=eval]'),('1日の評価月','[data-a=evP][data-v=month]'),('からだ','nav [data-tab=body]'),('体重1年','[data-a=wr][data-v="365"]'),('体重全期間','[data-a=wr][data-v="0"]'),('種目の推移','[data-a=exView]'),('今日','nav [data-tab=today]')]:
            if name=='種目の推移':pg.click('nav [data-tab=body]') if False else None
            res[name]=pg.evaluate(T,sel)
            if name=='その日のページ':pg.click('#sh .bd',position={'x':10,'y':10});pg.wait_for_timeout(300)  # 測ったら閉じる
            if name=='日付を開く' and res[name]==-1:pass
        # save timing: add tx via function
        pg.evaluate("document.querySelector('#sh').classList.remove('open')")
        pg.click('[data-a=recMenu]');pg.wait_for_timeout(200);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200);pg.fill('#pane [name=amt]','500')
        res['お金を保存']=pg.evaluate(T,'#pane form button.pri')
        res['保存サイズMB']=round(pg.evaluate("localStorage.getItem('lifelens-v1').length")*2/1e6,2)
        print('CPU x%d'%rate,json.dumps(res,ensure_ascii=False),errs[:3] or 'no errors')
        assert not errs and min(res['1日の評価週'],res['1日の評価月'])>0,res
        assert res['その日のページ']>0,'その日のページが開かない'
        if rate==4:assert max(res['1日の評価週'],res['1日の評価月'])<=250,'1日の評価の表示が0.25秒を超えた'
        if rate==4:assert res['その日のページ']<=250,'その日のページの表示が0.25秒を超えた'
        c.close()
    b.close()
