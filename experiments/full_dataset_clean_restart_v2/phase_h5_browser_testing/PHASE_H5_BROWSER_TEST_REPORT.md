# PHASE H5 — Real Browser End-to-End Testing (Staging)

Generated: 2026-11-29T05:04:08
Status: COMPLETE

## Environment
- Staging app: `phase_h5_browser_testing/staging_app_h5` (isolated copy of H4 staging)
- Server: Waitress on 127.0.0.1:5056
- Browser: Edge 158 headless, CDP automation
- Software synthetic fixtures only; not clinical participants.

## Results
- `browser_test_cases.csv`: 14 cases, 14 PASS, 0 FAIL
- `browser_prediction_results.csv`: 2 eye predictions recorded
- UV2 backend selected: `phaseD_uv2_h32`, 5 reg + 5 cls fold models verified
- OD/OS separation, -0.50D cutoff, sphere D, p_myopia, no fabricated CI/std, reproducibility, Phase 3 unilateral fallback, invalid-input 400 handling verified.

## Integrity
- Protected baseline: 13588. Changed: 0. Missing: 0. No protected files changed: True.
- Originals/H2-H4/models/HTML v3/prod API untouched.

## Restrictions
No retraining/promotion/production deployment/clinical claims. H6 not started.
