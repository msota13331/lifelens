# QA（2026-12-18 1日の評価）で見つけたバグの再現テスト。
# run_all.py には入らない名前にしてある（t で始まらない）。直したら「合格」になるはず。全部合格したら t31 に移す。
# 実行：リポジトリの一番上で  python3 tests/qa_known_bugs_day_eval.py
# くわしくは docs/qa/2026-12-18-1日の評価.md
import os,json
APP='file://'+os.path.abspath('index.html')
from playwright.sync_api import sync_playwright
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
res=[]
def chk(name,ok,detail=''):res.append(ok);print(('合格  ' if ok else '不合格 ')+name+('' if ok else '  → '+str(detail)[:200]))
def dy(d,sc=None,x=None,y=None):
    o={'id':'day:'+d,'kind':'day','date':d}
    if sc is not None:o['sc']=sc
    if x:o['x']=x
    if y:o['y']=y
    return o
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(600)
def go(pg):pg.click('nav [data-tab=review]');pg.wait_for_timeout(150);pg.click('.seg [data-v=eval]');pg.wait_for_timeout(200)
with sync_playwright() as p:
    b=p.chromium.launch()
    def page():
        c=b.new_context(viewport={'width':390,'height':844},timezone_id='Asia/Tokyo');return c,c.new_page()
    # 小1：今日より先の日付の day（時計のずれ・時差のある所へ移動・読み込み）が今週の平均と地図に入る
    c,pg=page();load(pg,base+[dy('2026-12-14',50,1),dy('2026-12-15',50,1),dy('2026-12-16',50,1),dy('2026-12-19',100,-1,-1),dy('2026-12-20',100,-1,-1)],'2026-12-18T21:30:00+09:00');go(pg)
    h=pg.locator('.evhead').inner_text();n=pg.locator('#evmap circle[data-d]').count()
    chk('今日より先の day を平均・地図に入れない',h=='平均50点。' and n==3,(h,n))
    c.close()
    # 小2：点も言葉もない day が残る（読み込みで通る／sc:null を持つ記録で言葉を外しても消えない）
    c,pg=page();load(pg,base+[{'id':'day:2026-12-11','kind':'day','date':'2026-12-11','sc':None,'x':1}],'2026-12-18T21:30:00+09:00')
    r=pg.evaluate("()=>checkBackup(JSON.stringify([{id:'day:2026-12-10',kind:'day',date:'2026-12-10'}])).ok.length")
    chk('中身のない day は読み込まない',r==0,r)
    pg.evaluate("setDay('2026-12-11',{x:null})");d=[o for o in pg.evaluate(LS) if o['kind']=='day']
    chk('全部なくなったら day を消す（sc:null が入っていても）',d==[],d)
    c.close()
    # 中1：全部の日が同じ場所（例：楽しいだけ×3日）だと、平均の◎が1日ずつの点にかぶって、点が見えず押せない
    c,pg=page();load(pg,base+[dy('2026-12-1%d'%i,60,1) for i in (4,5,6)],'2026-12-18T21:30:00+09:00');go(pg)
    bb=pg.locator('#evmap circle[data-d="2026-12-14"]').bounding_box()
    top=pg.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return e.dataset.d||''}",[bb['x']+bb['width']/2,bb['y']+bb['height']/2])
    chk('平均の◎が1日ずつの点の上にかぶらない（点を押せる）',top=='2026-12-14',top)
    c.close()
    # 小3：週ごとの › が未来へいくらでも進む（月ごとは今月で止まる）
    c,pg=page();load(pg,base,'2026-12-18T21:30:00+09:00');go(pg)
    dis=pg.locator('.datenav .ib >> nth=1').is_disabled()
    chk('週ごとの › は今週で止まる（月ごとと同じ）',dis,pg.locator('.datenav b').inner_text())
    c.close()
    b.close()
print(f'\n{res.count(True)}/{len(res)} 合格')
