# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t33_photo_try_view.py）
# 写真で1日を残す（試作・お試し版だけ）作業3：見る
#  1) 予定タブの月カレンダー：昨日までの写真のある日だけ写真のマス（読み上げに「写真あり」）。今日・未来・写真のない日は今のまま
#  2) 写真の日は予定の札を出さず、期間の予定の帯だけ残す
#  3) ‹ › で月を動かすと写真も切りかわる
#  4) 写真の日を押すと「その日のページ」：写真 → 一文 → 時間 → お金 → からだ。‹ › で前後の日、今日で止まる
#  5) 1日の評価の選んだ日に写真、「この日を見る ›」でその日のページ
#  6) サンプル表示：カレンダーとその日のページに単色の四角
#  7) 速さ：写真31枚の月カレンダーが0.25秒以内（CPU 4倍遅く）
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from photo_util import *
from playwright.sync_api import sync_playwright
errs=[]
NOW='2026-12-19T20:00:00+09:00'
trip={'id':'trip','kind':'plan','title':'旅行','cat':'other','date':'2026-12-13','end':'2026-12-15','s':0,'e':0,'allday':True,'cal':True}
film={'id':'film','kind':'plan','title':'映画','cat':'other','date':'2026-12-14','s':840,'e':900,'cal':True}
film2={'id':'film2','kind':'plan','title':'映画','cat':'other','date':'2026-12-12','s':840,'e':900,'cal':True}
day14={'id':'day:2026-12-14','kind':'day','date':'2026-12-14','sc':80,'x':1,'y':-1}
arr=data+[trip,film,film2,day14]
def cell(pg,d):return pg.locator(f'.calm [data-d="{d}"]')
def plan(pg):pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300)
with sync_playwright() as p:
    b=p.chromium.launch()
    J=make_jpeg(b,1200,900,False)
    for th in ['light','dark']:
        c,pg=ctx(b,errs,th=th);load(pg,TRY,arr,NOW)
        for d in ['2026-12-14','2026-12-18','2026-12-19','2026-11-20']:api_put(pg,d,J)
        pg.reload();pg.wait_for_timeout(800);plan(pg);pg.wait_for_timeout(300)
        # ---- 1) カレンダー ----
        for d in ['2026-12-14','2026-12-18']:
            x=cell(pg,d);assert x.get_attribute('data-a')=='phDay' and x.locator('img').count()==1,d
            assert x.get_attribute('aria-label').endswith('、写真あり')
        assert cell(pg,'2026-12-19').get_attribute('data-a')=='pick' and cell(pg,'2026-12-19').locator('img').count()==0  # 今日は翌日から
        assert cell(pg,'2026-12-20').get_attribute('data-a')=='pick'
        assert pg.locator('.calm [data-ph=cell]').count()==2
        # ---- 2) 写真の日は帯だけ ----
        x=cell(pg,'2026-12-14');assert x.locator('.ev.span').count()==1 and x.locator('.ev:not(.span)').count()==0 and '映画' in x.get_attribute('aria-label')
        assert cell(pg,'2026-12-13').locator('.ev.span').count()==1  # となりの日は今のまま帯がつながる
        shot(pg,f't33_cal_{th}')
        if th=='light':
            # 写真のない過去の日のマスは「写真を使う」オフのときと同じ
            h_on=cell(pg,'2026-12-12').evaluate('e=>e.outerHTML')
            pg.evaluate("localStorage.setItem('ll-try-photo-off','1')");pg.click('[data-a=calMove][data-n="1"]');pg.click('[data-a=calMove][data-n="-1"]');pg.wait_for_timeout(200)
            assert cell(pg,'2026-12-12').evaluate('e=>e.outerHTML')==h_on and pg.locator('.calm [data-ph]').count()==0
            assert cell(pg,'2026-12-14').get_attribute('data-a')=='pick'
            pg.evaluate("localStorage.removeItem('ll-try-photo-off')");pg.click('[data-a=calMove][data-n="1"]');pg.click('[data-a=calMove][data-n="-1"]');pg.wait_for_timeout(300)
            # ---- 3) 月を動かす ----
            pg.click('[data-a=calMove][data-n="-1"]');pg.wait_for_timeout(300)
            assert pg.locator('.calm [data-ph=cell]').count()==1 and cell(pg,'2026-11-20').locator('img').count()==1
            pg.click('[data-a=calMove][data-n="1"]');pg.wait_for_timeout(200)
            # 写真のない日を押すと今のまま予定の画面
            cell(pg,'2026-12-12').click();pg.wait_for_timeout(200);assert pg.locator('#pane [data-ph]').count()==0 and pg.locator('#wkstrip').count()==1
            pg.click('[data-a=calBack]');pg.wait_for_timeout(200)
        # ---- 4) その日のページ ----
        cell(pg,'2026-12-14').click();pg.wait_for_timeout(500)
        pgp=pg.locator('#pane [data-ph=page]');assert pgp.get_attribute('data-d')=='2026-12-14'
        order=pg.evaluate("[...document.querySelectorAll('#pane [data-ph=page] [data-ph]')].map(e=>e.dataset.ph)")
        assert order==['sw','cover','line','time','money','body'],order
        assert pg.locator('#pane [data-ph=cover] img').count()==1 and pg.locator('#pane [data-ph=cover] img').get_attribute('src').startswith('data:image/jpeg')
        ln=pg.locator('#pane [data-ph=line]').inner_text();assert ln.startswith('80点 · '),ln
        assert pg.locator('#pane .phtm li').count()<=3 and pg.locator('#pane .phtm svg').count()==1
        shot(pg,f't33_page_{th}')
        if th=='light':
            pg.click('#pane [data-ph=page] [aria-label="前の日"]');pg.wait_for_timeout(300)
            assert pg.locator('#pane [data-ph=page]').get_attribute('data-d')=='2026-12-13' 
            cv=pg.locator('#pane [data-ph=cover]');assert cv.is_visible() and cv.inner_text().replace('\n','')=='＋この日の1枚' and cv.locator('input[name=phfile]').count()==1  # 写真のない日は「＋」
            for _ in range(8):
                nx=pg.locator('#pane [data-ph=page] [aria-label="次の日"]')
                if nx.is_disabled():break
                nx.click();pg.wait_for_timeout(150)
            assert pg.locator('#pane [data-ph=page]').get_attribute('data-d')=='2026-12-19'  # 今日で止まる
            # スワイプで前の日
            bb=pg.locator('#pane [data-ph=page] .datenav b').bounding_box();y=bb['y']+bb['height']/2
            pg.mouse.move(bb['x']+5,y);pg.mouse.down();pg.mouse.move(bb['x']+90,y,steps=6);pg.mouse.up();pg.wait_for_timeout(300)
            assert pg.locator('#pane [data-ph=page]').get_attribute('data-d')=='2026-12-18'
            # 言葉でのまとめがオフなら数字だけ
            pg.evaluate("()=>{}")
            pg.click('#pane [aria-label="前の日"]');pg.wait_for_timeout(100)
            for _ in range(3):pg.click('#pane [aria-label="前の日"]');pg.wait_for_timeout(100)
            assert pg.locator('#pane [data-ph=page]').get_attribute('data-d')=='2026-12-14'
            pg.click('#pane [data-a=goDay]');pg.wait_for_timeout(300);assert pg.locator('#wkstrip').count()==1 and not pg.locator('#sh.open').count()
        else:pg.keyboard.press('Escape')
        # ---- 5) 1日の評価の選んだ日 ----
        pg.click('nav [data-tab=review]');pg.click('.seg [data-v=eval]');pg.wait_for_timeout(300)
        pg.wait_for_timeout(300)
        if pg.locator('#evchart [data-d="2026-12-14"]').count()==0:pg.click('[data-a=day][data-n="7"]');pg.wait_for_timeout(300)
        pg.locator('#evchart [data-a=evSel][data-d="2026-12-14"]').first.dispatch_event('click');pg.wait_for_timeout(300)
        assert pg.locator('#view [data-ph=small] img').count()==1,pg.locator('.exd').inner_text()
        pg.click('#view .exd [data-a=phDay]:not([data-ph])');pg.wait_for_timeout(300)
        assert pg.locator('#pane [data-ph=page]').get_attribute('data-d')=='2026-12-14'
        shot(pg,f't33_eval_{th}');pg.keyboard.press('Escape')
        c.close()
    # 言葉でのまとめがオフ
    st=[o for o in arr if o['id']=='settings'][0];arr2=[o for o in arr if o['id']!='settings']+[{**st,'sumOff':True}]
    c,pg=ctx(b,errs);load(pg,TRY,arr2,NOW);api_put(pg,'2026-12-14',J);pg.reload();pg.wait_for_timeout(800);plan(pg)
    cell(pg,'2026-12-14').click();pg.wait_for_timeout(300);assert pg.locator('#pane [data-ph=line]').inner_text()=='80点'
    c.close()
    # ---- 6) サンプル表示 ----
    for th in ['light','dark']:
        c,pg=ctx(b,errs,th=th);load(pg,TRY,None,NOW);plan(pg)
        n=pg.locator('.calm [data-ph=cell] .phsq').count();assert 3<=n<=18,n
        assert pg.locator('.calm [data-ph=cell] img').count()==0
        shot(pg,f't33_sample_{th}')
        pg.locator('.calm [data-ph=cell]').first.click();pg.wait_for_timeout(300);assert pg.locator('#pane [data-ph=cover] .phsq').count()==1
        assert count_db(pg)==0  # 見本は保存しない
        c.close()
    # ---- 7) 速さ：写真31枚・3年分の記録で月カレンダー ----
    c,pg=ctx(b,errs);load(pg,TRY,arr,'2027-01-01T20:00:00+09:00')
    for i in range(1,32):api_put(pg,'2026-12-%02d'%i,J)
    pg.reload();pg.wait_for_timeout(800);plan(pg);pg.click('[data-a=calMove][data-n="-1"]');pg.wait_for_timeout(800)
    assert pg.locator('.calm [data-ph=cell]').count()==31
    cdp=c.new_cdp_session(pg);cdp.send('Emulation.setCPUThrottlingRate',{'rate':4})
    T="""async(sel)=>{const el=document.querySelector(sel);const t=performance.now();el.click();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return Math.round(performance.now()-t)}"""
    ms=[]
    for k in range(3):
        ms.append(pg.evaluate(T,'[data-a=calMove][data-n="1"]'));ms.append(pg.evaluate(T,'[data-a=calMove][data-n="-1"]'))
    assert pg.locator('.calm [data-ph=cell]').count()==31
    print('月カレンダー（写真31枚・CPU 4倍遅く）ms',ms)
    assert max(ms)<=250,'月カレンダーの表示が0.25秒を超えた'
    c.close()
    b.close()
print(errs[:3] or 'no errors')
