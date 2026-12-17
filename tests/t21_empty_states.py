# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t21_empty_states.py）
# 第1段階 作業2：空の画面を「次の一歩」1つに・「記録をはじめて◯日」の数え方
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
data=json.load(open('tests/perf/data.json'))
PUSH="e=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));a.push(e);localStorage.setItem('lifelens-v1',JSON.stringify(a))}"
errs=[]
def ctx(b,th='light',w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def start_real(pg):
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
def money_card(pg):return pg.locator('#view .card:has(.grid3)').first.inner_text()
with sync_playwright() as p:
    b=p.chromium.launch()
    for th,w,h in [('light',390,844),('dark',320,568)]:
        c,pg=ctx(b,th,w,h);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(700);start_real(pg)
        pg.clock.fast_forward('08:30:00')
        # 今の週・記録0件：一文とボタンだけ
        pg.click('nav [data-tab=review]');pg.wait_for_timeout(300)
        v=pg.locator('#view').inner_text()
        assert 'この週はまだ記録がありません。' in v and pg.locator('[data-a=goFlow]').count()==1,v
        assert pg.locator('h2:text("何に使ったか")').count()==0 and pg.locator('h2:text("予定と実際")').count()==0
        pg.screenshot(path=f'tests/out/t21_week_{th}.png')
        # 過去の週：一文だけ
        pg.click('[data-a=day][data-n="-7"]');pg.wait_for_timeout(300)
        assert 'この週はまだ記録がありません。' in pg.locator('#view').inner_text() and pg.locator('[data-a=goFlow]').count()==0
        pg.click('[data-a=day][data-n="7"]');pg.wait_for_timeout(300)
        # 月ごと・0件
        pg.click('[data-a=sub][data-v=month]');pg.wait_for_timeout(300)
        assert 'この月はまだ記録がありません。' in pg.locator('#view').inner_text() and pg.locator('[data-a=goFlow]').count()==1
        # 押すと今日の流れへ
        pg.click('[data-a=goFlow]');pg.wait_for_timeout(300)
        assert pg.evaluate("location.hash")=='#today' and pg.locator('#flow').count()==1
        assert pg.evaluate("(()=>{const r=document.querySelector('#flow').getBoundingClientRect();return r.top<innerHeight&&r.bottom>0})()")
        # からだ・体重0件
        pg.click('nav [data-tab=body]');pg.wait_for_timeout(300)
        bt=pg.locator('#view').inner_text()
        assert pg.locator('#view [data-a=weightForm]').count()==1 and pg.locator('#wchart').count()==0
        assert '直近7日の記録の平均' not in bt and '目標体重を決めると' not in bt and '—' not in pg.locator('#view .card').first.inner_text()
        pg.screenshot(path=f'tests/out/t21_body_{th}.png')
        # お金・収入0：支出だけ
        pg.click('[data-a=recMenu]');pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200);pg.fill('#pane [name=amt]','680');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(500)
        mc=money_card(pg)
        assert '支出' in mc and '収支' not in mc and '−' not in mc,mc
        assert '+0' not in pg.locator('#mchart').text_content()
        assert '11月' not in pg.locator('#mchart').text_content()  # 使い始める前の月は描かない
        assert pg.locator('h2:has-text("記録をはじめて")').count()==0  # お金タブでは出さない
        pg.screenshot(path=f'tests/out/t21_money_{th}.png',full_page=True)
        # 収入を1件入れると「収支」に戻る
        pg.evaluate(PUSH,{'id':'inc1','kind':'tx','type':'in','amt':200000,'mc':'salary','fixed':False,'card':False,'memo':'','date':'2026-12-17','hobby':''})
        pg.reload();pg.wait_for_timeout(600);pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(400)
        assert '収支' in money_card(pg)
        # 記録を1件（活動）入れると、週のふりかえりが元の表示に戻る
        lo=DN('2026-12-17')*1440
        pg.evaluate(PUSH,{'id':'t21e','kind':'entry','a':lo+780,'b':lo+840,'cat':'study','title':'勉強'})
        pg.reload();pg.wait_for_timeout(600);pg.click('nav [data-tab=review]');pg.wait_for_timeout(300)
        assert pg.locator('h2:text("何に使ったか")').count()==1 and pg.locator('[data-a=goFlow]').count()==0
        # 体重を1件入れるとグラフが出る
        pg.click('nav [data-tab=body]');pg.click('#view [data-a=weightForm]');pg.wait_for_timeout(200);pg.fill('#pane [name=kg]','62.4');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
        assert pg.locator('#wchart').count()==1
        c.close()
    # 記録日数：体重2日＋お金1日（同じ日に2件）＝3日。定期のお金だけの日は数えない
    base=[x for x in data if x['kind'] in('settings','routine')]
    rec=[{'id':'w:2026-12-15','kind':'w','date':'2026-12-15','kg':70.1},{'id':'w:2026-12-16','kind':'w','date':'2026-12-16','kg':70.0},
         {'id':'x1','kind':'tx','type':'out','amt':500,'mc':'food','date':'2026-12-17'},{'id':'x2','kind':'tx','type':'out','amt':300,'mc':'daily','date':'2026-12-17'},
         {'id':'r1','kind':'rec','title':'家賃','type':'out','amt':80000,'day':14,'mc':'home','fixed':True,'from':'2026-12'},
         {'id':'x3','kind':'tx','type':'out','amt':80000,'mc':'home','fixed':True,'date':'2026-12-14','recId':'r1','memo':'家賃'}]
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T21:00:00+09:00');pg.goto(APP)
    pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(base+rec));pg.reload();pg.wait_for_timeout(700)
    pg.click('nav [data-tab=review]');pg.wait_for_timeout(300)
    hd=pg.locator('h2:has-text("記録をはじめて")')
    assert hd.count()==1 and hd.inner_text()=='記録をはじめて 3日',hd.all_inner_texts()
    pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(300)
    assert pg.locator('h2:has-text("記録をはじめて")').count()==0
    assert all('startAt' not in o for o in pg.evaluate("JSON.parse(localStorage.getItem('lifelens-v1'))"))
    c.close()
    print(errs or 'no errors')
    assert not errs
