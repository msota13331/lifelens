# QA（2026-12-17 第1段階）で見つけたバグの再現テスト。
# run_all.py には入らない名前にしてある（t で始まらない）。直したら合格するはず。全部合格したら t23 などに移す。
# 実行：リポジトリの一番上で  python3 tests/qa_known_bugs.py
# くわしくは docs/qa/2026-12-17-第1段階.md
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
FLOW='.card:has(h2:text("今日の流れ"))'
res=[]
def chk(name,ok,detail=''):res.append((ok,name,detail));print(('合格  ' if ok else '不合格 ')+name+('' if ok else '  → '+str(detail)[:200]))
def ctx(b,w=390,h=844):
    c=b.new_context(viewport={'width':w,'height':h},timezone_id='Asia/Tokyo');return c,c.new_page()
def start_real(pg):
    pg.click('[data-a=startReal]');pg.wait_for_timeout(200);pg.click('#pane [data-a=startRealYes]');pg.wait_for_timeout(300)
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
def load(pg,arr,t):
    pg.clock.install(time=t);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(arr));pg.reload();pg.wait_for_timeout(700)
def tx(pg,amt,mc=None,date=None):
    pg.click('[data-a=recMenu]');pg.wait_for_timeout(150);pg.click('#pane [data-a=txForm]');pg.wait_for_timeout(200)
    if mc:
        if not pg.locator(f'#pane [data-chip=mc][data-v={mc}]').is_visible():pg.click('#pane [data-a=mcAll]')
        pg.click(f'#pane [data-chip=mc][data-v={mc}]')
    if date:pg.click('#pane details.more summary');pg.fill('#pane [name=date]',date)
    pg.fill('#pane [name=amt]',amt);pg.click('#pane form button.pri');pg.wait_for_timeout(300)
with sync_playwright() as p:
    b=p.chromium.launch()
    # B1（中）家賃（住居）を先に入れると、次の支出の使いみちが「住居・固定費」で始まる
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg)
    tx(pg,'80000','home');tx(pg,'680')
    t=[o for o in pg.evaluate(LS) if o['kind']=='tx'][-1]
    chk('B1 家賃のあと、使いみちを触らずに入れた680円が住居・固定費にならない',not(t['mc']=='home' and t['fixed']),(t['mc'],t['fixed']))
    c.close()
    # B2（中）startAt が今より未来（端末の時計を戻した）だと、終わった予定に確認ボタンが出ず、未確認も数えない
    fut=[dict(x) for x in base]
    for x in fut:
        if x['id']=='settings':x['startAt']=DN('2026-12-20')*1440+600
    c,pg=ctx(b);load(pg,fut,'2026-12-17T21:00:00+09:00')
    chk('B2 startAt が未来でも、今日の終わった予定に「予定どおり」が出る',pg.locator(FLOW+' [data-a=confirm]').count()>0,pg.locator(FLOW).inner_text()[:150])
    c.close()
    # （2026-12-17 直し方を変更：未来の startAt は書きかえず、いちばん古い記録で読みかえる。記録がない人は今日の0時）
    lo=DN('2026-12-17')*1440
    c,pg=ctx(b);load(pg,fut+[{'id':'e1','kind':'entry','a':lo+780,'b':lo+840,'cat':'study','title':'勉強'}],'2026-12-17T21:00:00+09:00')
    pg.clock.fast_forward('24:00:00');pg.click('nav [data-tab=today]');pg.wait_for_timeout(300)
    chk('B2 startAt が未来でも、翌日に前日の未確認バナーが出る（記録がある人）',pg.locator('[data-a=goDay].banner').count()==1)
    c.close()
    # B3（小）予算0・収入0のとき、ホームの「今月のようす」に「収支 −¥680」が出る
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg);tx(pg,'680','food')
    pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));const s=a.find(o=>o.id==='settings');s.home=[{k:'flow',on:true},{k:'month',on:true}];localStorage.setItem('lifelens-v1',JSON.stringify(a))}")
    pg.reload();pg.wait_for_timeout(600)
    chk('B3 収入0のホーム「今月のようす」に「−¥680」が出ない','−¥680' not in pg.locator('#view').inner_text())
    c.close()
    # B4（小）お金・体重だけの人の週ふりかえりで「記録をはじめて 3日」と「この週はまだ記録がありません。」が同時に出る
    mo=base+[{'id':'w:2026-12-15','kind':'w','date':'2026-12-15','kg':70.1},{'id':'x1','kind':'tx','type':'out','amt':500,'mc':'food','date':'2026-12-16','memo':''},{'id':'x2','kind':'tx','type':'out','amt':500,'mc':'food','date':'2026-12-17','memo':''}]
    c,pg=ctx(b);load(pg,mo,'2026-12-17T21:00:00+09:00');pg.click('nav [data-tab=review]');pg.wait_for_timeout(300);v=pg.locator('#view').inner_text()
    chk('B4 「記録をはじめて 3日」と「この週はまだ記録がありません」が同時に出ない',not('記録をはじめて 3日' in v and 'この週はまだ記録がありません' in v))
    c.close()
    # B5（小）始めたあとに先月の支出を入れても、月ごとの収支のグラフで先月を見られない
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg);tx(pg,'80000','home','2026-11-25')
    pg.click('nav [data-tab=review]');pg.click('[data-a=sub][data-v=money]');pg.wait_for_timeout(400)
    chk('B5 先月（11月）に入れた支出が月ごとの収支に出る','11月' in pg.locator('#mchart').text_content(),pg.locator('#mchart').text_content()[:80])
    c.close()
    # B6（小）始める前の日に記録を足すと、その日の円の「記録した時間」が「—」
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg)
    lo=DN('2026-12-16')*1440
    pg.evaluate("e=>{const a=JSON.parse(localStorage.getItem('lifelens-v1'));a.push(e);localStorage.setItem('lifelens-v1',JSON.stringify(a))}",{'id':'pre','kind':'entry','a':lo+840,'b':lo+960,'cat':'study','title':'勉強'})
    pg.reload();pg.wait_for_timeout(600)
    pg.evaluate("()=>{const b=document.createElement('button');b.dataset.a='goDay';b.dataset.d='2026-12-16';document.body.append(b);b.click();b.remove()}");pg.wait_for_timeout(300)
    svg=pg.locator('#view svg[aria-label^="24時間の円"]').first.text_content()
    chk('B6 記録がある前日の円で「記録した時間」が「—」にならない','—' not in svg,svg)
    c.close()
    # B7（小・前から）金額「1.5」が15円、「-500」が500円の支出として保存される（Android の数字キーボードには . と - がある）
    c,pg=ctx(b);pg.clock.install(time='2026-12-17T12:30:00+09:00');pg.goto(APP);pg.wait_for_timeout(600);start_real(pg)
    tx(pg,'1.5','food');saved=[o['amt'] for o in pg.evaluate(LS) if o['kind']=='tx']
    chk('B7 「1.5」が15円で保存されない',15 not in saved,saved)
    c.close()
    b.close()
ng=[r for r in res if not r[0]]
print(f'\n{len(res)}件中 {len(ng)}件が不合格（＝まだ直っていないバグ）')
raise SystemExit(1 if ng else 0)
