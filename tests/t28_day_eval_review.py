# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t28_day_eval_review.py）
# 1日の評価 作業2（2026-12-18）：ふりかえり「1日の評価」
#  一文（点数だけ）・地図（言葉のある日だけ・重ならない・毎回同じ）・◎と○・点数の推移（点のない日で線が切れる）
#  選んだ日・直す（過去は付けられる／未来は不可）・‹ › とスワイプ・設定「言葉でのまとめ」オフ・古いデータ
import os,json,re,math
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
NOW='2026-12-18T21:30:00+09:00'  # 金曜。今週は 12/14〜12/20
def dy(d,sc=None,x=None,y=None):
    o={'id':'day:'+d,'kind':'day','date':d}
    if sc is not None:o['sc']=sc
    if x:o['x']=x
    if y:o['y']=y
    return o
DAYS=[dy('2026-11-17',60),dy('2026-11-19',70),                                   # 11/16週：点2日
      dy('2026-11-23',62),dy('2026-11-24',58),dy('2026-11-25',61),               # 11/23週：平均60（言葉なし）
      dy('2026-11-30',60,1),dy('2026-12-01',60,None,1),dy('2026-12-02',60),      # 11/30週：平均60・言葉2日
      dy('2026-12-07',50,-1),dy('2026-12-08',50,-1),dy('2026-12-09',None,-1),dy('2026-12-10',50),dy('2026-12-11',50),  # 12/7週：平均50・線が2本
      dy('2026-12-14',70,1,1),dy('2026-12-15',70,1),dy('2026-12-16',75),dy('2026-12-17',None,None,-1)]  # 今週
errs=[]
def ctx(b,w=390,h=844,th='light'):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(600)
def go(pg):pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(200)
def head(pg):return pg.locator('.evhead').inner_text() if pg.locator('.evhead').count() else ''
def prev(pg):pg.click('.datenav .ib >> nth=0');pg.wait_for_timeout(150)
def nxt(pg):pg.click('.datenav .ib >> nth=1');pg.wait_for_timeout(150)
def label(pg):return pg.locator('.datenav b').inner_text()
DOTS="[...document.querySelectorAll('#evmap circle[data-d]')].map(c=>({d:c.dataset.d,x:(c.getAttribute('cx')-150)/110,y:-(c.getAttribute('cy')-150)/110,r:+c.getAttribute('r'),f:c.getAttribute('fill')}))"
NOCOUNT=re.compile(r'(楽しい|しんどい|のんびり|いそがしい)[^\n]{0,4}\d+\s*日')
with sync_playwright() as p:
    b=p.chromium.launch()
    for th in ['light','dark']:
        c,pg=ctx(b,th=th);load(pg,base+DAYS);go(pg)
        segs=pg.locator('.seg button').all_inner_texts();assert segs==['時間','お金','1日の評価'],segs
        assert pg.locator('[data-a=evP]').all_inner_texts()==['週ごと','月ごと']
        # ---- 今週 ----
        assert label(pg)=='12月14日 〜 12月20日' and head(pg)=='平均72点。先週より少し高め。',head(pg)
        d=pg.evaluate(DOTS);assert sorted(x['d'] for x in d)==['2026-12-14','2026-12-15','2026-12-17'],d  # 言葉のない日（12/16）は出ない
        by={x['d']:x for x in d}
        assert by['2026-12-14']['x']>.3 and by['2026-12-14']['y']>.3               # 2つ：象限の中
        assert by['2026-12-15']['x']>.3 and abs(by['2026-12-15']['y'])<.26          # 1つ：軸の上
        assert by['2026-12-17']['y']<-.3 and abs(by['2026-12-17']['x'])<.26
        assert pg.locator('#evmap .evavg').count()==1 and pg.locator('#evmap .evprev').count()==1  # 先週も言葉3日
        assert pg.locator('#evmap .evavg circle').first.get_attribute('stroke')=='var(--acc)' and pg.locator('#evmap .evprev').get_attribute('fill')=='none'
        lg=pg.locator('#evmap + p').inner_text();assert '今週' in lg and '先週' in lg
        # 推移：最新（点のある最後の日＝12/16）が選ばれて青。ほかは色なし
        assert pg.locator('#evchart .evpt').count()==3 and pg.locator('#evchart polyline').count()==1
        assert pg.locator('#evchart .evpt[data-d="2026-12-16"]').get_attribute('fill')=='#2f7fd6'
        assert pg.locator('#evchart .evpt[data-d="2026-12-14"]').get_attribute('fill')=='var(--pn)'
        assert pg.locator('#evchart rect[data-d="2026-12-19"]').count()==0  # 未来の日は押せない
        t=pg.locator('#view').inner_text();assert not NOCOUNT.search(t),t
        assert pg.locator('#view [style*="--warn"], #view [style*="--ok"]').count()==0
        pg.screenshot(path=f'tests/out/t28_week_{th}.png',full_page=True)
        # 地図の点を押す → 選んだ日が変わる（青）。最新はアクセントのまま
        pg.locator('#evmap circle[data-d="2026-12-15"]').dispatch_event('click');pg.wait_for_timeout(150)
        assert pg.locator('#evmap circle[data-d="2026-12-15"]').get_attribute('fill')=='#2f7fd6'
        assert pg.locator('#evchart .evpt[data-d="2026-12-15"]').get_attribute('fill')=='#2f7fd6' and pg.locator('#evchart .evpt[data-d="2026-12-16"]').get_attribute('fill')=='var(--acc)'
        assert '12月15日（火）' in pg.locator('.exd').inner_text() and '70点 · 楽しい' in pg.locator('.exd').inner_text()
        # 推移の昨日（点なし・言葉だけ）を押す → 直す → 点をつける
        pg.locator('#evchart rect[data-d="2026-12-17"]').dispatch_event('click');pg.wait_for_timeout(150)
        ex=pg.locator('.exd').inner_text();assert '12月17日（木）' in ex and ex.split('\n')[1]=='のんびり寄り',ex
        pg.click('.exd [data-a=evEdit]');pg.wait_for_timeout(200)
        assert pg.locator('#pane h2').inner_text()=='12月17日（木）' and pg.locator('#pane .evv').inner_text()=='—点'
        assert pg.locator('#pane .sca[data-k=y]').get_attribute('aria-valuetext')=='のんびり寄り 100%' and 'no' in pg.locator('#pane .sca[data-k=x]').get_attribute('class')
        bb=pg.locator('#pane .scl').bounding_box();pg.mouse.click(bb['x']+14+(bb['width']-28)*.8,bb['y']+22);pg.wait_for_timeout(200)
        pg.click('#pane [data-a=close]');pg.wait_for_timeout(200)
        o=[x for x in pg.evaluate(LS) if x['id']=='day:2026-12-17'][0];assert o=={'id':'day:2026-12-17','kind':'day','date':'2026-12-17','sc':80,'y':-1},o
        assert head(pg)=='平均74点。先週より少し高め。',head(pg)
        assert pg.locator('#evchart .evpt').count()==4 and pg.locator('#evchart .evpt[data-d="2026-12-17"]').get_attribute('fill')=='#2f7fd6'
        # 未来の日は直せない
        pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='evEdit';b.dataset.d='2026-12-19';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(150)
        assert pg.locator('#sh.open').count()==0
        # ---- 先週：低め・線が切れる ----
        prev(pg);assert label(pg)=='12月7日 〜 12月13日' and head(pg)=='平均50点。先週より少し低め。',head(pg)
        assert pg.locator('#evchart polyline').count()==2 and pg.locator('#evchart .evpt').count()==4
        assert pg.locator('#evmap circle[data-d]').count()==3
        prev(pg);assert head(pg)=='平均60点。先週とほぼ同じ。',head(pg)
        assert pg.locator('#evmap circle[data-d]').count()==2 and pg.locator('#evmap .evavg').count()==0 and pg.locator('#evmap .evprev').count()==0  # 言葉2日：◎なし
        assert '今週' not in pg.locator('#evmap').locator('xpath=..').inner_text()
        prev(pg);assert head(pg)=='平均60点。' and pg.locator('#evmap').count()==0,head(pg)  # 前の週が3日未満・言葉なし：地図なし
        prev(pg);assert head(pg)=='点をつけた日 2日',head(pg)
        prev(pg);assert 'この週はまだ評価がありません。' in pg.locator('#view').inner_text() and pg.locator('#view [data-a=dcOpen]').count()==0
        assert pg.locator('#evchart').count()==1  # 空の週でも推移と選んだ日は出す（あとから付けられる）
        # スワイプ（左へ＝次の週）
        for _ in range(2):nxt(pg)
        assert label(pg)=='11月23日 〜 11月29日'
        bb=pg.locator('#evchart').bounding_box();y=bb['y']+40
        pg.mouse.move(bb['x']+250,y);pg.mouse.down();pg.mouse.move(bb['x']+150,y,steps=6);pg.mouse.move(bb['x']+100,y,steps=4);pg.mouse.up();pg.wait_for_timeout(200)
        assert label(pg)=='11月30日 〜 12月6日',label(pg)
        bb=pg.locator('#evmap').bounding_box();y=bb['y']+bb['height']*.8
        pg.mouse.move(bb['x']+60,y);pg.mouse.down();pg.mouse.move(bb['x']+160,y,steps=6);pg.mouse.move(bb['x']+220,y,steps=4);pg.mouse.up();pg.wait_for_timeout(200)
        assert label(pg)=='11月23日 〜 11月29日',label(pg)
        # ---- 月ごと ----
        pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(200)
        assert label(pg)=='2026年12月' and pg.locator('.datenav .ib >> nth=1').is_disabled()
        # 12月：10日分の点（50×4・60×2・70×2・75・80）の平均 61.5、言葉は7日
        assert head(pg).startswith('平均62点。'),head(pg)
        assert pg.locator('#evchart .evpt').count()==10 and pg.locator('#evmap circle[data-d]').count()==7
        pg.screenshot(path=f'tests/out/t28_month_{th}.png',full_page=True)
        prev(pg);assert label(pg)=='2026年11月' and head(pg)=='平均62点。',head(pg)
        nxt(pg);assert label(pg)=='2026年12月' and head(pg)=='平均62点。先月とほぼ同じ。',head(pg)
        # 時間・お金に行き来しても同じ週・月
        pg.click('.seg button >> nth=0');pg.wait_for_timeout(150);assert pg.locator('[data-a=sub][data-v=month]').count()==1
        pg.click('.seg [data-v=eval]');pg.wait_for_timeout(150);assert label(pg)=='2026年12月'
        c.close()
    # ---- 設定「言葉でのまとめ」オフ：一文が消え、地図がいちばん上 ----
    st=[dict(x) for x in base];[x.update(sumOff=True) for x in st if x['kind']=='settings']
    c,pg=ctx(b);load(pg,st+DAYS);go(pg)
    assert pg.locator('.evhead').count()==0
    assert pg.evaluate("document.querySelector('#view .datenav').nextElementSibling.querySelector('#evmap')!==null")
    c.close()
    # ---- 31日すべてまったく同じ位置でも重ならない（少しずつずらす）・描き直しても同じ位置 ----
    allfun=[dy('2026-10-%02d'%i,50+i,1,1) for i in range(1,32)]
    c,pg=ctx(b);load(pg,base+allfun);go(pg);pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150)
    for _ in range(2):prev(pg)
    assert label(pg)=='2026年10月'
    d=pg.evaluate(DOTS);assert len(d)==31
    for i in range(31):
        for j in range(i+1,31):
            dd=math.hypot(d[i]['x']-d[j]['x'],d[i]['y']-d[j]['y'])*110;assert dd>=d[i]['r']+d[j]['r'],(d[i],d[j],dd)
    assert all(abs(x['x']-.85)<.35 and abs(x['y']-.85)<.35 for x in d)  # ずらしても元の位置（1,1 → 0.85）の近く
    nxt(pg);prev(pg);assert pg.evaluate(DOTS)==d,'描き直したら位置が変わった'
    assert pg.locator('#evmap .evavg').count()==1
    c.close()
    # ---- 古いデータ（day なし）：落ちない・書かない・今日を閉じるボタン ----
    c,pg=ctx(b);load(pg,data,'2026-12-14T21:30:00+09:00');go(pg)
    if label(pg)!='12月14日 〜 12月20日':nxt(pg)  # 時間の週ごとが先週に寄せていたら今週へ
    t=pg.locator('#view').inner_text();assert 'この週はまだ評価がありません。' in t and pg.locator('#view [data-a=dcOpen]').count()==1,t
    pg.click('[data-a=evP][data-v=month]');pg.wait_for_timeout(150);assert 'この月はまだ評価がありません。' in pg.locator('#view').inner_text()
    assert len(pg.evaluate(LS))==len(data)
    c.close()
    # ---- iPhone SE で横にはみ出さない ----
    for th in ['light','dark']:
        c,pg=ctx(b,375,667,th);load(pg,base+DAYS);go(pg)
        assert pg.evaluate("document.documentElement.scrollWidth")<=375
        bb=pg.locator('#evmap').bounding_box();assert abs(bb['width']-bb['height'])<2 and bb['width']>300,bb
        c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
