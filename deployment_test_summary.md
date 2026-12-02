# DEPLOYMENT TEST SUMMARY

**VisionScreen Myopia FYDP — Phase 10 evidence audit**
Generated: 2026-11-28 · Project root: `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main`
Nature of every run below: **software / integration validation only.** None of these runs is a clinical participant test. Browser runs are automated headless simulations with synthetic participant IDs.

---

## 1. Test-run inventory (re-verified during this audit)

| # | Run | Evidence file (exact path) | Timestamp in file / mtime | Passed | Failed | Payload nature |
|---|---|---|---|---|---|---|
| 1 | Phase 5 artifact load/predict smoke | `E:\...\vision-screen-main\results\phase5_deployment\deployment_copy\smoke_checks.csv` (also `results\phase5_deployment\verify_stdout.log`) | Phase 5 | **25** | 0 | fixture feature vectors (no participant payload) |
| 2 | Phase 5.1 inference validation | `E:\...\vision-screen-main\results\phase5_1_production_strategy\inference_tests.csv` + `inference_test_report.md` | Phase 5.1 | **23** | 0 | replayed dataset rows; ground truth not recorded |
| 3 | Service-level suite | `E:\...\vision-screen-main\integrated_app\tests\EXECUTION_REPORT.md` | mtime 2026-11-28 04:52:08 | **10** | 0 | dataset-derived fixtures |
| 4 | Integration suite | `E:\...\vision-screen-main\integrated_app\tests\integration_report.json` (10 × `status:PASS`); stdout `int2_out.log` = `SUMMARY 10 / 10` | mtime 2026-11-28 06:52:08 | **10** | 0 | dataset-derived fixtures |
| 5 | Live HTTP, Flask dev server | `E:\...\vision-screen-main\integrated_app\tests\http_test_report.md` + `http_test_results.json` (8 × `ok:true`); `http_live3_out.log` = `8 / 8` | mtime 2026-11-28 05:06 | **8** | 0 | replay of first 2-row participant from `eye_level_dataset.csv`; no ground truth stored |
| 6 | Input-validation cases | `E:\...\vision-screen-main\integrated_app\tests\phase7_final_audit.md` (line 14) | 2026-11-28 | **9** | 0 | synthetic invalid payloads |
| 7 | Restart determinism | `E:\...\vision-screen-main\integrated_app\tests\phase7_final_audit.md` (line 33, `_p7_restart.py`) | 2026-11-28 | **2** | 0 | same payload across two processes |
| 8 | Model-load instrumentation | `E:\...\vision-screen-main\integrated_app\tests\phase7_final_audit.md` / `phase8_server_stability_report.md` (`LOAD_CALLS=1`) | 2026-11-28 | **1** | 0 | — |
| 9 | Consecutive-load probe (single process) | `E:\...\vision-screen-main\integrated_app\tests\phase7_consecutive.json` (12 records) | 2026-11-28T05:26:40 | **11** | **1** | synthetic; failure `ConnectionResetError(10054)` on 2nd `/api/predict` |
| 10 | Browser workflow, Flask | `E:\...\vision-screen-main\integrated_app\tests\phase7_browser_test_report.md` | 2026-11-28T05:26:40 | **PASS** | 0 | synthetic ID `P_BROWSER` (age 25, fabricated RT/correct) |
| 11 | Waitress stability load | `E:\...\vision-screen-main\integrated_app\tests\phase8_http_results.json` (37 × `ok:true`) + `phase8_server_stability_report.md` line 8 `37/37 PASS` | 2026-11-28T05:30:14 | **37** | 0 | synthetic health/predict payloads |
| 12 | Waitress readiness verdict | `E:\...\vision-screen-main\integrated_app\tests\phase8_final_readiness.md` (`20/20` health, `10/10` predict) | 2026-11-28T05:30:14 | included in #11 | — | synthetic |
| 13 | Prediction-UI end-to-end (browser) | `E:\...\vision-screen-main\integrated_app\tests\prediction_ui_e2e_results.json` (`pass:true`, 6 DOM checks + 3 eye cases + 3 hygiene flags) | 2026-11-28T05:46:43 | **12** | 0 | synthetic ID `P_UI` (age 24) |
| 14 | Feature-engineering unit audit | `E:\...\vision-screen-main\integrated_app\tests\audit_2026_11_28\feature_engineering_test_results.json` (`total 9, passed 9, failed 0`) | 2026-11-28 | **9** | 0 | computed from dataset rows |
| 15 | Training↔deployment feature parity | `E:\...\vision-screen-main\integrated_app\tests\audit_2026_11_28\parity_summary.csv` (9 features × 291 rows, `pass_rate` min **1.0**) | 2026-11-28 | **2,619 cell checks** | 0 | dataset rows |

### 1.1 Totals

| Metric | Count |
|---|---|
| Distinct test cases executed (rows 1–14) | **158** |
| **Successful tests** | **157** |
| **Failed tests** | **1** (Phase 7 consecutive load — WinError 10054; disclosed in `phase7_consecutive.json` and `phase7_final_audit.md`) |
| Additional cell-level parity checks | **2,619 passed / 0 failed** |
| Failed *earlier, superseded* attempts preserved in logs | `http_err.log` (10,602 B), `http_err2.log` (10,620 B), `http_err3.log` (10,602 B), `http_err4.log` (5,258 B), `int_stderr.log`, `smoke_stderr*.log` (5 files), `smoke_direct_err*.log` (3 files), `results\phase5_1_production_strategy\eval_stderr.log` (`SyntaxError: unterminated string literal`) |
| **Clinical participant test sessions** | **0 — NOT FOUND** |

---

## 2. Records containing predictions (all non-clinical)

| File | Prediction recorded | Ground truth present? |
|---|---|---|
| `integrated_app\tests\http_test_results.json` | left −4.833473636093231 (p 0.993), right −4.816509780445467 (p 0.949) | **No** |
| `integrated_app\tests\phase8_http_results.json` | both ≈ −4.833 / −4.817; restart repeat identical (−4.833473636093232) | **No** |
| `integrated_app\tests\prediction_ui_e2e_results.json` | right −2.826756883490192, left −2.4743032080690197, `p_myopia_mean` 0.996, ID `P_UI` | **No** |
| `integrated_app\tests\browser_artifacts\browser_sim.json`, `phase8_browser_checks.json` | both eyes −2.8004 / p 0.997 (identical values ⇒ fabricated payload) | **No** |
| `integrated_app\tests\smoke_direct_out3.log` | left −4.8335 / right −4.8165, `repeat True` | **No** |
| `model_prediction_regression_tests.xlsx` | 40 rows (Tier-2) | **Yes** — joined to `eye_level_dataset.csv` and `participant_level_dataset.csv`, 0 mismatches |

---

## 3. Readiness verdicts already on record (quoted, unmodified)

| Report | Verdict |
|---|---|
| `results\phase5_deployment\deployment_readiness_report.md` line 3 | **"NOT READY FOR CLINICAL DEPLOYMENT / READY FOR CONTROLLED INTEGRATION PLANNING"** |
| `results\phase5_1_production_strategy\deployment_decision_report.md` line 4 | **"NO-GO for clinical deployment"** |
| `integrated_app\tests\phase7_deployment_readiness.md` | **"Conditionally ready for controlled research/demo use only. Not production-clinical ready."** |
| `integrated_app\tests\phase8_final_readiness.md` line 6 | **"PASS for controlled local research/demo deployment on Windows with Waitress."** |
| `results\phase4_audit\reports\publication_readiness_report.md` line 15 | small cohort (149/291), **no external/prospective validation, no clinical validation**, cross-validation only |
| `integrated_app\models\PACKAGE_METADATA.json` line 16 | "No clinical/external validation claim." |

---

## 4. Tests that PASSED (summary)

25 Phase-5 smoke · 23 Phase-5.1 inference · 10 service-level · 10 integration · 8 live HTTP · 9 validation cases · 2 restart-determinism · 1 load instrumentation · 11/12 consecutive-load · 37 Waitress checks · 12 prediction-UI E2E flags · 9 feature-audit tests · 2,619 parity cell checks · `py_compile` pass on modified modules.

---

## 5. Tests that FAILED or were NOT executed

| Item | Status | Evidence |
|---|---|---|
| 2nd consecutive `/api/predict` on single Flask dev process | **FAILED** — `ConnectionResetError(10054)` | `integrated_app\tests\phase7_consecutive.json` record 12 |
| Phase 5.1 first evaluation attempt | **FAILED then superseded** — `SyntaxError: unterminated string literal` | `results\phase5_1_production_strategy\eval_stderr.log` |
| Earlier HTTP/smoke attempts | **FAILED then superseded** — connection tracebacks | `http_err*.log`, `smoke_stderr*.log`, `smoke_direct_err*.log`, `int_stderr.log` |
| PV-01 … PV-12 prediction validation | **NOT EXECUTED** | `results\phase5_deployment\prediction_validation_plan.md` + readiness blocker "Validation not executed" |
| Human/manual browser-and-device acceptance | **NOT FOUND (never performed)** | `phase7_deployment_readiness.md`, `phase8_final_readiness.md` |
| Clinical deployment validation | **NOT FOUND** | `missing_evidence_register.md` B2 |
| Prediction-UI end-to-end before fix | **FAILED pre-fix** (trained artifacts not invoked in normal UI completion flow) — fixed 2026-11-28 | `integrated_app\tests\prediction_ui_bug_report.md`, `prediction_ui_fix_report.md` |

---

## 6. Remaining software & integration issues (11 open)

1. **Flask dev server instability on Windows** — WinError 10054 on consecutive `/api/predict`; `phase7_deployment_readiness.md` states *Do not deploy with `app.run(debug=False)` as public server*. Waitress used instead (37/37 PASS) but this remains a deployment constraint.
2. **PV-01…PV-12 validation plan never executed** — blocks any formal deployment sign-off.
3. **No human/manual acceptance test** — all browser evidence is automated headless CDP.
4. **Security posture** — bind `127.0.0.1` only, no authentication, no TLS; explicitly listed as residual risk in `phase8_final_readiness.md`.
5. **No clinical validation** — Tier-1 evidence absent; Tier-2 metrics must never be presented as clinical results.
6. **Prediction-UI defect fixed but without a permanent regression guard** in the test suite (`prediction_ui_bug_report.md`).
7. **Environment inconsistency** — `EXECUTION_REPORT.md` records `ModuleNotFoundError: flask` for the venv while later HTTP runs executed Flask; dependency state is not pinned for the app layer beyond `results\phase5_deployment\dependency_manifest.txt`.
8. **Label/ground-truth inconsistencies unresolved** (D-01 … D-06 in the evidence report): 21 eye rows where `label` ≠ −0.50 D rule; 22 rows where `diagnosis` ≠ rule; 11 folder-derived `condition` conflicts; README row/participant drift.
9. **Missing Phase 6, Phase 9 and Phase 10 evidence; no git history** — provenance chain incomplete.
10. **README documentation drift** — 311 vs 342 raw rows, 300 vs 329 processed rows, 148 vs 149 participants, confusion matrix 39/1/0 vs file 45/0/2/22.
11. **Reported false-positive case (−1.69 D / 97.5 %) unreproduced**; nearest candidates documented; no payload fabricated. Also: legacy 0/1 payloads now require explicit `correct_format` (safe-reject by design).

**Repository hygiene note:** `integrated_app\tests\browser_artifacts\` contains large Edge user-data profile caches (`p7`, `p8`, `p8w`, `p9`, `pui`, `pui3–pui6`, `edge-cdp-profile*`, ~4,000+ files) left by CDP launches — cache, not test evidence, and excluded from this audit's evidence counts.

---

## 7. Bottom line for the defense paper

- **Software/deployment readiness:** 157 passing test cases (1 disclosed failure), feature parity 2,619/2,619, Waitress 37/37 — **research/demo grade, explicitly NOT clinical-deployment ready**.
- **Clinical testing evidence:** **0 participants / NOT FOUND.**
- **Metrics that may be quoted:** Tier-2 replay metrics (`tier2_replayed_dataset_regression_metrics.json`, 10 participants, per mode) with the mandatory non-clinical label, and — in a clearly quarantined section — cross-validation numbers.
- **Metrics that may NOT be quoted:** clinical accuracy, sensitivity, specificity, precision, F1, MAE, RMSE for deployment testing — all **NOT FOUND**.
