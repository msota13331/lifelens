# 実行はリポジトリの一番上で：python3 tests/run_all.py（または python3 tests/t34_photo_try_fix.py）
# 写真で1日を残す（試作・お試し版だけ）社長の感想を受けた直し（2026-12-18）
#  1) その日のページの写真の場所を押せる：写真なし→「＋」で選ぶ／写真あり→差し替える・外す
#  2) サンプル表示中も⑤とその日のページに枠を出し、押すとお知らせだけ（何も保存しない）
#  3) 「予定と実際をくわしく」で移ったときだけ「‹ 戻る」。押すと同じ日のその日のページ。別の日・別のタブで消える
#  4) 予定タブの週の帯：昨日までの写真のある日に小さな四角
#  5) 本番（index.html そのまま）には何も出ず、lifelens-v1 も変わらない
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from photo_util import *
from playwright.sync_api import sync_playwright
errs=[]
NOW='2026-12-19T20:00:00+09:00'
day14={'id':'day:2026-12-14','kind':'day','date':'2026-12-14','sc':80,'x':1,'y':-1}
arr=data+[day14]
def plan(pg):pg.click('nav [data-tab=plan]');pg.wait_for_timeout(300)
def page_d(pg):return pg.locator('#pane [data-ph=page]').get_attribute('data-d')
def open_page(pg,d):
    """1日の評価を通さずに、その日のページを開く（予定タブのカレンダーの写真の日・‹ ›と同じ入口）"""
    pg.evaluate("d=>window.__llPhoto.PH.dayPage(d)",d);pg.wait_for_timeout(400)
with sync_playwright() as p:
    b=p.chromium.launch()
    J=make_jpeg(b,1200,900,False)
    # ---- 1) 写真の場所を押す ----
    c,pg=ctx(b,errs);load(pg,TRY,arr,NOW);pg.wait_for_timeout(300)
    open_page(pg,'2026-12-14')
    cv=pg.locator('#pane [data-ph=cover]')
    assert cv.is_visible() and cv.inner_text().replace('\n','')=='＋この日の1枚' and count_db(pg)==0
    pg.set_input_files('#pane [data-ph=cover] input[name=phfile]',files(J));wait_count(pg,1);pg.wait_for_timeout(600)
    assert page_d(pg)=='2026-12-14' and cv.get_attribute('data-a')=='phEdit' and cv.locator('img').count()==1
    assert cv.locator('img').get_attribute('src').startswith('data:image/jpeg')
    order=pg.evaluate("[...document.querySelectorAll('#pane [data-ph=page] [data-ph]')].map(e=>e.dataset.ph)")
    assert order[:2]==['sw','cover'],order
    shot(pg,'t34_page_photo')
    # 押すと差し替える／外す。閉じるとその日のページに戻る
    cv.click();pg.wait_for_timeout(300);assert pg.locator('#pane [data-ph=swap]').count()==1 and pg.locator('#pane [data-a=phRm]').count()==1
    pg.click('#pane [data-a=phBack]');pg.wait_for_timeout(300);assert page_d(pg)=='2026-12-14'
    # 外す → 「＋」に戻る → 元に戻す → 写真が戻る
    cv.click();pg.wait_for_timeout(300);pg.click('#pane [data-a=phRm]');wait_count(pg,0);pg.wait_for_timeout(300)
    assert page_d(pg)=='2026-12-14' and cv.get_attribute('data-a') is None and cv.locator('input[name=phfile]').count()==1
    pg.click('#toast button');wait_count(pg,1);pg.wait_for_timeout(500);assert cv.locator('img').count()==1
    # 今日は「今日の1枚」、未来の日へは進めない
    open_page(pg,'2026-12-19');assert cv.inner_text().replace('\n','')=='＋今日の1枚'
    open_page(pg,'2026-12-25');assert page_d(pg)=='2026-12-19'
    # 「写真を使う」がオフなら写真の場所は出さない
    pg.evaluate("localStorage.setItem('ll-try-photo-off','1')");open_page(pg,'2026-12-14');assert cv.is_hidden()
    pg.evaluate("localStorage.removeItem('ll-try-photo-off')");pg.keyboard.press('Escape');pg.wait_for_timeout(200)
    # ---- 3) ‹ 戻る ----
    open_page(pg,'2026-12-14');pg.click('#pane [data-a=goDay]');pg.wait_for_timeout(300)
    rb=pg.locator('#view [data-ph=ret]')
    assert pg.locator('#wkstrip').count()==1 and rb.count()==1 and rb.inner_text()=='‹ 戻る'
    shot(pg,'t34_ret')
    rb.click();pg.wait_for_timeout(400);assert page_d(pg)=='2026-12-14'
    pg.keyboard.press('Escape');pg.wait_for_timeout(200);assert rb.count()==1  # 閉じただけなら残る
    pg.locator('#wkstrip [data-a=pick][data-d="2026-12-15"]').click();pg.wait_for_timeout(200);assert rb.count()==0  # 別の日で消える
    pg.locator('#wkstrip [data-a=pick][data-d="2026-12-14"]').click();pg.wait_for_timeout(200);assert rb.count()==0  # 戻ってきても出ない
    # 別のタブに移って戻ると消えている
    pg.click('[data-a=calBack]');open_page(pg,'2026-12-14');pg.click('#pane [data-a=goDay]');pg.wait_for_timeout(300);assert rb.count()==1
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(200);plan(pg);assert pg.locator('#wkstrip').count()==1 and rb.count()==0
    # 月に戻ると消える
    pg.click('[data-a=calBack]');open_page(pg,'2026-12-14');pg.click('#pane [data-a=goDay]');pg.wait_for_timeout(300);pg.click('[data-a=calBack]');pg.wait_for_timeout(200)
    pg.locator('.calm [data-d="2026-12-13"]').click();pg.wait_for_timeout(200);assert rb.count()==0
    # その日のページ以外から移ったときは出ない
    pg.click('nav [data-tab=today]');pg.wait_for_timeout(200);pg.locator('#view [data-a=goDay]').first.click();pg.wait_for_timeout(300)
    assert pg.locator('#wkstrip').count()==1 and rb.count()==0
    # ---- 4) 週の帯 ----
    pg.locator('#wkstrip [data-a=pick][data-d="2026-12-15"]').click();pg.wait_for_timeout(300)
    assert pg.locator('#wkstrip [data-ph=wk]').count()==7
    assert pg.locator('#wkstrip [data-d="2026-12-14"] [data-ph=wk] img').count()==1 and pg.locator('#wkstrip [data-ph=wk] img').count()==1
    h1=pg.locator('#wkstrip').bounding_box()['height']
    pg.locator('#wkstrip [data-a=pick][data-d="2026-12-14"]').click();pg.wait_for_timeout(200)
    pg.evaluate("()=>document.querySelector('[data-a=calBack]').click()");pg.wait_for_timeout(100)
    pg.locator('.calm [data-d="2026-12-03"]').click();pg.wait_for_timeout(300)  # 写真のない週でも高さは同じ
    assert pg.locator('#wkstrip [data-ph=wk] img').count()==0 and abs(pg.locator('#wkstrip').bounding_box()['height']-h1)<1
    shot(pg,'t34_week')
    c.close()
    # 写真が1枚もなければ週の帯は今のまま
    c,pg=ctx(b,errs);load(pg,TRY,arr,NOW);plan(pg);pg.locator('.calm [data-d="2026-12-15"]').click();pg.wait_for_timeout(300)
    assert pg.locator('#wkstrip [data-ph]').count()==0
    c.close()
    # ---- 2) サンプル表示 ----
    for th in ['light','dark']:
        c,pg=ctx(b,errs,th=th);load(pg,TRY,None,NOW)
        plan(pg);d=pg.locator('.calm [data-ph=cell]').last.get_attribute('data-d')
        pg.locator('.calm [data-ph=cell]').last.click();pg.wait_for_timeout(300)
        cv=pg.locator('#pane [data-ph=cover]');assert cv.get_attribute('data-a')=='phSmp' and cv.locator('.phsq').count()==1
        assert pg.locator('#pane input[name=phfile]').count()==0
        shot(pg,f't34_sample_{th}')
        cv.click();pg.wait_for_timeout(200);assert pg.locator('#toast').inner_text()=='自分の記録を始めると使えます'
        # 今日は「＋」
        open_page(pg,'2026-12-19');assert cv.get_attribute('data-a')=='phSmp' and cv.inner_text().replace('\n','')=='＋今日の1枚'
        cv.click();pg.wait_for_timeout(200)
        # 週の帯にも見本
        pg.click('#pane [data-a=goDay]');pg.wait_for_timeout(300);assert pg.locator('#view [data-ph=ret]').count()==1
        pg.locator('#wkstrip [data-a=pick]').first.click();pg.wait_for_timeout(200)
        assert pg.locator('#wkstrip [data-ph=wk]').count()==7
        assert count_db(pg)==0 and pg.evaluate("localStorage.getItem('lifelens-try-v1')") in (None,'[]')
        c.close()
    # ---- 5) 本番には何も出ない ----
    c,pg=ctx(b,errs);load(pg,PROD,arr,NOW)
    before=pg.evaluate("localStorage.getItem('lifelens-v1')")
    plan(pg);pg.locator('.calm [data-d="2026-12-14"]').click();pg.wait_for_timeout(300)
    assert pg.locator('[data-ph]').count()==0 and pg.evaluate("typeof window.__llPhoto")=='undefined'
    pg.click('nav [data-tab=review]');pg.click('.seg [data-v=eval]');pg.wait_for_timeout(300)
    assert pg.locator('[data-ph]').count()==0
    assert pg.evaluate("localStorage.getItem('lifelens-v1')")==before
    c.close()
    b.close()
src=open('index.html',encoding='utf-8').read()
assert 'data-ph' not in src and 'phRet' not in src and '自分の記録を始めると使えます' not in src
print(errs[:3] or 'no errors')
