import json, time, subprocess, os, requests
from pathlib import Path
ROOT=Path.cwd(); base='http://127.0.0.1:5000'; py=str(ROOT/'.venv/Scripts/python.exe')
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
proc=subprocess.Popen([py,'-c',"from integrated_app.inference_service import InferenceService; print('LOADED')"],cwd=str(ROOT),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
out,err=proc.communicate(timeout=300)
print(out[-200:])
print(err[-200:])
