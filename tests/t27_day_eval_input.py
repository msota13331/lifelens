# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t27_day_eval_input.py）
# 1日の評価 作業1（2026-12-18）：今日を閉じる⑤の点数の線と「どんな日？」の2本の線（2026-12-18 十字のボタンから線に変更）
#  1) 古いデータ（day なし）で最後まで進めて何も触らず閉じる → 保存データが1件も変わらない
#  2) 点数：押した位置の点（5点きざみ）、なぞる間は保存しない、端の0・100、取り消す
#  3) どんな日？：横と縦の線、押した位置の値（-1〜1）、真ん中は 0、取り消すで2本とも項目ごと消える
#  4) シートが閉じない（指で横になぞる）、キー操作と読み上げ、iPhone SE で「閉じる」が見える
#  5) バックアップの書き出し → 読み込み（day も戻る・おかしな day は落とす）
#  6) 改善案2（window.claude）のまね：書き込みの回数と中身、届き直してもシートが開いたまま
import os,json
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
D='2026-12-18';ID='day:'+D;NOW='2026-12-18T21:30:00+09:00'
errs=[]
MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]  # 改善案2のまね（t23 と同じもの）
def ctx(b,w=390,h=844,th='light',init=None,touch=False):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,color_scheme=th,timezone_id='Asia/Tokyo',has_touch=touch);pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    if init is not None:pg.add_init_script(f"({MOCK})({json.dumps(init)})")
    return c,pg
def load(pg,arr,t=NOW):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(600)
def to_step4(pg,nd=3):  # nd：手順の数（設定とくり返しだけなら①②⑤の3つ。2026-12-19 #6）
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for i in range(4):pg.locator('#pane [data-a=dcEnd]').count() or (pg.click('#pane [data-a=dcGo][data-n="1"], #pane form[data-f=dcw] button.pri'),pg.wait_for_timeout(150))  # 2026-12-19 #6：使っていない手順は出ないので、⑤に着いたら止める  # ③は今日の体重があると「次へ」が保存ボタン
    assert pg.locator('#pane [data-a=dcEnd]').count()==1 and pg.locator('#pane .dcdots i').count()==nd
def day(pg):
    return next((o for o in pg.evaluate(LS) if o['id']==ID),None)
def at(pg,f):  # 線の左端から f の位置（つまみの半径ぶんの余白を除いた割合）
    bb=pg.locator('#pane .scl').bounding_box();return bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2
def w(pg,ax,f):  # どんな日？の線（ax は x／y）の左端から f の位置を押す（f=0 → -1、0.5 → 0、1 → 1）
    bb=pg.locator(f'#pane .sca[data-k={ax}]').bounding_box();pg.mouse.click(bb['x']+14+(bb['width']-28)*f,bb['y']+bb['height']/2);pg.wait_for_timeout(120)
ON='#pane .sca:not(.no)'  # つまみが出ている（値が入っている）線
srt=lambda a:sorted(a,key=lambda o:o['id'])
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---- 1) 古いデータを壊さない ----
    c,pg=ctx(b);load(pg,data,'2026-12-14T21:30:00+09:00');to_step4(pg,4)  # 体重あり・未完了のToDoなし → ③まで
    assert pg.locator('#pane .evv').inner_text()=='—点' and 'no' in pg.locator('#pane .scl').get_attribute('class')
    assert pg.locator('#pane .scl').get_attribute('aria-valuetext')=='未入力' and pg.locator('#pane .evc').is_hidden()
    assert pg.locator(ON).count()==0 and pg.locator('#pane .evca').is_hidden()
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(300)
    now=pg.evaluate(LS);assert srt(now)==srt(data),'何も触らずに閉じたのに保存データが変わった'
    assert not any(o['kind']=='day' for o in now)
    for t in ['plan','review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(150)
    assert srt(pg.evaluate(LS))==srt(data)
    c.close()
    # ---- 2) 点数 ----
    for th in ['light','dark']:
        c,pg=ctx(b,th=th);load(pg,base);to_step4(pg)
        x,y=at(pg,.75);pg.mouse.click(x,y);pg.wait_for_timeout(200)
        o=day(pg);assert o=={'id':ID,'kind':'day','date':D,'sc':75},o
        assert pg.locator('#pane .evv').inner_text()=='75点' and pg.locator('#pane .evc').is_visible()
        pg.locator('#pane').screenshot(path=f'tests/out/t27_score_{th}.png')
        # なぞる：途中は保存しない、離した位置で保存
        x,y=at(pg,.2);pg.mouse.move(x,y);pg.mouse.down();pg.wait_for_timeout(50)
        x2,_=at(pg,.42);pg.mouse.move(x2,y,steps=5);pg.wait_for_timeout(100)
        assert pg.locator('#pane .evv').inner_text()=='40点' and day(pg)['sc']==75,'なぞっている途中で保存された'
        pg.mouse.up();pg.wait_for_timeout(200);assert day(pg)['sc']==40
        # 端（0・100）
        bb=pg.locator('#pane .scl').bounding_box()
        pg.mouse.click(bb['x']+3,bb['y']+22);pg.wait_for_timeout(150);assert day(pg)['sc']==0,day(pg)
        assert pg.locator('#pane .evv').inner_text()=='0点' and 'no' not in pg.locator('#pane .scl').get_attribute('class')
        pg.mouse.click(bb['x']+bb['width']-3,bb['y']+22);pg.wait_for_timeout(150);assert day(pg)['sc']==100
        # 取り消す：言葉がなければ記録ごと消える
        pg.click('#pane [data-a=evClr]');pg.wait_for_timeout(150)
        assert day(pg) is None and pg.locator('#pane .evv').inner_text()=='—点' and pg.locator('#pane .evc').is_hidden()
        # ---- 3) どんな日？ ----
        w(pg,'x',1);w(pg,'y',1);o=day(pg);assert (o.get('x'),o.get('y'),'sc' in o)==(1,1,False),o
        assert pg.locator(ON).count()==2 and pg.locator('#pane .evca').is_visible()
        assert pg.locator('#pane .sca[data-k=x]').get_attribute('aria-valuetext')=='楽しい寄り 100%'
        w(pg,'x',0);o=day(pg);assert o['x']==-1 and o['y']==1,o  # 反対の端
        assert pg.locator('#pane .sca[data-k=x]').get_attribute('aria-valuetext')=='しんどい寄り 100%'
        w(pg,'y',.5);o=day(pg);assert o['y']==0 and o['x']==-1,o  # 真ん中は 0 として残る
        assert pg.locator('#pane .sca[data-k=y]').get_attribute('aria-valuetext')=='真ん中' and pg.locator(ON).count()==2
        assert pg.locator('#pane .err').count()==0
        x,y=at(pg,.5);pg.mouse.click(x,y);pg.wait_for_timeout(150);pg.click('#pane [data-a=evClr]');pg.wait_for_timeout(150)
        o=day(pg);assert o=={'id':ID,'kind':'day','date':D,'x':-1,'y':0},o
        pg.click('#pane [data-a=evAxClr]');pg.wait_for_timeout(150);assert day(pg) is None,'全部外したのに記録が残った'
        assert pg.locator(ON).count()==0 and pg.locator('#pane .evca').is_hidden()
        # 点1回＋線2回でそろう
        x,y=at(pg,.6);pg.mouse.click(x,y);w(pg,'x',.8);w(pg,'y',.25);pg.wait_for_timeout(100)
        assert day(pg)=={'id':ID,'kind':'day','date':D,'sc':60,'x':.6,'y':-.5},day(pg)
        # キー操作と読み上げ
        pg.focus('#pane .scl');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(100);assert day(pg)['sc']==65
        pg.keyboard.press('ArrowLeft');pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(100);assert day(pg)['sc']==55
        assert pg.locator('#pane .scl').get_attribute('aria-valuetext')=='55点' and pg.locator('#pane .scl').get_attribute('aria-valuenow')=='55'
        pg.keyboard.press('End');pg.wait_for_timeout(100);assert day(pg)['sc']==100
        pg.keyboard.press('Home');pg.wait_for_timeout(100);assert day(pg)['sc']==0
        assert pg.evaluate("document.activeElement.classList.contains('scl')"),'キーで操作したらフォーカスが外れた'
        pg.locator('#pane').screenshot(path=f'tests/out/t27_full_{th}.png')
        # 閉じて開き直すと、入れた状態で出る
        pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(200);to_step4(pg)
        assert pg.locator('#pane .evv').inner_text()=='0点' and pg.locator(ON).count()==2
        c.close()
    # ---- 4) 指でなぞってもシートが閉じない・iPhone SE ----
    for th in ['light','dark']:
        c,pg=ctx(b,375,667,th,touch=True);load(pg,base);to_step4(pg)
        eb=pg.locator('#pane [data-a=dcEnd]').bounding_box();assert eb['y']+eb['height']<=667,('SEで閉じるが画面の外',eb)
        pg.screenshot(path=f'tests/out/t27_se_{th}.png')
        cdp=c.new_cdp_session(pg);x,y=at(pg,.3);x2,_=at(pg,.7)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
        for i in range(1,11):cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+(x2-x)*i/10,'y':y+i*3}]});pg.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});pg.wait_for_timeout(400)
        assert pg.locator('#sh.open').count()==1 and pg.evaluate("getComputedStyle(document.querySelector('#pane')).transform") in('none',''),'なぞったらシートが動いた'
        assert day(pg)['sc']==70,day(pg)
        c.close()
    # ---- 5) バックアップ ----
    c,pg=ctx(b);good=[{'id':ID,'kind':'day','date':D,'sc':75,'x':1,'y':1},{'id':'day:2026-12-17','kind':'day','date':'2026-12-17','x':-1}]
    load(pg,base+good)
    pg.evaluate("()=>{navigator.clipboard.writeText=()=>Promise.reject(new Error('no'))}")
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='exportData';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(300)
    txt=pg.locator('#pane textarea').input_value();ex=json.loads(txt)['items'];assert all(g in ex for g in good)
    c.close()
    bad=[{'id':'day:2026-12-01','kind':'day','date':'2026-12-01','sc':120},{'id':'day:2026-12-02','kind':'day','date':'2026-12-02','x':1.5},{'id':'day:2026-12-03','kind':'day','date':'2026-12-03','x':2},
         {'id':'day:2026-12-04','kind':'day','date':'2026-12-04','x':'1'},{'id':'day:2026-12-05','kind':'day','date':'2026-12-06','sc':50},{'id':'day:2026-12-07','kind':'day','date':'2026-12-07','y':-1,'sc':-5}]
    c,pg=ctx(b);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(600)  # 別の端末（サンプル表示）
    pg.click('.setbtn');pg.wait_for_timeout(300);pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='importForm';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(200)
    pg.fill('#pane [name=j]',json.dumps(ex+bad));pg.click('#pane form button.pri');pg.wait_for_timeout(400)
    t=pg.locator('#pane').inner_text();assert '1日の評価 2件' in t and '形式が正しくない 6件' in t,t
    pg.click('#pane [data-a=impYes]');pg.wait_for_timeout(800)
    now=pg.evaluate(LS);by={o['id']:o for o in now}
    if not any(o['id']=='settings' and o.get('lastBackup') for o in ex):assert by['settings'].pop('lastBackup',None)  # 控えに lastBackup がなければ読み込んだ時刻が入る（2026-12-19 の手直し）
    assert len(now)==len(ex) and all(by.get(o['id'])==o for o in ex)
    to_step4(pg);assert pg.locator('#pane .evv').inner_text()=='75点' and pg.locator(ON).count()==2
    c.close()
    # 古い版の形（day が全部ない記録・知らない項目つき）でも落ちない
    c,pg=ctx(b);load(pg,base+[{'id':ID,'kind':'day','date':D,'sc':'x','x':5,'memo':'将来の項目'}]);to_step4(pg)
    assert pg.locator('#pane .evv').inner_text()=='—点'
    w(pg,'x',1);o=day(pg);assert o['x']==1 and o['memo']=='将来の項目',o  # 知らない項目は消さない
    c.close()
    # ---- 6) 改善案2のまね ----
    c,pg=ctx(b,init=base);pg.clock.install(time=NOW);pg.goto(APP);pg.wait_for_timeout(800)
    to_step4(pg);assert pg.evaluate('window.__writes')==[]
    x,y=at(pg,.75);pg.mouse.click(x,y);pg.wait_for_timeout(300)
    assert pg.evaluate('window.__writes')==[ID],pg.evaluate('window.__writes')
    w(pg,'x',1);pg.wait_for_timeout(200);w(pg,'y',1);pg.wait_for_timeout(200)
    assert pg.locator('#sh.open').count()==1 and pg.locator(ON).count()==2,'届き直したらシートが閉じた'
    doc=pg.evaluate("window.__docs.get('%s')"%ID);assert doc=={'id':ID,'kind':'day','date':D,'sc':75,'x':1,'y':1},doc
    pg.click('#pane [data-a=evAxClr]');pg.wait_for_timeout(200);doc=pg.evaluate("window.__docs.get('%s')"%ID);assert doc=={'id':ID,'kind':'day','date':D,'sc':75},doc
    pg.click('#pane [data-a=evClr]');pg.wait_for_timeout(300)
    wr=pg.evaluate('window.__writes');assert wr[-1]=='-'+ID and wr.count('-'+ID)==1 and len(wr)==5,wr
    assert pg.evaluate("window.__docs.has('%s')"%ID) is False
    pg.click('#pane [data-a=dcEnd]');pg.wait_for_timeout(200);assert len(pg.evaluate('window.__writes'))==5
    c.close()
    b.close()
    print(errs or 'no errors')
    assert not errs
