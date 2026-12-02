# Phase 7 Browser Test Report

- Date: 2026-11-28T05:26:40
- Engine: Microsoft Edge headless (CDP, automated).
- URL: http://127.0.0.1:5000/

## DOM/Feature Checks
- Title: VisionScreen Pro — v3 Dual-Distance
- participantIdInput: True
- ageInput: True
- eyeSelect: True
- btnPredict: True
- btnDownload: True
- btnStart: True
- summaryModal: True
- predictionModal present after fix: True
- calibrationModal: True
- near/far text present: True

## Workflow Simulation (automated)
- Status: PASS
- /api/predict status: 200
- Eyes in response: 2
- Per-eye results: [{"eye": "left", "sphere": -2.8004, "p": 0.997}, {"eye": "right", "sphere": -2.8004, "p": 0.997}]
- Prediction modal rendered: True
- CSV export triggered: {'csvOk': True, 'clicked': True}
- Predict button enabled after eye sessions: True

## Console/Errors
- Console errors: []
- Page errors: []

## Issues Found / Fixed
- Found: `predictionModal` DOM missing and JS session globals (`eyeSessions/currentEye/getSelectedEye`) undefined; `captureCurrentEyeSession` referenced undefined `testOrder/nearBlur/farBlur`. Fixed in `integrated_app/templates/index.html`.
- Found: browser cache served stale page during test; verified with cache-disabled navigation. Users should hard-refresh after deployment update.

## Limitations
- Automated headless simulation, not human manual touchscreen/mouse workflow. Manual visual confirmation recommended on target device.
- No clinical validation claim.