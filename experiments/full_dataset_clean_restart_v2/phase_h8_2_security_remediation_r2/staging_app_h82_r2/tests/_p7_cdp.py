# Browser console capture via Edge remote debugging
import json, subprocess, os, time, socket, requests, websocket, threading
from pathlib import Path
ROOT=Path.cwd(); py=str(ROOT/'.venv/Scripts/python.exe')
edge=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
outdir=ROOT/'integrated_app/tests/browser_artifacts'
port=9223
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
server=subprocess.Popen([py,'integrated_app/app.py'],cwd=str(ROOT),env=env,stdout=open(outdir/'server2_out.log','w',encoding='utf-8'),stderr=open(outdir/'server2_err.log','w',encoding='utf-8'))
for _ in range(120):
    try:
        if requests.get('http://127.0.0.1:5000/api/health',timeout=30).status_code==200: break
    except: time.sleep(1)
user_data=outdir/'edge-profile'
user_data.mkdir(exist_ok=True)
browser=subprocess.Popen([edge,f'--remote-debugging-port={port}','--headless=new','--disable-gpu','--no-first-run',f'--user-data-dir={user_data}','about:blank'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
time.sleep(3)
try:
    ver=requests.get(f'http://127.0.0.1:{port}/json/version',timeout=10).json()
    ws_url=ver['webSocketDebuggerUrl']
    # use simple websocket-client? not installed. use raw socket? too much. fallback to /json/protocol + selenium not installed.
    # alternative: use python -m http.client to send CDP? no. We'll capture console by injecting? easier: use Playwright not installed.
    Path(outdir/'cdp_version.json').write_text(json.dumps(ver),encoding='utf-8')
    print('CDP',ws_url[:60])
except Exception as e:
    print('NOCDP',e)
browser.terminate(); server.terminate()
try: browser.wait(timeout=5)
except: browser.kill()
try: server.wait(timeout=5)
except: server.kill()
