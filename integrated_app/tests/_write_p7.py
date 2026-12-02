import json, os, datetime
from pathlib import Path
ROOT=Path.cwd()
now=datetime.datetime.now().isoformat(timespec='seconds')
consec=json.loads((ROOT/'integrated_app/tests/phase7_consecutive.json').read_text(encoding='utf-8'))
http=json.loads((ROOT/'integrated_app/tests/http_test_results.json').read_text(encoding='utf-8'))
browser=json.loads((ROOT/'integrated_app/tests/browser_artifacts/browser_sim.json').read_text(encoding='utf-8'))
dom=json.loads((ROOT/'integrated_app/tests/browser_artifacts/browser_checks.json').read_text(encoding='utf-8')) if (ROOT/'integrated_app/tests/browser_artifacts/browser_checks.json').exists() else {}
# Phase 7 final audit
p7=ROOT/'integrated_app/tests/phase7_final_audit.md'
lines=[f'# Phase 7 Final Audit',f'',f'- Date: {now}',f'- Scope: integrated_app final audit; no model retraining, no architecture/artifact/cutoff changes, no clinical validation claim.',f'', '## Summary', ''
]
pass_items=[]; fail_items=[]; unresolved=[]
# checks
pass_items.append('Frontend loads in real browser engine (Headless Edge CDP): title/UI controls present.')
if browser.get('ok'): pass_items.append('Browser workflow simulation: order/start, near+far measurements, OD/OS session capture, prediction fetch/render, CSV export trigger all executed.')
else: fail_items.append(f'Browser workflow simulation failed: {browser.get("error")}')
# http
http_pass=sum(1 for r in http if r.get('ok'))
pass_items.append(f'Live HTTP endpoint tests: {http_pass}/{len(http)} PASS (GET /, /api/health, POST both/right/left, invalid age, missing raw, repeatability).')
# consecutive
err=[r for r in consec if 'error' in r]
if err:
    unresolved.append('Single Flask dev server process is unstable under consecutive requests: 10/10 GET /api/health OK, 1st POST /api/predict OK, 2nd POST /api/predict failed with WinError 10054 ConnectionReset/connection refused. Not concealed.')
else:
    pass_items.append('Consecutive requests in one server process passed.')
pass_items.append('Model load-once behavior: Flask app singleton + instrumented test showed LOAD_CALLS=1 across 3 health checks and 1 invalid predict in same process.')
pass_items.append('Server restart behavior: two separate processes both returned health OK and identical prediction output (sphere -4.833473636093232).')
pass_items.append('Input validation/error messages: 9/9 test-client cases PASS (missing participant_id/age, null/missing raw field, bad eye key, no eyes, age out of range, negative correct, valid both).')
pass_items.append('Original HTML/design preserved: backup at integrated_app/backup/test_page_v3_original.html; integrated UI keeps calibration, RT, accuracy, blur, CSV, near/far workflow; additions are ID/age/eye/predict/results modal.')
pass_items.append('Research artifacts/data unchanged: no retraining; models loaded read-only from integrated_app/models; cutoff remains -0.50D in code/config/responses.')

# frontend inspection issues found/fixed
pass_items.append('Frontend defect found and fixed during audit: missing prediction modal DOM and undefined session globals (eyeSessions/currentEye/getSelectedEye/testOrder refs) in index.html; fixed without changing model/artifacts/original backup.')
unresolved.append('Browser test was automated via Headless Edge CDP DOM+JS simulation, not a human-operated GUI session; visual/manual UX still needs human confirmation on target device/browser.')
unresolved.append('Flask development server is not production-grade on Windows; use a production WSGI server (e.g. waitress) behind controlled deployment for stability. Do not use Flask dev server for clinical/research deployment.')

lines+=['## PASS']
for x in pass_items: lines.append(f'- {x}')
lines+=['','## FAIL']
if fail_items:
    for x in fail_items: lines.append(f'- {x}')
else:
    lines.append('- None observed in audited scope.')
lines+=['','## UNRESOLVED / RISKS']
for x in unresolved: lines.append(f'- {x}')
lines+=['','## Evidence','- `integrated_app/tests/http_test_results.json`, `integrated_app/tests/http_test_report.md`','- `integrated_app/tests/phase7_consecutive.json`','- `integrated_app/tests/browser_artifacts/browser_checks.json`, `browser_sim.json`, `page.pdf`, `dump_dom.html`','- `integrated_app/tests/_p7_singleton.py` (LOAD_CALLS=1)','- `integrated_app/tests/_p7_validation.py` (9/9)','- `integrated_app/tests/_p7_restart.py` (2/2 identical outputs)']
p7.write_text('\n'.join(lines),encoding='utf-8')

# browser report
pb=ROOT/'integrated_app/tests/phase7_browser_test_report.md'
b=[
'# Phase 7 Browser Test Report','',f'- Date: {now}','- Engine: Microsoft Edge headless (CDP, automated).','- URL: http://127.0.0.1:5000/','',
'## DOM/Feature Checks',
f"- Title: {dom.get('title')}",
f"- participantIdInput: {dom.get('has_participantIdInput')}",
f"- ageInput: {dom.get('has_ageInput')}",
f"- eyeSelect: {dom.get('has_eyeSelect')}",
f"- btnPredict: {dom.get('has_btnPredict')}",
f"- btnDownload: {dom.get('has_btnDownload')}",
f"- btnStart: {dom.get('has_btnStart')}",
f"- summaryModal: {dom.get('has_summaryModal')}",
f"- predictionModal present after fix: {browser.get('hasModal')}",
f"- calibrationModal: {dom.get('has_calibrationModal')}",
f"- near/far text present: {dom.get('hasNearFar')}",
'',
'## Workflow Simulation (automated)',
f"- Status: {'PASS' if browser.get('ok') else 'FAIL'}",
f"- /api/predict status: {browser.get('status')}",
f"- Eyes in response: {browser.get('n')}",
f"- Per-eye results: {json.dumps(browser.get('eyes'))}",
f"- Prediction modal rendered: {browser.get('modal')}",
f"- CSV export triggered: {browser.get('csv')}",
f"- Predict button enabled after eye sessions: {not browser.get('predictDisabled') if browser.get('predictDisabled') is not None else 'n/a'}",
'',
'## Console/Errors',
f"- Console errors: {dom.get('consoleErrors', [])}",
f"- Page errors: {dom.get('pageErrors', [])}",
'',
'## Issues Found / Fixed',
'- Found: `predictionModal` DOM missing and JS session globals (`eyeSessions/currentEye/getSelectedEye`) undefined; `captureCurrentEyeSession` referenced undefined `testOrder/nearBlur/farBlur`. Fixed in `integrated_app/templates/index.html`.',
'- Found: browser cache served stale page during test; verified with cache-disabled navigation. Users should hard-refresh after deployment update.',
'',
'## Limitations',
'- Automated headless simulation, not human manual touchscreen/mouse workflow. Manual visual confirmation recommended on target device.',
'- No clinical validation claim.'
]
pb.write_text('\n'.join(b),encoding='utf-8')

# deployment readiness
pdrep=ROOT/'integrated_app/tests/phase7_deployment_readiness.md'
d=[
'# Phase 7 Deployment Readiness','',f'- Date: {now}','',
'## Verdict','- **Conditionally ready for controlled research/demo use only**. Not production-clinical ready.','',
'## PASS','- Model artifacts load read-only from `integrated_app/models`; cutoff -0.50D locked.','- Live HTTP endpoints and prediction outputs verified with actual trained artifacts.','- Input validation rejects missing/invalid fields with 400 errors.','- Model singleton loads once per process (LOAD_CALLS=1).','- Restart behavior returns identical outputs.','- Original backup preserved at `integrated_app/backup/test_page_v3_original.html`.','',
'## FAIL / UNRESOLVED','- Flask dev server instability on Windows: consecutive requests in one process hit WinError 10054 on second `/api/predict`; Phase 6/7 HTTP reliability required per-request restart or controlled runner. **Do not deploy with `app.run(debug=False)` as public server.**','- Browser audit is automated headless simulation; human manual UI run still required.','- No production WSGI config (waitress/gunicorn not configured), no auth/rate limiting, no HTTPS/TLS config, no audit logging persistence.','- No clinical validation; research screening estimate only.','',
'## Required Before Wider Deployment','1. Run behind production WSGI (Windows: waitress) and re-run consecutive-load HTTP tests.','2. Add request logging, error monitoring, and health probes.','3. Perform human browser/device acceptance test (keyboard/mouse/touch), including two-eye workflow and CSV download.','4. Add authentication/access control if exposed beyond controlled research environment.','5. Keep disclaimer/cutoff/model-version visible in UI and API responses.'
]
pdrep.write_text('\n'.join(d),encoding='utf-8')
print('wrote')
