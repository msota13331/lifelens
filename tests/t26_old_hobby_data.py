# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t26_old_hobby_data.py）
# 趣味の削除（2026-12-17）：古いデータに趣味の項目（settings.hobbies・予定／記録／お金の hobby・計測中の cost・
# 活動とつないだお金 entryId）が残っていても、開く・編集・計測を止める・バックアップでエラーにならず、データを書きかえない
import os,json,datetime as dt
APP='file://'+os.path.abspath('index.html')
os.makedirs('tests/out',exist_ok=True)
from playwright.sync_api import sync_playwright
DN=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind']=='routine']
LS="JSON.parse(localStorage.getItem('lifelens-v1')||'[]')"
T='2026-12-17T20:00:00+09:00'
lw=DN('2026-12-08')*1440  # 先週の火曜日
old=base+[
  {'id':'settings','kind':'settings','budget':110000,'hobbies':['ゴルフ','読書'],'goals':[{'cat':'hobby','type':'max','h':15}]},
  {'id':'e1','kind':'entry','a':lw+19*60,'b':lw+21*60,'cat':'hobby','title':'ゴルフ練習','hobby':'ゴルフ','planId':None},
  {'id':'x1','kind':'tx','type':'out','amt':2400,'mc':'hobby','fixed':False,'memo':'ゴルフ練習','date':'2026-12-08','hobby':'ゴルフ','entryId':'e1'},
  {'id':'x2','kind':'tx','type':'out','amt':1650,'mc':'hobby','fixed':False,'card':False,'memo':'書籍','date':'2026-12-15','hobby':'読書'},
  {'id':'pl1','kind':'plan','title':'読書','cat':'hobby','date':'2026-12-19','s':14*60,'e':16*60,'hobby':'読書'},
  {'id':'timer','kind':'timer','a':DN('2026-12-17')*1440+19*60,'cat':'hobby','title':'ゲーム','hobby':'ゲーム','cost':500},
]
def srt(a):return sorted(a,key=lambda o:o['id'])
errs=[]
def press(pg,a,**ds):  # 画面にないボタンを押したことにする
    pg.evaluate("([a,ds])=>{const b=document.createElement('button');b.dataset.a=a;Object.assign(b.dataset,ds);document.body.append(b);b.click();b.remove()}",[a,ds]);pg.wait_for_timeout(300)
with sync_playwright() as p:
    b=p.chromium.launch()
    c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,timezone_id='Asia/Tokyo');pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.clock.install(time=T);pg.goto(APP);pg.evaluate("d=>localStorage.setItem('lifelens-v1',d)",json.dumps(old));pg.reload();pg.wait_for_timeout(700)
    # 1) 今日タブ：先週のふりかえりは出るが「趣味の時間」は出ない
    dig=pg.locator('.card.dig')
    assert dig.count()==1,'先週のふりかえりが出ていない'
    assert '趣味の時間' not in dig.inner_text() and '趣味：' not in dig.inner_text(),dig.inner_text()  # カテゴリ名の「趣味」は一文に出てよい
    # 2) どの画面を開いてもエラーなし・趣味の名前は出ない・データは変わらない
    for t in ['plan','review','body','today']:pg.click(f'nav [data-tab={t}]');pg.wait_for_timeout(200)
    press(pg,'goWk',d='2026-12-07');press(pg,'goMo',m='2026-12')
    press(pg,'goMoM',m='2026-12');pg.evaluate("()=>document.querySelectorAll('details.fold').forEach(d=>d.open=true)")
    assert '：ゴルフ' not in pg.inner_text('body') and '：読書' not in pg.inner_text('body'),'お金の記録に趣味の名前が出ている'
    press(pg,'goDay',d='2026-12-19');pg.wait_for_timeout(200)
    assert srt(pg.evaluate(LS))==srt(old),'開いただけで保存データが変わった'
    # 3) 古い記録を開いて保存しただけ → 趣味の名前は残る・つないだお金も消えない
    press(pg,'editEntry',id='e1');assert pg.locator('#pane [name=cost]').count()==0,'お金の欄が残っている'
    pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    by={o['id']:o for o in pg.evaluate(LS)}
    assert by['e1']['hobby']=='ゴルフ' and by['e1']['cat']=='hobby',by['e1']
    assert by['x1']==[o for o in old if o['id']=='x1'][0],by['x1']
    press(pg,'editPlan',id='pl1');pg.click('#pane form button.pri');pg.wait_for_timeout(300)
    assert {o['id']:o for o in pg.evaluate(LS)}['pl1']['hobby']=='読書','予定の趣味の名前が消えた'
    # 4) 古い計測（hobby・cost つき）を止める → 記録はできて、お金は増えない
    nt=len([o for o in pg.evaluate(LS) if o['kind']=='tx'])
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(200);press(pg,'stopTimer');pg.wait_for_timeout(300)
    now=pg.evaluate(LS);assert not any(o['id']=='timer' for o in now),'計測が止まらない'
    assert len([o for o in now if o['kind']=='tx'])==nt,'計測を止めたらお金が増えた'
    # 5) バックアップの書き出し：趣味の項目もそのまま入る
    pg.evaluate("()=>{navigator.clipboard.writeText=()=>Promise.reject(new Error('no'))}")
    pg.click('.setbtn');pg.wait_for_timeout(300);press(pg,'exportData');pg.wait_for_timeout(300)
    ex={o['id']:o for o in json.loads(pg.locator('#pane textarea').input_value())['items']}
    assert ex['settings']['hobbies']==['ゴルフ','読書'] and ex['x2']['hobby']=='読書',ex['settings']
    pg.screenshot(path='tests/out/t26_old_hobby.png')
    c.close();b.close()
assert not errs,errs
print('no errors')
