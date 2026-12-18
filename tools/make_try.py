"""お試し版（試作だけを動かす版）を組み立てる。
使い方：リポジトリの一番上で  python3 tools/make_try.py
  index.html ＋ try/photo.js → tests/out/try.html（git には入らない）
していること：
  1) <head> のホーム画面用のタグ（manifest 〜 2つ目の theme-color。今は9行）を外す（改善案2と同じ）
  2) タイトルを「LIFELENS お試し版」にする
  3) <head> の最後に window.LL_PHOTO_TRY=1 を立てる（保存先の名前を本番と分けるため）
  4) 本体の目印 /*@PHOTO_TRY@*/ を try/photo.js の中身に置きかえる
どれかが思ったとおりでなければ、何も書かずに止まる（main の形が変わったのに気づくため）。
"""
import os,sys
HEAD_N=9  # 外す行の数（manifest・icon・apple-touch-icon・meta 4つ・theme-color 2つ）
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def stop(msg):print('止めました：'+msg);sys.exit(1)
def build(out=None):
    src=open(os.path.join(root,'index.html'),encoding='utf-8').read()
    js=open(os.path.join(root,'try','photo.js'),encoding='utf-8').read()
    lines=src.split('\n')
    # 1) ホーム画面用のタグを外す（資料では「10行」とあるが、数えると9行。行数が変わったら止める）
    try:
        a=next(i for i,l in enumerate(lines) if l.startswith('<link rel="manifest"'))
        th=[i for i,l in enumerate(lines) if l.startswith('<meta name="theme-color"')]
        b=th[1]
    except (StopIteration,IndexError):stop('ホーム画面用のタグが見つかりません')
    if b-a+1!=HEAD_N:stop(f'ホーム画面用のタグが{HEAD_N}行ではありません（{b-a+1}行）')
    removed=lines[a:b+1];lines=lines[:a]+lines[b+1:]
    html='\n'.join(lines)
    # 2) タイトル
    if html.count('<title>LIFELENS</title>')!=1:stop('<title> が見つかりません')
    html=html.replace('<title>LIFELENS</title>','<title>LIFELENS お試し版</title>')
    # 3) お試し版の印（本体のスクリプトより前）
    if html.count('</head>')!=1:stop('</head> がちょうど1つではありません')
    html=html.replace('</head>','<script>window.LL_PHOTO_TRY=1</script>\n</head>')
    # 4) 写真のコードを差しこむ
    mk='/*@PHOTO_TRY@*/'
    if html.count(mk)!=1:stop(f'目印 {mk} がちょうど1つではありません（{html.count(mk)}個）')
    if '</script' in js:stop('photo.js に </script が入っています')
    html=html.replace(mk,'/* ---- ここから try/photo.js（お試し版だけ） ---- */\n'+js+'\n/* ---- ここまで try/photo.js ---- */')
    out=out or os.path.join(root,'tests','out','try.html')
    os.makedirs(os.path.dirname(out),exist_ok=True)
    open(out,'w',encoding='utf-8').write(html)
    return out,removed,len(js.split('\n'))
if __name__=='__main__':
    out,removed,n=build(sys.argv[1] if len(sys.argv)>1 else None)
    print(f'外した行：{len(removed)}行（{removed[0][:30]}… 〜 {removed[-1][:30]}…）')
    print(f'差しこんだもの：window.LL_PHOTO_TRY=1／try/photo.js {n}行')
    print('書き出し：'+os.path.relpath(out,root))
