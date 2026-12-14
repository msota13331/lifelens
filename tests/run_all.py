"""LIFELENSの確認テストをまとめて実行する。
使い方：リポジトリの一番上で  python3 tests/run_all.py
必要なもの：pip install playwright && python3 -m playwright install chromium
各テストは "no errors" と出れば合格。スクリーンショットは tests/out/ に保存される。
"""
import glob,os,subprocess,sys
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(root)
if not os.path.exists('tests/perf/data.json'):subprocess.run([sys.executable,'tests/perf/gen.py'],check=True)  # 3年分の見本データを作る
bad=[]
for f in sorted(glob.glob('tests/t*.py')):
    r=subprocess.run([sys.executable,f],capture_output=True,text=True,timeout=600)
    out=r.stdout+r.stderr;ok=r.returncode==0 and ('Error' not in out)
    print(('OK  ' if ok else 'NG  ')+f);
    if not ok:bad.append(f);print('\n'.join(l for l in out.splitlines() if 'Error' in l or 'fail' in l)[:800])
print('\nすべて合格' if not bad else f'\n{len(bad)}件失敗: {bad}')
sys.exit(1 if bad else 0)
