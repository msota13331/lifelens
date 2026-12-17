# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t25_income_kinds.py）
# 収入の種類（2026-12-17 社長の決定）：給与・副収入・その他から選ぶ／「＋」で名前を書いて足す／一覧に種類が出る／古いデータはそのまま読める
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
def ctx(b,w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo');return c,c.new_page()
def open_in(pg):
    pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200);pg.click('#pane [data-type=in]')
def chips(pg):return [x.inner_text() for x in pg.locator('#pane [data-chip=mci]').all()]
def txs(pg):return [o for o in pg.evaluate(LS) if o['kind']=='tx']
def money_list(pg):
    pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(300)
    pg.click('details[data-fold=tx] summary');pg.wait_for_timeout(200)
    return pg.locator('details[data-fold=tx]').inner_text()
with sync_playwright() as p:
    b=p.chromium.launch()
    # 古いデータ（incs なし）：収入の記録は「給与」「副収入」で見える。開くだけでは何も書きかえない
    old=base+[{'id':'i1','kind':'tx','type':'in','amt':300000,'mc':'salary','date':'2026-12-10','memo':''},
              {'id':'i2','kind':'tx','type':'in','amt':20000,'mc':'side','date':'2026-12-11','memo':''},
              {'id':'i3','kind':'tx','type':'in','amt':5000,'date':'2026-12-12','memo':''}]  # mc なしのとても古い形
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T21:00:00+09:00');pg.goto(APP)
    pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(old));pg.reload();pg.wait_for_timeout(700)
    before=pg.evaluate(LS)
    v=money_list(pg)
    assert '収入：給与' in v and '収入：副収入' in v and v.count('収入：給与')==2,v
    assert pg.evaluate(LS)==before
    # 古い記録（mc なし）を直しても、触らなければ給与として保存される（今までどおり）
    pg.click('[data-a=txForm][data-id=i3]');pg.wait_for_timeout(200)
    assert pg.locator('#pane [data-chip=mci].on').inner_text()=='給与'
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    assert [x for x in txs(pg) if x['id']=='i3'][0]['mc']=='salary'
    c.close()
    # 新しく始めた人：給与・副収入・その他＋「＋」。名前を書いて足す
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(600)
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300);pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    open_in(pg)
    assert chips(pg)==['給与','副収入','その他'] and pg.locator('#pane [data-a=incAdd]').is_visible()
    assert not pg.locator('#pane [name=incNew]').is_visible()
    pg.click('#pane [data-a=incAdd]');pg.wait_for_timeout(100)
    assert pg.evaluate('document.activeElement.name')=='incNew' and pg.locator('#pane [data-chip=mci].on').count()==0
    pg.fill('#pane [name=amt]','50000');pg.click('#pane form button.pri');pg.wait_for_timeout(200)
    assert pg.locator('#pane .err').first.inner_text()=='名前を入れてください' and txs(pg)==[]
    pg.screenshot(path='tests/out/t25_add.png')
    # 種類を選び直すと名前の欄は閉じる
    pg.click('#pane [data-chip=mci][data-v=side]');assert not pg.locator('#pane [name=incNew]').is_visible()
    pg.click('#pane [data-a=incAdd]');pg.fill('#pane [name=incNew]',' 賞与 ');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0]
    assert len(st['incs'])==1 and st['incs'][0]['n']=='賞与' and st['incs'][0]['k'].startswith('inc_'),st.get('incs')
    assert isinstance(st.get('startAt'),int) and st['budget']==0  # ほかの設定は消えない
    k=st['incs'][0]['k'];t=txs(pg)[0];assert t['mc']==k and t['amt']==50000 and t['type']=='in',t
    # 次からは「その他」の前に並ぶ。同じ名前を書いても増えない
    open_in(pg);assert chips(pg)==['給与','副収入','賞与','その他'],chips(pg)
    pg.click('#pane [data-a=incAdd]');pg.fill('#pane [name=incNew]','賞与');pg.fill('#pane [name=amt]','1000');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert len(st['incs'])==1
    assert all(x['mc']==k for x in txs(pg))
    # 一覧に「収入：賞与」。直すと賞与が選ばれている
    v=money_list(pg);assert v.count('収入：賞与')==2,v
    pg.locator('details[data-fold=tx] [data-a=txForm]').first.click();pg.wait_for_timeout(200)
    assert pg.locator('#pane [data-chip=mci].on').inner_text()=='賞与'
    pg.click('#pane form button.pri');pg.wait_for_timeout(300);assert all(x['mc']==k for x in txs(pg))
    # 支出のときは名前の欄を見ない（書いてあっても種類は増えない）
    pg.click('[data-a=recMenu]');pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200)
    pg.click('#pane [data-type=in]');pg.click('#pane [data-a=incAdd]');pg.fill('#pane [name=incNew]','謎');pg.click('#pane [data-type=out]')
    pg.fill('#pane [name=amt]','680');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert len(st['incs'])==1
    assert [x for x in txs(pg) if x['amt']==680][0]['mc']=='food'
    # 種類の設定がない記録（バックアップの読み込みなどで incs が消えた）は「その他」と出る
    pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));delete a.find(o=>o.id==='settings').incs;localStorage.setItem('lifelens-v1',JSON.stringify(a))}")
    pg.reload();pg.wait_for_timeout(600);v=money_list(pg);assert v.count('収入：その他')==2,v
    c.close()
    b.close()
print('no errors')
