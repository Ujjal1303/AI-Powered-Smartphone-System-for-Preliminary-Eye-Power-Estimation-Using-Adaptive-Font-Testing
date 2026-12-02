# MISSING EVIDENCE REGISTER

**VisionScreen Myopia FYDP — Phase 10 evidence audit**
Generated: 2026-11-28 · Project root: `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main`

**Rule applied:** anything not directly supported by a file in this repository is marked **NOT FOUND**. No value was invented, inferred from training records, or reconstructed from memory.

---

## A. Evidence search scope (what was searched)

| Area | Directories / file types searched |
|---|---|
| Phase folders | `results\phase2`, `phase2_1`, `phase3_run1`, `phase3_full_run1`, `phase4_audit`, `phase4_1_resolution`, `phase5_deployment`, `phase5_1_production_strategy`, `figures`, `gpu_audit`, `model_audit`, `tables` |
| Application | `integrated_app\` (root, `templates\`, `static\`, `models\`, `backup\`, `tests\`, `tests\audit_2026_11_28\`, `tests\browser_artifacts\`) |
| Data | `data\`, `data\processed\`, `data\raw\`, `data\raw\real_participant\`, `data\raw\scripts\` |
| Docs / root | `docs\`, `config\`, `models\`, `templates\`, root `*.md *.txt *.json *.xlsx *.csv` |
| Archives | `visionscreen_model_deployment.zip` (54 entries enumerated, not extracted) |
| Git | `.git` — **absent**, project and parent folder |
| Extensions | `.md .txt .json .log .csv .tsv .xlsx .py .js .html .yaml .yml .cfg .ini .out` |
| Excluded | `.venv\`, `__pycache__`, Edge browser-profile caches under `tests\browser_artifacts\p7|p8|p8w|p9|pui*` (cache, not evidence) |

---

## B. NOT FOUND items

### B1. Phase 10 / OpenCode execution summary
- **Status:** **NOT FOUND**
- **Searched:** filenames (`phase[_- ]?10`, `opencode`, `execution[_- ]?summary`) across the whole tree; content patterns `Phase 10`, `phase10`, `PHASE10`, `phase_10`, `phase-10`, `OpenCode execution`, `opencode execution`, `execution summary`, `execution_summary`, `defense paper` across **3,900** text files; **54** ZIP entries. Hits: **0 / 0 / 0**.
- **Evidence that would be needed:** the Phase 10 run log/report itself (task list, commands, timestamps, tool outputs, results), or the OpenCode session transcript.
- **Impact:** the FYDP paper cannot cite a Phase 10 execution; it must cite this audit instead.

### B2. Genuine clinical deployment test sessions (Tier-1)
- **Status:** **NOT FOUND — 0 participants clinically tested through the deployed app**
- **Searched:** all `integrated_app\tests\*.md|json|log`, `browser_artifacts\` JSON captures, `results\phase5_deployment\*`, `results\phase5_1_production_strategy\*`, ZIP.
- **Evidence that would be needed:** per-session record containing `participant_id`, eye (OD/OS), **measured refraction**, timestamp, device/session id, and the app's prediction for that same participant-eye.
- **Impact:** items 1–3, 6–15 of the required evidence table are **NOT FOUND** for clinical sessions; no clinical accuracy/sensitivity/specificity/MAE/RMSE may be claimed.

### B3. Normal participants tested / myopic participants tested (clinical)
- **Status:** **NOT FOUND (0 / 0)**; Tier-2 replay gives 5 and 5 but those are **dataset re-feeds, not test sessions**.
- **Evidence needed:** session log with ground-truth diagnosis per participant.
- **Impact:** participant-tested counts must be reported as 0 with an explicit explanation.

### B4. OD/OS clinical measurement counts from live sessions
- **Status:** **NOT FOUND**. (Dataset counts 147 OD / 144 OS are *dataset* counts, not test-session counts.)

### B5. Actual-vs-predicted pairing from a browser/HTTP/Waitress run
- **Status:** **NOT FOUND.** No server request/response log retains ground truth; test drivers read `sphere`/`diagnosis` **only** in `integrated_app\_audit_run.py`.
- **Evidence needed:** instrumented `/api/predict` call log capturing ground truth, or a signed test-session export.

### B6. Phase 9 execution evidence
- **Status:** **NOT FOUND.** Only artefact: orphan Edge profile directory `integrated_app\tests\browser_artifacts\p9\` (968 cache files — **not evidence**).

### B7. Phase 6 execution evidence
- **Status:** **NOT FOUND.** Three prose mentions only (`integrated_app\templates\index.html`, `integrated_app\tests\phase7_deployment_readiness.md`, `integrated_app\tests\_write_p7.py`).

### B8. Git history
- **Status:** **NOT FOUND.** `.git` absent from project and parent folder → no commit history, authorship, or change timeline can be audited.

### B9. PV-01 … PV-12 validation execution
- **Status:** **NOT FOUND (plan only).** `results\phase5_deployment\prediction_validation_plan.md` defines 12 cases; `deployment_readiness_report.md` states *"Validation not executed"*.
- **Evidence needed:** executed PV results file with pass/fail per case.

### B10. Human/manual browser-and-device acceptance test record
- **Status:** **NOT FOUND.** All reports state it remains outstanding (`phase7_deployment_readiness.md`, `phase8_final_readiness.md`, `final_integration_fix_report.md`).

### B11. Exact reported false-positive case (−1.69 D / 97.5 %)
- **Status:** **NOT FOUND** — no record pairs *Actual Normal* with *−1.69 D at 97.5 %*. Nearest candidates documented in §8 of `PHASE10_EXECUTION_EVIDENCE_REPORT.md`. **No input was fabricated to reproduce it.**

### B12. Hyperopic / out-of-scope cohort
- **Status:** **NOT FOUND.** `data\raw\real_participant\Hyperopia\` contains 0 files; `data\hyperopia_dataset.csv` (500 rows) is **CTGAN-synthetic** and must not be presented as participants. README lists hyperopia collection as future work.

### B13. Clinical metrics computed from a deployment session
- **Status:** **NOT FOUND** — confusion matrix, accuracy, sensitivity, specificity, precision, F1, MAE, RMSE for genuine clinical deployment testing are all **NOT FOUND**.

### B14. Ultraviolet/unlabeled cohort ground truth
- **Status:** **NOT FOUND (by design).** `data\prediction_dataset.csv` (244 rows / 114 ids) and `data\raw\real_participants_unlabeled.csv` (244 rows / 114 ids) have **blank** `sphere`/`sphere_od` and **zero participant-id overlap** with the labelled 156-participant cohort. These are prediction inputs, not validated participants.

### B15. Independently labelled participant counts
- **Status:** **CONFLICTING, NOT RESOLVED.** See discrepancies D-02 … D-06 in the evidence report; conflicting label definitions were preserved rather than reconciled.

---

## C. What exists instead (do not substitute silently)

| Available | Where | May it be called "clinical testing"? |
|---|---|---|
| 149 participants / 291 eyes ground truth | `data\processed\eye_level_dataset.csv` | **No** — dataset |
| 10 participants replayed through the deployed pipeline (40 records) | `model_prediction_regression_tests.xlsx` → `tier2_replayed_dataset_regression_records.csv` | **No** — Tier-2 software regression |
| Nested-CV predictions, 149 participants | `results\phase3_full_run1\predictions\outer_test_predictions_all.csv` | **No** — cross-validation |
| 157 passing software test cases | `integrated_app\tests\*`, `results\phase5_*\*` | **No** — software validation only |
| Browser runs | `integrated_app\tests\browser_artifacts\*`, `phase7/8 reports` | **No** — automated headless simulation with synthetic IDs |

---

## D. Minimum evidence needed to upgrade Tier-2 to clinical validation

1. Ethics-approved session records linking a real measured refraction (OD and OS separately) to a session id.
2. The deployed app's prediction for that same session, timestamped, with the artifact/version hash.
3. Frozen rule applied identically to both sides (−0.50 D), with ≥ +0.50 D excluded.
4. Pre-registered sample size and analysis plan; CI reporting.
5. Independent hold-out cohort not present in the development dataset.

**Until all five exist: clinical validation status = NOT ESTABLISHED.**
