import time, subprocess, requests, json, os, signal, sys
from pathlib import Path
ROOT=Path.cwd()
# start server
proc=subprocess.Popen([str(ROOT/'.venv/Scripts/python.exe'), 'integrated_app/app.py'], cwd=str(ROOT), stdout=open(ROOT/'integrated_app/tests/flask_run_stdout.log','w',encoding='utf-8'), stderr=open(ROOT/'integrated_app/tests/flask_run_stderr.log','w',encoding='utf-8'))
time.sleep(10)
base='http://127.0.0.1:5000'
ok=False
for i in range(60):
    try:
        r=requests.get(base+'/api/health', timeout=120)
        print('health',r.status_code)
        ok=True
        break
    except Exception as e:
        time.sleep(2)
if not ok:
    print('NO_SERVER')
    proc.terminate()
    sys.exit(1)
# run http tests as subprocess
p=subprocess.run([str(ROOT/'.venv/Scripts/python.exe'),'integrated_app/tests/run_http_tests.py'], cwd=str(ROOT), capture_output=True, text=True, timeout=900)
Path(ROOT/'integrated_app/tests/http_out4.log').write_text(p.stdout,encoding='utf-8')
Path(ROOT/'integrated_app/tests/http_err4.log').write_text(p.stderr,encoding='utf-8')
print(p.stdout[-1000:])
print('ERR',p.stderr[-500:])
proc.terminate()
try: proc.wait(timeout=10)
except: proc.kill()
