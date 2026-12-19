"""写真の試作（t32・t33）で使う道具。tests/t*.py ではないので、これだけでは動かない。"""
import os,json,struct,subprocess,sys
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root);os.makedirs('tests/out',exist_ok=True)
# お試し版を組み立てる（tests/out/try.html）
subprocess.run([sys.executable,'tools/make_try.py'],check=True,capture_output=True)
PROD='file://'+os.path.abspath('index.html')
TRY='file://'+os.path.abspath('tests/out/try.html')
DBNAME='lifelens-photo-try'
data=json.load(open('tests/perf/data.json'))
base=[x for x in data if x['kind'] in('settings','routine')]
MOCK=open('tests/t23_qa_stage1.py',encoding='utf-8').read().split('MOCK="""')[1].split('"""')[0]
# 改善案2のまね：書き込み先の場所（パス）も覚える
MOCKP=MOCK.replace("window.__docs=docs;","window.__docs=docs;window.__paths=[];").replace("collection:p=>({","collection:p=>(window.__paths.push(p),{").replace("doc:p=>{","doc:p=>{window.__paths.push(p);")
assert MOCKP.count('__paths.push')==2
def ctx(b,errs,w=390,h=844,th='light',init=None,mock=False):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,color_scheme=th,timezone_id='Asia/Tokyo');pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    if mock:pg.add_init_script(f"({MOCKP})({json.dumps(init)})")
    return c,pg
def load(pg,url,arr,t,key=None):
    pg.clock.install(time=t);pg.goto(url)
    if arr is not None:
        k=key or ('lifelens-try-v1' if url==TRY else 'lifelens-v1')
        pg.evaluate("([k,d])=>localStorage.setItem(k,d)",[k,json.dumps(arr)]);pg.reload()
    pg.wait_for_timeout(700)
def to_step4(pg):
    pg.click('[data-a=dcOpen]');pg.wait_for_timeout(200)
    for i in range(4):pg.locator('#pane [data-a=dcEnd]').count() or (pg.click('#pane [data-a=dcGo][data-n="1"], #pane form[data-f=dcw] button.pri'),pg.wait_for_timeout(120))  # 2026-12-19 #6：使っていない手順は出ないので、⑤に着いたら止める  # ③は今日の体重があると「次へ」が保存ボタン
def shot(pg,name):pg.screenshot(path=f'tests/out/{name}.png',full_page=False)
def exif_app1():
    """向き＝6（90度回す）と、GPS の目次（緯度の向き N と緯度）を入れた Exif の区切り（FF E1）"""
    le=lambda f,*a:struct.pack('<'+f,*a)
    # TIFF：IFD0 は 8 から。2項目（向き・GPS の場所）
    ifd0_off=8;gps_off=ifd0_off+2+2*12+4
    ifd0=le('H',2)+le('HHII',0x0112,3,1,6)+le('HHII',0x8825,4,1,gps_off)+le('I',0)
    rat_off=gps_off+2+2*12+4
    gps=le('H',2)+le('HHI',1,2,2)+b'N\x00\x00\x00'+le('HHII',2,5,3,rat_off)+le('I',0)
    rat=le('II',35,1)+le('II',41,1)+le('II',0,1)
    tiff=b'II*\x00'+le('I',ifd0_off)+ifd0+gps+rat+b'GPS-TEST'
    body=b'Exif\x00\x00'+tiff
    return b'\xff\xe1'+struct.pack('>H',len(body)+2)+body
def make_jpeg(b,w=1600,h=1200,orient=True):
    """ページの中で横長の絵（左が赤・右が青）を JPEG にし、先頭の直後に Exif を差しこむ"""
    pg=b.new_page();pg.goto('about:blank')
    arr=pg.evaluate("""([w,h])=>new Promise(r=>{const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.fillStyle='#d33';g.fillRect(0,0,w/2,h);g.fillStyle='#33d';g.fillRect(w/2,0,w/2,h);c.toBlob(async b=>r([...new Uint8Array(await b.arrayBuffer())]),'image/jpeg',.9)})""",[w,h])
    pg.close();j=bytes(arr)
    return j[:2]+exif_app1()+j[2:] if orient else j
def files(jpg,name='a.jpg'):return [{'name':name,'mimeType':'image/jpeg','buffer':jpg}]
def wait_count(pg,n,ms=5000):
    pg.wait_for_function(f"""()=>new Promise(r=>{{const q=indexedDB.open('{DBNAME}');q.onsuccess=()=>{{const db=q.result;if(!db.objectStoreNames.contains('thumb')){{db.close();return r(false)}}const t=db.transaction('thumb').objectStore('thumb').count();t.onsuccess=()=>{{db.close();r(t.result==={n})}}}};q.onerror=()=>r(false)}})""",timeout=ms,polling=50)
def count_db(pg):
    return pg.evaluate(f"""()=>new Promise(r=>{{const q=indexedDB.open('{DBNAME}');q.onsuccess=()=>{{const db=q.result;if(!db.objectStoreNames.contains('thumb')){{db.close();return r(0)}}const t=db.transaction('thumb').objectStore('thumb').count();t.onsuccess=()=>{{db.close();r(t.result)}}}}}})""")
def read_db(pg,id):
    """保存された1件：一覧用・見る用のバイト列と、絵としての大きさ"""
    return pg.evaluate("""([n,id])=>new Promise(r=>{const q=indexedDB.open(n);q.onsuccess=()=>{const db=q.result,t=db.transaction(['thumb','full']);const a=t.objectStore('thumb').get(id),b=t.objectStore('full').get(id);
      t.oncomplete=async()=>{db.close();const o=a.result,f=b.result;if(!o)return r(null);
        const tb=await createImageBitmap(new Blob([o.thumb])),fb=await createImageBitmap(new Blob([f.full]));
        r({...Object.fromEntries(Object.entries(o).filter(([k])=>k!=='thumb')),keys:Object.keys(o),thumbIsBuf:o.thumb instanceof ArrayBuffer,fullIsBuf:f.full instanceof ArrayBuffer,
           thumb:[...new Uint8Array(o.thumb)],full:[...new Uint8Array(f.full)],tw:tb.width,th:tb.height,fw:fb.width,fh:fb.height})}}})""",[DBNAME,id])
def reads(pg):return pg.evaluate("window.__llPhoto.phDb.reads")
def api_put(pg,d,jpg):
    """写真の係の入口から1枚入れる（画面を通さない）"""
    pg.evaluate("async([d,a])=>{await window.__llPhoto.PH.put(d,'day',new File([new Uint8Array(a)],'a.jpg',{type:'image/jpeg'}))}",[d,list(jpg)])
def frame_put(pg,d,jpg,sel=None):
    """枠を押して写真を選ぶ（3タップの流れ：枠 → 写真 → 選ぶ）"""
    with pg.expect_file_chooser() as fc:pg.click(sel or f'#pane [data-ph=frame][data-d="{d}"]')
    n=count_db(pg);fc.value.set_files(files(jpg))
    pg.wait_for_timeout(100)
