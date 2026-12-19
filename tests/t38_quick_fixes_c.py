# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t38_quick_fixes_c.py）
# 今すぐの直し 作業C「見た目」（2026-12-19。docs/specs/今すぐの直し-2026-12-19.md 8章）
#  #12 からだの「体重を記録」を最初の画面で押せる位置に ／ #13 定期のお知らせを細い灰色の帯に ／ #14 地図の点を少し大きく
#  #15 月ごとの収支：変動費は今月だけピンク ／ #16 お金の「＋ 記録」を灰色に
import os,json,re,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
errs=[]
NOW='2026-12-19T12:00:00+09:00'
def ctx(b,w=390,h=844,th='light'):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo',color_scheme=th);pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP)
    if arr is not None:pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload()
    pg.wait_for_timeout(600)
def rgb(s):return [float(x) for x in re.findall(r'[\d.]+',s)[:3]]
def lum(c):
    f=lambda v:(v/255)/12.92 if v/255<=.03928 else(((v/255)+.055)/1.055)**2.4
    r,g,b_=map(f,c);return .2126*r+.7152*g+.0722*b_
def ratio(a,b_):la,lb=sorted([lum(a),lum(b_)],reverse=True);return (la+.05)/(lb+.05)
def css(pg,sel,prop):return pg.evaluate("([s,p])=>getComputedStyle(document.querySelector(s))[p]",[sel,prop])
def p2(pg):  # --p2 の色を実際の色で
    return pg.evaluate("()=>{const d=document.createElement('div');d.style.background='var(--p2)';document.body.append(d);const c=getComputedStyle(d).backgroundColor;d.remove();return c}")
ST={'id':'settings','kind':'settings','budget':0,'startAt':DN('2026-12-01')*1440}
REC={'id':'rc1','kind':'rec','title':'動画サブスク','type':'out','amt':1000,'day':5,'mc':'sub','fixed':True,'from':'2026-11'}
with sync_playwright() as p:
    b=p.chromium.launch()
    # ================= #12 体重を記録 =================
    for w,h in [(390,844),(375,667)]:
        for th in ['light','dark']:
            c,pg=ctx(b,w,h,th);load(pg,None);pg.click('nav [data-tab=body]');pg.wait_for_timeout(400)
            btn=pg.locator('#view [data-a=weightForm]:not([data-id])');assert btn.count()==1,btn.count()
            bb=btn.bounding_box();nav=pg.locator('nav').bounding_box();rec=pg.locator('[data-a=recMenu]').bounding_box()
            assert bb['y']>=0 and bb['y']+bb['height']<=nav['y'],(w,h,bb,nav)
            assert bb['y']+bb['height']<=rec['y'] or bb['y']>=rec['y']+rec['height'],('＋と重なる',bb,rec)
            # 期間の切りかえより上
            assert bb['y']<pg.locator('#view .seg2').first.bounding_box()['y']
            if (w,th)==(390,'light'):pg.screenshot(path='tests/out/t38_body.png')
            c.close()
    c,pg=ctx(b);load(pg,None);pg.click('nav [data-tab=body]');pg.wait_for_timeout(300)
    pg.click('#view [data-a=weightForm]:not([data-id])');pg.wait_for_timeout(200);assert pg.locator('#pane form [name=kg]').count()==1;c.close()
    # 記録0件：一文の下に1つだけ（今まで通り）
    c,pg=ctx(b);load(pg,[ST]);pg.click('nav [data-tab=body]');pg.wait_for_timeout(300)
    assert pg.locator('#view [data-a=weightForm]').count()==1 and pg.locator('#view .seg2').count()==0;c.close()

    # ================= #13 定期のお知らせ =================
    for w in [390,375]:
        for th in ['light','dark']:
            c,pg=ctx(b,w,844,th);load(pg,[ST,REC])
            bar=pg.locator('#view .sbar[data-a=goMoney]');assert bar.count()==1 and pg.locator('#view .banner[data-a=goMoney]').count()==0
            t=bar.inner_text();assert '定期の「動画サブスク」がまだ記録されていません' in t and '。' not in t and '確認する ›' in t,t
            bb=bar.bounding_box();assert bb['height']<=48 and bb['width']>=w-40,(w,bb)
            assert css(pg,'#view .sbar[data-a=goMoney]','backgroundColor')==p2(pg)
            lk=pg.locator('#view .sbar[data-a=goMoney] .link').bounding_box();assert lk['height']<24,('確認する が折り返した',lk)
            fg=rgb(css(pg,'#view .sbar[data-a=goMoney]','color'));bg=rgb(p2(pg));assert ratio(fg,bg)>=4.5,(th,fg,bg)
            if (w,th)==(390,'light'):bar.screenshot(path='tests/out/t38_rec_bar.png')
            c.close()
    c,pg=ctx(b);load(pg,[ST,REC,{**REC,'id':'rc2','title':'電話'}])
    assert '定期の項目 2件がまだ記録されていません' in pg.locator('#view .sbar[data-a=goMoney]').inner_text()
    pg.click('#view .sbar[data-a=goMoney]');pg.wait_for_timeout(300)
    assert pg.locator('.seg [data-v=money].on').count()==1 and pg.locator('#mchart').count()==1
    c.close()
    # 未確認の帯は水色のまま
    c,pg=ctx(b);load(pg,[ST,{'id':'y1','kind':'plan','title':'会議','cat':'other','date':'2026-12-18','s':600,'e':660}])
    assert pg.locator('#view .banner[data-a=goDay]').count()==1;c.close()

    # ================= #14 地図の点 =================
    days=[{'id':'day:2026-12-1%d'%i,'kind':'day','date':'2026-12-1%d'%i,'sc':60,'x':0.2*(i-5),'y':0.1*(i-5)} for i in (4,5,6,7)]
    c,pg=ctx(b);load(pg,[ST]+days,'2026-12-18T21:00:00+09:00');pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(300)
    rs=pg.locator('#evmap circle[data-a=evSel]').evaluate_all("a=>a.map(c=>[c.getAttribute('r'),c.getAttribute('fill')])")
    assert rs and all(r in('4.5','5.6') for r,_ in rs) and sum(r=='5.6' for r,_ in rs)<=1,rs
    assert all(f in('var(--sub)','#2f7fd6') for _,f in rs),rs
    pg.locator('#evmap circle[data-d="2026-12-14"]').click();pg.wait_for_timeout(200)
    o=pg.locator('#evmap circle[data-d="2026-12-14"]');assert o.get_attribute('r')=='5.6' and o.get_attribute('fill')=='#2f7fd6'
    c.close()

    # ================= #15・#16 お金のふりかえり =================
    def money(pg):pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=money]');pg.wait_for_timeout(400)
    ACC="#mchart rect[fill='var(--acc)']"
    for th in ['light','dark']:
        c,pg=ctx(b,th=th);load(pg,None);money(pg)
        assert pg.locator(ACC).count()==1,pg.locator(ACC).count()
        r=pg.locator(ACC).bounding_box();lab=pg.locator('#mchart text:text-is("12月")').bounding_box();assert abs((r['x']+r['width']/2)-(lab['x']+lab['width']/2))<3,'ピンクは今月の棒'
        lg=pg.locator('#view span.row:has-text("変動費") i').first;assert 'var(--sub)' in lg.get_attribute('style')
        pg.locator('#mchart').screenshot(path=f'tests/out/t38_mon_{th}.png')
        # 過去の月を選ぶ → 棒はピンクにならず、月の名前が太字
        pg.locator('#mchart rect[data-m="2026-10"]').click();pg.wait_for_timeout(400)
        assert pg.locator(ACC).count()==1 and pg.locator('#mchart text:text-is("10月")').get_attribute('font-weight')=='800'
        # 「＋ 記録」は灰色
        bt=pg.locator('.card:has(h2:text-is("記録")) [data-a=txForm]').first
        assert 'pri' not in bt.get_attribute('class') and bt.evaluate("e=>getComputedStyle(e).backgroundColor")==p2(pg)
        c.close()
    # 定期項目のない月は、お金のふりかえりにピンクのボタンが1つもない。押すと記録の画面
    tx=[{'id':'t%d'%i,'kind':'tx','type':'out','amt':500+i,'mc':'food','memo':'','date':'2026-12-1%d'%i} for i in range(5)]
    c,pg=ctx(b);load(pg,[ST]+tx);money(pg)
    vis=[x for x in pg.locator('#view .btn.pri').all() if x.is_visible()];assert not vis,[x.inner_text() for x in vis]
    pg.click('.card:has(h2:text-is("記録")) [data-a=txForm]');pg.wait_for_timeout(200);assert pg.locator('#pane h2').inner_text()=='お金を記録'
    c.close()
    b.close()
print(errs or 'no errors')
