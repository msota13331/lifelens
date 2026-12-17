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
    # 定期のお金：収入の種類を選べる。副収入の定期を直しても給与に変わらない
    def btn(pg,a,**kw):pg.evaluate("([a,kw])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,kw);document.body.append(b);b.click();b.remove()}",[a,kw]);pg.wait_for_timeout(250)
    btn(pg,'recForm');f='#pane form[data-f=rec]'
    pg.fill(f+' [name=title]','副業');pg.select_option(f+' [name=type]','in');pg.fill(f+' [name=day]','10')
    assert [o.inner_text() for o in pg.locator(f+' [name=mci] option').all()]==['給与','副収入','賞与','その他']
    pg.select_option(f+' [name=mci]','side')
    pg.fill(f+' [name=amt]','2000000000');pg.click(f+' button.pri');pg.wait_for_timeout(200)
    assert pg.locator('#pane .err').first.inner_text()=='金額を確認してください'  # 上限（10億円）
    pg.fill(f+' [name=amt]','30000');pg.click(f+' button.pri');pg.wait_for_timeout(300)
    r=[o for o in pg.evaluate(LS) if o['kind']=='rec'][0];assert r['mc']=='side' and r['type']=='in',r
    assert '収入：副収入' in pg.locator('#pane').inner_text()
    btn(pg,'recEdit',id=r['id']);assert pg.locator(f+' [name=mci]').input_value()=='side'
    pg.click(f+' button.pri');pg.wait_for_timeout(300)
    assert [o for o in pg.evaluate(LS) if o['kind']=='rec'][0]['mc']=='side'
    # 残高も上限をそろえる
    btn(pg,'balForm');pg.fill('#pane [name=amt]','2000000000');pg.click('#pane form button.pri');pg.wait_for_timeout(200)
    assert pg.locator('#pane .err').first.inner_text()=='金額を確認してください' and not [o for o in pg.evaluate(LS) if o['kind']=='bal']
    pg.click('#pane [data-a=close]') if pg.locator('#pane [data-a=close]').count() else None;pg.wait_for_timeout(200)
    # 設定：自分で足した種類だけ「収入の種類」に出る。名前を直す → 一覧も変わる
    btn(pg,'settings');v=pg.locator('#pane').inner_text()
    assert '収入の種類' in v and pg.locator('#pane [data-a=incEdit]').count()==1
    pg.click('#pane [data-a=incEdit]');pg.wait_for_timeout(200)
    pg.fill('#pane [name=n]','給与');pg.click('#pane form button.pri');pg.wait_for_timeout(200)
    assert pg.locator('#pane .err').first.inner_text()=='同じ名前があります'
    pg.fill('#pane [name=n]','ボーナス');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert st['incs']==[{'k':k,'n':'ボーナス'}],st['incs']
    pg.click('#pane [data-a=close]') if pg.locator('#pane [data-a=close]').count() else None
    pg.reload();pg.wait_for_timeout(500);v=money_list(pg);assert v.count('収入：ボーナス')==2,v
    # 消す：記録は消えず「その他」と出る。元に戻すで戻る
    n0=len(txs(pg));btn(pg,'settings');pg.click('#pane [data-a=incEdit]');pg.wait_for_timeout(200)
    assert '2件は「その他」' in pg.locator('#pane').inner_text()
    pg.click('#pane [data-a=incDel]');pg.wait_for_timeout(300)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert st['incs']==[] and len(txs(pg))==n0
    assert pg.locator('#pane [data-a=incEdit]').count()==0
    pg.click('#toast button');pg.wait_for_timeout(300)
    st=[o for o in pg.evaluate(LS) if o['id']=='settings'][0];assert st['incs']==[{'k':k,'n':'ボーナス'}]
    btn(pg,'incDel',k=k);pg.wait_for_timeout(200)
    pg.reload();pg.wait_for_timeout(500);v=money_list(pg);assert v.count('収入：その他')==2,v
    assert all(x['mc']==k for x in txs(pg) if x['type']=='in')  # 記録の中身は書きかえない
    # 種類の設定がない記録（バックアップの読み込みなどで incs が消えた）は「その他」と出る
    pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));delete a.find(o=>o.id==='settings').incs;localStorage.setItem('lifelens-v1',JSON.stringify(a))}")
    pg.reload();pg.wait_for_timeout(600);v=money_list(pg);assert v.count('収入：その他')==2,v
    c.close()
    b.close()
print('no errors')
