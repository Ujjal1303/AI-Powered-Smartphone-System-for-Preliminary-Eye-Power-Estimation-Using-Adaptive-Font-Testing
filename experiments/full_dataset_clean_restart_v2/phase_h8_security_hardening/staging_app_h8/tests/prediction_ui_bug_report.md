# Prediction UI Bug Report

- Date: 2026-11-28T05:45:20
- Scope: integrated_app frontend prediction display; no model/artifact/preprocessing/cutoff changes.

## Symptom
After completing near/far tests, UI showed only "All Tests Complete" summary (near/far summaries, correct/avg RT, Download CSV, Close & Clear). ML prediction was not displayed.

## Root Causes
1. **Missing prediction modal DOM**: `index.html` had JS calling `renderPrediction()`/`closePrediction()` and referencing `predictionModal/predictionContent/predictionStatus`, but no corresponding HTML elements existed. Prediction render would throw/fail silently in UI flow.
2. **Missing session state/globals**: prediction JS referenced `eyeSessions`, `currentEye`, `getSelectedEye()`, and used undefined `testOrder/nearBlur/farBlur` in `captureCurrentEyeSession()`. This broke payload capture.
3. **No auto prediction on completion**: `finishTest()` captured session and showed summary, but never called `/api/predict`. Summary modal had no "Get ML Prediction" action.
4. **Validation UX gap**: missing participant ID/age produced blocking alert only; no inline/status guidance in summary.

## Evidence
- Pre-fix browser simulation showed `ReferenceError: currentEye is not defined` / missing `predictionModal`.
- Network behavior before fix: no browser-triggered `/api/predict` on completion path.

## Impact
- Trained ML artifacts were not invoked/displayed in normal UI completion flow. CSV export still worked.
