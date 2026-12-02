# Browser test with Edge headless
import json, subprocess, os, time, sys
from pathlib import Path
ROOT=Path.cwd(); py=str(ROOT/'.venv/Scripts/python.exe')
edge=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
outdir=ROOT/'integrated_app/tests/browser_artifacts'
outdir.mkdir(parents=True, exist_ok=True)
# start server
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
server=subprocess.Popen([py,'integrated_app/app.py'],cwd=str(ROOT),env=env,stdout=open(outdir/'server_out.log','w',encoding='utf-8'),stderr=open(outdir/'server_err.log','w',encoding='utf-8'))
import requests
for _ in range(120):
    try:
        if requests.get('http://127.0.0.1:5000/api/health',timeout=30).status_code==200: break
    except: time.sleep(1)
# dump DOM + console via headless --dump-dom not enough; use --headless --print-to-pdf for page render and --enable-logging for console
pdf=outdir/'page.pdf'
cmd=[edge,'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',f'--print-to-pdf={pdf}','--virtual-time-budget=15000','http://127.0.0.1:5000/']
p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
print(p.returncode)
print(pdf.exists(), pdf.stat().st_size if pdf.exists() else 0)
# use CDP via remote-debugging-port? simpler: run with --dump-dom
p2=subprocess.run([edge,'--headless=new','--disable-gpu','--dump-dom','--virtual-time-budget=8000','http://127.0.0.1:5000/'],capture_output=True,text=True,timeout=60,encoding='utf-8',errors='replace')
(Path(outdir/'dump_dom.html')).write_text(p2.stdout,encoding='utf-8')
print('DOM', 'Predict' in p2.stdout, 'participantIdInput' in p2.stdout, 'downloadCSV' in p2.stdout)
server.terminate()
try: server.wait(timeout=10)
except: server.kill()
