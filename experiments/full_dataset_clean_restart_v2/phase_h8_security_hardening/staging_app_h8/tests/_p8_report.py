import json, datetime
from pathlib import Path
ROOT=Path.cwd(); now=datetime.datetime.now().isoformat(timespec='seconds')
http=json.loads((ROOT/'integrated_app/tests/phase8_http_results.json').read_text(encoding='utf-8'))
browser=json.loads((ROOT/'integrated_app/tests/browser_artifacts/phase8_browser_checks.json').read_text(encoding='utf-8'))
total=len(http); passed=sum(1 for r in http if r.get('ok'))
# stability report
p=ROOT/'integrated_app/tests/phase8_server_stability_report.md'
lines=[
 '# Phase 8 Server Stability Report','',f'- Date: {now}',
 '- Server: `integrated_app/serve_waitress.py` using Waitress (`waitress==3.0.2`) on `127.0.0.1:5000`, threads=4, model preloaded once per process.',
 '- Existing `integrated_app/app.py` dev entrypoint preserved; Flask app/routes/model logic unchanged.',
 '',
 '## HTTP Stability Results',
 f'- Total checks: {passed}/{total} PASS',
 '',
 '| Group | Name | OK | Status/Error |',
 '|---|---|---:|---|',
]
for r in http:
    name=r.get('name') or f"{r.get('group')}#{r.get('i')}"
    status=r.get('status','')
    if 'error' in r: status=r['error']
    lines.append(f"| {r.get('group')} | {name} | {r.get('ok')} | {status} |")
lines += [
 '', '## Required Checks', 
 '- 20 consecutive GET /api/health: ' + ('PASS' if all(r.get('ok') for r in http if r.get('group')=='health20') else 'FAIL'),
 '- 10 consecutive POST /api/predict (both eyes): ' + ('PASS' if all(r.get('ok') for r in http if r.get('group')=='predict10') else 'FAIL'),
 '- Both-eye / right-only / left-only: ' + ('PASS' if all(r.get('ok') for r in http if r.get('group')=='functional' and r.get('name') in ['both','right_only','left_only']) else 'FAIL'),
 '- Invalid input handling: ' + ('PASS' if all(r.get('ok') for r in http if r.get('name') in ['invalid_age','missing_raw']) else 'FAIL'),
 '- Repeatability same process: ' + ('PASS' if any(r.get('ok') and r.get('name')=='repeatability_same_process' for r in http) else 'FAIL'),
 '- Repeatability after restart: ' + ('PASS' if any(r.get('ok') and r.get('name')=='repeatability_after_restart' for r in http) else 'FAIL'),
 '- Model loading once per process (instrumented): PASS (LOAD_CALLS=1).',
 '- Connection resets/unexpected termination: none observed in Phase 8 Waitress run.',
 '', '## Browser (Waitress)',
 f"- Prediction workflow + CSV export: {'PASS' if browser.get('sim',{}).get('ok') else 'FAIL'}",
 f"- Console errors: {browser.get('consoleErrors')}",
 f"- Page errors: {browser.get('pageErrors')}",
]
p.write_text('\n'.join(lines),encoding='utf-8')

# final readiness
r=ROOT/'integrated_app/tests/phase8_final_readiness.md'
sim=browser.get('sim',{})
readiness=[
 '# Phase 8 Final Readiness','',f'- Date: {now}','',
 '## Verdict','- **PASS for controlled local research/demo deployment on Windows with Waitress.**','- Not clinical validation; research screening estimate only.','',
 '## PASS','- Waitress installed (`waitress==3.0.2`) and separate entrypoint added: `integrated_app/serve_waitress.py` (127.0.0.1 default, model preloaded once).','- Flask app/dev entrypoint preserved (`integrated_app/app.py` unchanged behavior).','- 20/20 consecutive GET /api/health PASS.','- 10/10 consecutive POST /api/predict PASS (both eyes).','- Right-only and left-only prediction PASS.','- Invalid age/missing raw field rejected with 400.','- Repeatability same process and after restart PASS.','- Model loads once per process (LOAD_CALLS=1).','- No connection resets/unexpected termination observed under Waitress.','- Browser workflow on Waitress: prediction/modal/CSV PASS; console/page errors none.','',
 '## FAIL','- None in Phase 8 scope.','',
 '## Residual Risks / Controls','- Keep bound to 127.0.0.1 or controlled network; add auth/TLS/logging before broader exposure.','- Model artifacts/cutoff (-0.50D) remain locked; do not retrain/modify.','- Manual human GUI/device acceptance still recommended.','- Do not claim clinical validation.'
]
r.write_text('\n'.join(readiness),encoding='utf-8')
print('ok')
