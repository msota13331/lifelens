/* ===== 写真で1日を残す（試作・お試し版だけ） =====
   tools/make_try.py が index.html の目印（@PHOTO_TRY@ のコメント）をこの中身に置きかえる。
   本番（index.html そのまま）には入らない。window.LL_PHOTO_TRY がないときは PH を作らない。
   並び：保存の層（phDb）→ 縮小（phShrink）→ 覚えておく（月ごとの画像）→ 画面 → 操作 */
if(window.LL_PHOTO_TRY){
/* 写真の保存場所の名前（試作専用。本番で作るときは別の名前にする） */
const PH_DB='lifelens-photo-try',PH_SLOTS=['day'];
/* 「写真を使う」の保存（'1'＝オフ、なし＝オン）。本番の settings には足さない */
const PH_OFF=lk('ll-photo-off');

/* ---------- 保存の層：IndexedDB を触るのはここだけ ---------- */
const phDb={db:null,reads:0,
  /* 開く。2秒たっても開けなければあきらめる */
  open(){return new Promise(res=>{let done=false;const end=v=>{if(!done){done=true;res(v)}};setTimeout(()=>end(null),2000);
    try{const q=indexedDB.open(PH_DB,1);
      q.onupgradeneeded=()=>{const db=q.result;/* 版が上がったときは入れ物・索引を足すだけ（写真は消さない） */
        if(!db.objectStoreNames.contains('thumb'))db.createObjectStore('thumb',{keyPath:'id'}).createIndex('date','date');
        if(!db.objectStoreNames.contains('full'))db.createObjectStore('full',{keyPath:'id'})};
      q.onsuccess=()=>{const db=q.result;if(done){db.close();return}db.onversionchange=()=>{db.close();phDb.db=null;PH.ok=false;render()};phDb.db=db;end(db)};
      q.onerror=()=>end(null);q.onblocked=()=>end(null)}catch(e){end(null)}})},
  /* 1回の取引で読む・書く */
  tx(stores,mode,fn){return new Promise((res,rej)=>{const t=phDb.db.transaction(stores,mode);let out;t.oncomplete=()=>res(out);t.onerror=t.onabort=()=>rej(t.error);out=fn(t)})},
  req:r=>new Promise((res,rej)=>{r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)}),
  /* 一覧用と見る用を1回でまとめて書く（片方だけ残らないように） */
  put(rec,full){return phDb.tx(['thumb','full'],'readwrite',t=>{t.objectStore('thumb').put(rec);t.objectStore('full').put({id:rec.id,full,type:'image/jpeg'})})},
  del(id){return phDb.tx(['thumb','full'],'readwrite',t=>{t.objectStore('thumb').delete(id);t.objectStore('full').delete(id)})},
  async get(id){phDb.reads++;let o=null;await phDb.tx(['thumb'],'readonly',t=>{phDb.req(t.objectStore('thumb').get(id)).then(v=>o=v)});return phOk(o)?o:null},
  async getFull(id){phDb.reads++;let o=null;await phDb.tx(['full'],'readonly',t=>{phDb.req(t.objectStore('full').get(id)).then(v=>o=v)});return o&&o.full instanceof ArrayBuffer?o.full:null},
  /* 1か月分の一覧用（m＝'2026-12'） */
  async month(m){phDb.reads++;let L=[];await phDb.tx(['thumb'],'readonly',t=>{phDb.req(t.objectStore('thumb').index('date').getAll(IDBKeyRange.bound(m+'-01',m+'-31'))).then(v=>L=v||[])});return L.filter(phOk)},
  /* 枚数と合計の大きさ */
  async stats(){let n=0,b=0;await phDb.tx(['thumb'],'readonly',t=>{const c=t.objectStore('thumb').openCursor();c.onsuccess=()=>{const k=c.result;if(!k)return;const o=k.value;if(phOk(o)){n++;b+=typeof o.bytes==='number'&&isFinite(o.bytes)?o.bytes:0}k.continue()}});return{n,b}},
  clear(){return phDb.tx(['thumb','full'],'readwrite',t=>{t.objectStore('thumb').clear();t.objectStore('full').clear()})}};
/* 壊れた1件は無視する（消さない）。知らない項目は気にしない */
const phOk=o=>!!o&&typeof o.date==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(o.date)&&PH_SLOTS.includes(o.slot)&&o.id===o.date+'|'+o.slot&&o.thumb instanceof ArrayBuffer;
/* 写真のデータ（ArrayBuffer）→ <img> に出す data: の文字。
   iPhone の枠の中では IndexedDB から読み戻した Blob を blob: のアドレスで出すと壊れた画像になるため、
   保存は ArrayBuffer、表示は data: にする */
const phURL=(buf,type)=>new Promise(res=>{const fr=new FileReader();fr.onload=()=>res(String(fr.result));fr.onerror=()=>res('');fr.readAsDataURL(new Blob([buf],{type:type||'image/jpeg'}))});

/* ---------- 縮小：画像を作り直す（位置情報などの写真の情報はここで全部落ちる） ---------- */
const phBlob=(c,q)=>new Promise((res,rej)=>c.toBlob(b=>b?res(b):rej(new Error('toBlob')),'image/jpeg',q));
async function phShrink(file){
  const u=URL.createObjectURL(file);
  try{const img=new Image();img.src=u;await img.decode();/* 画像要素は写真の向きの情報を自動で反映する */
    const W=img.naturalWidth,H=img.naturalHeight;if(!W||!H)throw new Error('size');
    const k=Math.min(1,1280/Math.max(W,H)),w=Math.max(1,Math.round(W*k)),h=Math.max(1,Math.round(H*k));/* 小さい写真は大きくしない */
    const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,w,h);g.drawImage(img,0,0,w,h);
    const full=await phBlob(c,.75);/* 1枚おおむね250KB以下を目安に（iPhone のカメラの写真で確かめた値から） */
    /* 一覧用：短い辺に合わせて真ん中を正方形に切り抜き、240px */
    const s=Math.min(W,H),t=document.createElement('canvas');t.width=t.height=240;const g2=t.getContext('2d');g2.fillStyle='#fff';g2.fillRect(0,0,240,240);g2.drawImage(img,(W-s)/2,(H-s)/2,s,s,0,0,240,240);
    const thumb=await phBlob(t,.7);
    c.width=c.height=t.width=t.height=0;/* 描いた板のメモリを早めに返す */
    return{thumb,full,w,h}}
  finally{URL.revokeObjectURL(u)}}

/* ---------- 覚えておく：月ごとの一覧用の画像（'2026-12' → Map(日付 → data: の文字)） ---------- */
const phMon=new Map(),phLoad=new Set(),phBusy=new Set();
const phMonAdd=(m,n)=>{const[y,mo]=m.split('-').map(Number);return ymd(new Date(y,mo-1+n,1)).slice(0,7)};
async function phLoadMonth(m){phLoad.add(m);let mp=new Map();
  try{const L=await phDb.month(m);for(const o of L)if(o.slot==='day'){const u=await phURL(o.thumb,o.type);if(u)mp.set(o.date,u)}}catch(e){}
  phLoad.delete(m);phMon.delete(m);phMon.set(m,mp);/* 新しく読んだ月を後ろに */
  while(phMon.size>6){const k=phMon.keys().next().value;phMon.delete(k)}/* 古い月から手放す */
  return mp}

/* ---------- 見た目（お試し版だけ。色・大きさの値はここだけ） ---------- */
const phCSS=document.createElement('style');phCSS.textContent=`
.phf{width:64px;height:64px;flex:none;border-radius:14px;background:var(--p2);border:1px solid var(--ln);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:0;cursor:pointer;overflow:hidden;position:relative;padding:0;color:var(--sub)}
.phf>span{font-size:22px;line-height:1;color:var(--ink)}.phf>small{font-size:10.5px;font-weight:700;margin-top:3px;white-space:nowrap}
.phf.has{border:0;background:none}.phf img{width:100%;height:100%;object-fit:cover;display:block}
.phf.busy::after{content:"";position:absolute;width:20px;height:20px;border-radius:50%;border:2px solid var(--ln);border-top-color:var(--ink);animation:phspin .8s linear infinite}
@keyframes phspin{to{transform:rotate(360deg)}}
.dchd:has(.phf){display:flex;align-items:center;gap:12px;text-align:left!important}.dchd:has(.phf)>div{flex:1}.dchd:has(.phf)>div>div{margin:0 0 6px!important}.dchd:has(.phf) p{margin-bottom:0!important}.dchd:has(.phf){margin-bottom:12px}
.phev{margin:10px 0 2px}
.phbig{margin:6px 0 4px;border-radius:14px;overflow:hidden;background:var(--p2)}.phbig img{width:100%;max-height:56vh;object-fit:contain;display:block}
`;document.head.append(phCSS);

/* ---------- 写真の係 ---------- */
PH={ok:false,n:0,b:0,
  /* 使える（IndexedDB が開けた）かつ「写真を使う」がオン */
  on(){if(!PH.ok)return false;try{return localStorage.getItem(PH_OFF)!=='1'}catch(e){return true}},
  async init(){
    if(!window.indexedDB){return}
    const db=await phDb.open();if(!db)return;/* 使えないときは写真に関わる部品を一切出さない（エラーも出さない） */
    PH.ok=true;await PH.count();render()},
  async count(){try{const s=await phDb.stats();PH.n=s.n;PH.b=s.b}catch(e){}},
  /* 設定の「表示」の下：写真を使う／写真 ◯枚 · ◯MB */
  setRows(){if(!PH.ok)return'';const on=PH.on();
    return `<div class="row" data-ph="set" style="min-height:48px;gap:8px;margin-top:6px"><span style="flex:1">写真を使う</span><button type="button" class="chip${on?' on':''}" data-a="phOn" aria-pressed="${on}">${on?'オン':'オフ'}</button></div><p class="mute num" data-ph="size" style="margin:0 0 4px">写真 ${PH.n}枚 · ${Math.ceil(PH.b/1e6)}MB</p>`},
  /* 「バックアップを保存」の下の1行（消えて戻せない所の注意） */
  backupNote(){return PH.ok?`<p class="mute" data-ph="note" style="margin:8px 0 0">写真はバックアップに入りません</p>`:''},
  /* 写真を1枚入れる（⑤と「直す」で同じものを使う）。縮めて2つの大きさを1回で書く。前の1件を返す（元に戻す用） */
  async put(d,slot,file){
    const z=await phShrink(file).catch(er=>{const x=new Error('read');x.ph='read';throw x});/* 読めない画像はここで失敗する */
    const id=d+'|'+slot,prev=await PH.snap(id),n=new Date(),at=ymd(n)+'T'+pad(n.getHours())+':'+pad(n.getMinutes());
    const tb=await z.thumb.arrayBuffer(),fb=await z.full.arrayBuffer();/* Blob のままでは保存しない（上の phURL の説明） */
    const rec={id,date:d,slot,thumb:tb,type:'image/jpeg',w:z.w,h:z.h,bytes:tb.byteLength+fb.byteLength,at,v:1};
    await phDb.put(rec,fb);await PH.after(d);return prev},
  /* 今の1件（一覧用・見る用）を丸ごと持っておく。ないときは null */
  async snap(id){const t=await phDb.get(id);if(!t)return null;return{t,f:await phDb.getFull(id)}},
  /* 外す（カメラロールの写真は消えない）。前の1件を返す */
  async remove(d,slot){const id=d+'|'+slot,prev=await PH.snap(id);await phDb.del(id);await PH.after(d);return prev},
  /* 元に戻す：持っておいた1件を書き戻す（null なら外す） */
  async restore(d,slot,prev){if(prev&&prev.f)await phDb.put(prev.t,prev.f);else await phDb.del(d+'|'+slot);await PH.after(d)},
  /* 書いたあと：数を数え直し、覚えている月の画像を入れかえ、描き直す */
  async after(d){await PH.count();await PH.reload(d.slice(0,7));render();if(PH.paint)PH.paint(d)},
  /* 月を読み直す（覚えていた月だけ） */
  async reload(m){if(phMon.has(m))await phLoadMonth(m)},
  /* その月（と前後の月）の一覧用をまだ読んでいなければ読み始める。読み終わったら描き直す */
  month(m){if(!PH.on()||sample)return;for(const mm of [m,phMonAdd(m,-1),phMonAdd(m,1)]){if(phMon.has(mm)||phLoad.has(mm))continue;
    phLoadMonth(mm).then(mp=>{if(!mp.size)return;render();mp.forEach((u,d)=>PH.paint(d))})}},
  /* 一覧用の画像（まだ読んでいなければ null） */
  thumb(d){const mp=phMon.get(d.slice(0,7));return mp&&mp.get(d)||null},
  /* ⑤・直すの「今日の1枚」の枠。未来の日・サンプル表示中は出さない */
  frame(d){if(!PH.on()||sample||d>today())return'';PH.month(d.slice(0,7));const u=PH.thumb(d),busy=phBusy.has(d)?' busy':'',ev=d===today()?'':' phev';
    if(u)return `<button type="button" class="phf has${busy}${ev}" data-ph="frame" data-d="${d}" data-a="phEdit" aria-label="${d===today()?'今日の1枚':jd(d)+'の写真'}"><img src="${u}" alt=""></button>`;
    return `<label class="phf${busy}${ev}" data-ph="frame" data-d="${d}" role="button" aria-label="${d===today()?'今日の1枚':jd(d)+'の写真'}"><span aria-hidden="true">${busy?'':'＋'}</span>${d===today()&&!busy?'<small>今日の1枚</small>':''}<input type="file" accept="image/*" name="phfile" data-d="${d}" hidden></label>`},
  /* 開いているシートの中の同じ日の枠だけを描き直す（シートを作り直さないのでスクロールが飛ばない） */
  paint(d){pane.querySelectorAll(`[data-ph=frame][data-d="${d}"]`).forEach(el=>{const t=document.createElement('template');t.innerHTML=PH.frame(d);el.replaceWith(t.content)})},
  /* 差し替える・外すのシート。from：どこから来たか（dc＝⑤／ev＝直す／page＝その日のページ） */
  editSheet(d,from){phFrom={d,from};const u=PH.thumb(d);
    open(`<h2>${jd(d)}</h2><div class="phbig" data-ph="big">${u?`<img src="${u}" alt="${jd(d)}の写真">`:''}</div><div class="acts"><label class="btn" data-ph="swap" role="button">差し替える<input type="file" accept="image/*" name="phfile" data-d="${d}" data-swap="1" hidden></label><button type="button" class="btn ghost" data-a="phRm" data-d="${d}">外す</button><button type="button" class="btn pri" data-a="phBack">閉じる</button></div>`);
    phDb.getFull(d+'|day').then(async f=>{if(!f)return;const src=await phURL(f,'image/jpeg');const im=pane.querySelector('[data-ph=big] img');if(im&&phFrom&&phFrom.d===d)im.src=src}).catch(()=>{})},
  /* 差し替えシートから元のシートへ戻る */
  back(){const f=phFrom;phFrom=null;if(!f)return close();if(f.from==='dc')dayClose(4);else if(f.from==='page'&&PH.dayPage)PH.dayPage(f.d);else evForm(f.d)},
  /* すべての記録を削除：写真も消す */
  wipe(){if(!PH.ok)return;phDb.clear().then(()=>{PH.n=0;PH.b=0;render()}).catch(()=>{})}
};

let phFrom=null;
/* ---------- 操作 ---------- */
Object.assign(act,{
  /* 写真を使う：押した瞬間に切りかえ（設定の「保存」とは別）。写真は消さない */
  phOn:(d,el)=>{const off=PH.on();try{off?localStorage.setItem(PH_OFF,'1'):localStorage.removeItem(PH_OFF)}catch(e){}
    if(el){el.classList.toggle('on',!off);el.setAttribute('aria-pressed',String(!off));el.textContent=off?'オフ':'オン'}render()},
  /* 写真の入った枠を押す → 差し替える／外す */
  phEdit:d=>{const from=pane.querySelector('.dcdots')?'dc':pane.querySelector('[data-ph=page]')?'page':'ev';PH.editSheet(d.d,from)},
  phBack:()=>PH.back(),
  /* 外す：確認の質問は出さない。直後に「元に戻す」 */
  phRm:async d=>{const day=d.d;let prev=null;try{prev=await PH.remove(day,'day')}catch(e){toast('保存できませんでした');return}
    PH.back();toast('外しました',()=>{PH.restore(day,'day',prev).catch(()=>toast('保存できませんでした'))})}
});
/* 写真を選んだとき（バックアップの読み込み name="file" とは別の名前） */
document.addEventListener('change',async e=>{const i=e.target;if(i.name!=='phfile'||!i.files||!i.files[0])return;
  const d=i.dataset.d,file=i.files[0],swap=i.dataset.swap==='1';i.value='';/* 同じ写真をもう一度選べるように */
  if(!d||!PH.on())return;
  if(swap)PH.back();/* 差し替えは元のシートに戻ってから回る印を出す */
  phBusy.add(d);PH.paint(d);let prev=null;
  try{prev=await PH.put(d,'day',file)}
  catch(er){phBusy.delete(d);PH.paint(d);toast(er&&er.ph==='read'?'この写真は読み込めませんでした':'保存できませんでした');return}
  phBusy.delete(d);PH.paint(d);
  if(prev)toast('差し替えました',()=>{PH.restore(d,'day',prev).catch(()=>toast('保存できませんでした'))})});/* 初めて入れたときはお知らせを出さない */

/* テストから写真の係を見るための入口（お試し版だけ） */
window.__llPhoto={PH,phDb};
PH.init();
}
