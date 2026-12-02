# PHASE 10 EXECUTION EVIDENCE REPORT

**VisionScreen Myopia FYDP — clinical testing & deployment evidence recovery audit**

| Field | Value |
|---|---|
| Report generated | 2026-11-28 (local) |
| Project root | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main` |
| Audit mode | Read-only forensic recovery; **no retraining, no model/config/cutoff change, no research artifact modified** |
| Classification rule applied | **Frozen:** myopia if sphere **≤ −0.50 D**, else normal; **≥ +0.50 D = out of scope** for binary classification |
| Cutoff altered? | **No** (`MYOPIA_CUTOFF = -0.50` untouched) |
| Clinical validation claimed? | **NO.** No clinical validation result is asserted anywhere in this report. |
| Files created by this audit | 5 (listed in §10) |

---

## 1. Phase 10 / OpenCode execution summary — NOT FOUND

**Status: NOT FOUND.** No Phase 10 folder, report, log, JSON, or OpenCode execution summary exists in this repository.

### 1.1 Search executed (reproducible)

| Search | Scope | Pattern(s) | Hits |
|---|---|---|---|
| Filename scan | whole tree, excluding `.venv`, `.git`, `__pycache__` | `phase[_\- ]?10`, `opencode`, `execution[_\- ]?summary` | **0** |
| Content scan | **3,900** text files (`.md .json .log .txt .csv .tsv .py .js .html .yaml .yml .out .cfg .ini`), < 5 MB each | `Phase 10`, `phase10`, `PHASE10`, `phase_10`, `phase-10`, `OpenCode execution`, `opencode execution`, `execution summary`, `execution_summary`, `defense paper`, `defense_paper` | **0** |
| Archive scan | `visionscreen_model_deployment.zip` — **54 entries** enumerated (not extracted) | same filename pattern | **0** |
| Git history | `Test-Path <root>\.git` and recursive scan of project + parent folder | — | **`.git` NOT PRESENT → no git history exists** |

Search log artefact: `C:\Users\User\AppData\Local\Temp\opencode\phase10_search_log.json`
(`timestamp 2026-11-28T21:04:32`, `files_scanned_content: 3900`, `filename_hits: []`, `content_hits: []`, `zip_entries_total: 54`, `zip_name_hits: []`, `git_present: false`).

The only pre-existing "execution" artefacts are `execution_manifest.json` (false-positive audit, 2026-11-28T06:53:40) and `results/phase3_full_run1/manifests/final_execution_manifest.json` (Phase 3 training) — **neither is a Phase 10 / OpenCode execution summary.**

### 1.2 Phase inventory that actually exists

| Phase | Artefacts | Status |
|---|---|---|
| 1 | only CTGAN synthetic-data prose references in `src\ctgan_generator.py` | no folder |
| 2, 2.1 | `results\phase2\`, `results\phase2_1\` | present |
| 3, 3.1 | `results\phase3_run1\`, `results\phase3_full_run1\` | present |
| 4, 4.1 | `results\phase4_audit\`, `results\phase4_1_resolution\` | present |
| 5, 5.1 | `results\phase5_deployment\`, `results\phase5_1_production_strategy\` | present |
| **6** | prose mentions only (`integrated_app\templates\index.html`, `phase7_deployment_readiness.md`) | **NOT FOUND** |
| 7 | `integrated_app\tests\phase7_*.md/json/log` | present |
| 8 | `integrated_app\tests\phase8_*.md/json/log` | present |
| **9** | only orphan Edge profile dir `integrated_app\tests\browser_artifacts\p9\` (968 files, browser cache) | **NOT FOUND** |
| **10** | — | **NOT FOUND** |

---

## 2. Evidence table (19 required items)

**Status legend:** `FOUND (dataset)` = exists as dataset/ground-truth evidence; `FOUND (Tier-2)` = exists as replayed-dataset-row regression evidence, **not** a clinical session; `NOT FOUND` = no supporting evidence exists.

| # | Required item | Status | Original filename | Exact directory path | Column / JSON field / log entry | Records used | Calculation method |
|---|---|---|---|---|---|---|---|
| 1 | Normal participants tested | **NOT FOUND** (clinical sessions: **0**) | — | searched `integrated_app\tests\*.md/json/log`, `browser_artifacts\*`, `results\phase5_deployment\`, `results\phase5_1_production_strategy\`, ZIP | no session record with ground truth | 0 | No record pairs a deployed prediction with ground truth for a new human session |
| 1b | Normal participants — Tier-2 replay | FOUND (Tier-2) | `model_prediction_regression_tests.xlsx` | `E:\...\vision-screen-main\` | sheet `predictions`, `case='normal'` → `participant_id` ∈ {16, 36, 49, 87, 220} | 5 participants (10 eye rows) | distinct `participant_id` in the `normal` case group |
| 2 | Myopic participants tested | **NOT FOUND** (clinical sessions: **0**) | — | same as #1 | — | 0 | — |
| 2b | Myopic participants — Tier-2 replay | FOUND (Tier-2) | `model_prediction_regression_tests.xlsx` | `E:\...\vision-screen-main\` | sheet `predictions`, `case='myopia'` → `participant_id` ∈ {4, 7, 8, 9, 10} | 5 participants (10 eye rows) | distinct `participant_id` in the `myopia` case group |
| 3 | Total participants tested | **NOT FOUND** (clinical sessions: **0**); Tier-2 = **10** | `model_prediction_regression_tests.xlsx` | `E:\...\vision-screen-main\` | `participant_id` | 40 rows → 10 distinct | distinct `participant_id` |
| 4 | Right-eye measurements (OD) | **NOT FOUND** (sessions); Tier-2 `both` mode = **10 OD**; dataset = **147 OD** | `model_prediction_regression_tests.xlsx`, `data\processed\eye_level_dataset.csv` | `E:\...\vision-screen-main\` | `eye='right'` → mapped `OD` | Tier-2 20 OD rows (10 per each of 2 modes); dataset 147 | count of `eye=='right'` |
| 5 | Left-eye measurements (OS) | **NOT FOUND** (sessions); Tier-2 `both` mode = **10 OS**; dataset = **144 OS** | same | same | `eye='left'` → mapped `OS` | Tier-2 20 OS rows; dataset 144 | count of `eye=='left'` |
| 6 | Actual clinical reference sphere, OD & OS | **NOT FOUND** from live sessions; **FOUND (dataset)** per eye | `eye_level_dataset.csv` + `participant_level_dataset.csv` | `E:\...\vision-screen-main\data\processed\` | `sphere` (per eye) cross-checked vs `power_right` (OD) / `power_left` (OS) | 291 eye rows / 149 participants; Tier-2 joins: 40/40 | direct join on `participant_id`+`eye`; **0 value mismatches** |
| 7 | Predicted sphere OD & OS | **NOT FOUND** from sessions; **FOUND (Tier-2)** | `model_prediction_regression_tests.xlsx` | `E:\...\vision-screen-main\` | `sphere` (per row, paired with `eye`) | 40 rows (3 modes) | inference output recorded per eye/mode; range **[−4.183, −0.050] D** |
| 8 | Actual & predicted myopia classifications | **NOT FOUND** from sessions; **FOUND (Tier-2)** | `model_prediction_regression_tests.xlsx` + frozen rule | `E:\...\vision-screen-main\` | actual = `sphere ≤ −0.50`; predicted = `predicted_label_cutoff_0p50` (= source `label_cutoff`, 0/40 disagreements) | 40 | threshold applied at ±0.50 boundaries |
| 9 | Confusion matrix | **NOT FOUND** (clinical); **FOUND (Tier-2, per mode)** | `tier2_replayed_dataset_regression_metrics.json` | `E:\...\vision-screen-main\` | `metrics_by_mode.<mode>.classification.confusion_matrix_positive_class_myopia` | both 20 / right 10 / left 10 | positive class = myopia |
| 10 | Accuracy | **NOT FOUND** (clinical); **FOUND (Tier-2)** | same | same | `...classification.accuracy` | as #9 | (TP+TN)/n |
| 11 | Sensitivity | **NOT FOUND** (clinical); **FOUND (Tier-2)** | same | same | `...classification.sensitivity` | as #9 | TP/(TP+FN) |
| 12 | Specificity | **NOT FOUND** (clinical); **FOUND (Tier-2)** | same | same | `...classification.specificity` | as #9 | TN/(TN+FP) |
| 13 | Precision | **NOT FOUND** (clinical); **FOUND (Tier-2)** | same | same | `...classification.precision` | as #9 | TP/(TP+FP) |
| 14 | F1-score | **NOT FOUND** (clinical); **FOUND (Tier-2)** | same | same | `...classification.f1` | as #9 | 2·P·R/(P+R) |
| 15 | MAE / RMSE | **NOT FOUND** (clinical); **FOUND (Tier-2)** | same | same | `...regression_all_paired_records.mae_d` / `.rmse_d` | as #9 | mean\|e\|, √mean(e²), e = predicted − actual |
| 16 | Successful tests | **FOUND (software)** — **157 test cases passed** (+2,619 parity cell checks) | see §4 of `deployment_test_summary.md` | `E:\...\integrated_app\tests\`, `E:\...\results\phase5_*\` | `status='PASS'`, `ok:true`, `summary '10 / 10'`, `37/37 PASS` | 157 | sum of distinct non-duplicated test runs |
| 17 | Failed tests | **FOUND (software)** — **1 test case failed**; 4 earlier superseded run logs with tracebacks | `phase7_consecutive.json`, `http_err*.log`, `smoke_stderr*.log`, `int_stderr.log` | `E:\...\integrated_app\tests\` | `error: ConnectionResetError(10054...)` | 1 of 12 in that run | explicit failure record, disclosed not concealed |
| 18 | Remaining software / integration issues | **FOUND** | `deployment_test_summary.md` (this report, §6) | — | — | 11 open items | consolidated from readiness/audit reports |

> **Every value above is traceable to a named file/column. No value was inferred from training records to fill a clinical-testing cell.**

---

## 3. Verification of the evidence

### 3.1 Participant counts vs eye-level measurement counts (kept separate)

| Source | File | Rows | Unique participants | OD rows | OS rows |
|---|---|---|---|---|---|
| Modelled dataset | `data\processed\eye_level_dataset.csv` | 291 (eye-level) | **149** | 147 | 144 |
| Participant-level | `data\processed\participant_level_dataset.csv` | 458 | 458 (`included` 142, `included_partial` 7 → **149 in model**, `excluded` 309) | `power_right` | `power_left` |
| Raw capture | `data\raw\real_participants.csv` | 342 | **156** | — (`eye` col: right 171) | — (`eye` col: left 171) |
| Tier-2 replay | `model_prediction_regression_tests.xlsx` (`predictions`) | 40 | **10** | 20 (all modes) | 20 (all modes) |

- **Participants are never counted as eyes.** Tier-2 `both` mode = 20 eye-level records from **10 participants**.
- OD/OS are held separately in every metric (`metrics_by_mode.right_only` contains only OD, `left_only` only OS).

### 3.2 Join verification against BOTH ground-truth files

Every one of the 40 Tier-2 records was joined twice:

| Check | Result |
|---|---|
| Join to `eye_level_dataset.csv` on `(participant_id, eye)` | **40/40 OK, 0 failures** |
| Join to `participant_level_dataset.csv` on `participant_id` + `power_right`/`power_left` | **40/40 OK, 0 failures** |
| Value agreement between the two files (`sphere` vs `power_right`/`power_left`) | **0 mismatches, max abs diff 0.0** |
| Rows with missing required values (`participant_id, mode, eye, sphere, p_myopia, true_label`) | **0** |
| Duplicate `(participant_id, mode, eye)` keys | **0** |
| Exact duplicate rows | **0** |

### 3.3 Actual ↔ predicted correspondence

Each CSV row carries `participant_id` + `eye_side` (OD/OS) + `mode`, with `actual_sphere_d` and `predicted_sphere_d` on that **same participant-eye**. Verified by the two independent joins above; no cross-participant or cross-eye pairing exists.

### 3.4 Scope separation (no mixing)

| Evidence class | Used for clinical metrics? | Where it appears |
|---|---|---|
| **Tier-1 clinical deployment sessions** | yes (but **NOT FOUND = 0**) | §5 |
| **Tier-2 replayed dataset rows through the deployed pipeline** | reported **only** as Tier-2, explicitly non-clinical | §4, `tier2_*` files |
| **Browser / HTTP / Waitress software tests** | **never** as clinical participants | `deployment_test_summary.md` |
| **Cross-validation (Phase 3 outer test)** | **never** with deployment evidence | §6, quarantined |
| **Synthetic fixtures** (`P_BROWSER`, `P_UI`, `P8_BROWSER`, `sim`, `PID`) | **never** counted as participants | excluded |

### 3.5 Out-of-scope exclusion applied (frozen rule)

| Check | Result |
|---|---|
| Rule | records with `actual ≥ +0.50 D` **OR** `predicted ≥ +0.50 D` excluded from binary classification metrics |
| Records excluded | **0** |
| Actual sphere range in Tier-2 | **[−7.00, 0.00] D** |
| Predicted sphere range in Tier-2 | **[−4.183, −0.050] D** |
| Dataset rows ≥ +0.50 D | none observed in the Tier-2 join set; the dataset also contains no hyperopic cohort |

### 3.6 Ground-truth label verification

- Actual label is **recomputed per eye** from `sphere` under the frozen rule; the stored `true_label` in the source workbook was **not** trusted.
- **2 of 40 rows disagree** (participant **87, OD**, actual −0.50 D → frozen rule `myopia`, stored `true_label` = `normal`). Preserved as discrepancy **D-01** (§7), not silently corrected.
- Stored `label_cutoff` vs frozen prediction rule: **0/40 disagreements** (app label already follows −0.50 D).

---

## 4. Tier-2 metrics — replayed dataset rows through the deployed pipeline

**Not clinical validation.** Source: `model_prediction_regression_tests.xlsx` (sheet `predictions`) joined to `data\processed\eye_level_dataset.csv`. Positive class = **myopia (≤ −0.50 D)**.

| Mode | Participants | Eye-level records | OD | OS | TP | FP | TN | FN | Accuracy | Sensitivity | Specificity | Precision | F1 | MAE (D) | RMSE (D) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `both` | 10 | 20 | 10 | 10 | 11 | 1 | 8 | 0 | **0.9500** | **1.0000** | **0.8889** | 0.9167 | 0.9565 | **0.7738** | **1.1502** |
| `right_only` | 10 | 10 | 10 | 0 | 6 | 2 | 2 | 0 | **0.8000** | **1.0000** | 0.5000 | 0.7500 | 0.8571 | **1.1008** | **1.6229** |
| `left_only` | 10 | 10 | 0 | 10 | 5 | 3 | 2 | 0 | **0.7000** | **1.0000** | 0.4000 | 0.6250 | 0.7692 | **1.0808** | **1.4785** |

Class support: `both` 11 myopia / 9 normal; `right_only` 6 / 4; `left_only` 5 / 5.

**Interpretation limits (must be stated in the defense paper):** N = 10 participants / 20 eyes drawn from the development dataset, one prediction per eye per mode; single FP in `both` mode is participant **87 OS** (actual −0.35 D → normal, predicted −1.657 D → myopia). Specificity is computed on 9 or fewer normals and is therefore unstable — **no confidence interval is claimed**.

Full detail: `tier2_replayed_dataset_regression_records.csv` (40 rows) and `tier2_replayed_dataset_regression_metrics.json`.

---

## 5. Genuine clinical deployment-session metrics — NOT FOUND

Every field below is **NOT FOUND**. Nothing was substituted from training, cross-validation, browser or synthetic records.

| Field | Value |
|---|---|
| Participants clinically tested through the deployed app | **NOT FOUND (0 sessions recorded)** |
| Actual reference sphere (OD/OS) from live sessions | **NOT FOUND** |
| Deployed predicted sphere (OD/OS) paired with ground truth in-session | **NOT FOUND** |
| Confusion matrix / accuracy / sensitivity / specificity / precision / F1 / MAE / RMSE | **NOT FOUND** |
| OD/OS measurement counts from clinical sessions | **NOT FOUND** |

**Evidence searched:** `integrated_app\tests\*.md|json|log` (≈60 files), `integrated_app\tests\browser_artifacts\*`, `results\phase5_deployment\*`, `results\phase5_1_production_strategy\*`, root `*.md|json|xlsx`, `visionscreen_model_deployment.zip` (54 entries).

**Why NOT FOUND:** every HTTP/browser/Waitress artefact records predictions only. Payload identities are synthetic (`P_BROWSER`, `P8_BROWSER`, `P_UI`, `sim`, `PID`) or a replayed dataset row where the test driver never read or stored `sphere`/`diagnosis` beside the prediction. `phase7_browser_test_report.md` and `phase8_final_readiness.md` state explicitly that these are automated headless simulations and that human/manual acceptance remains outstanding.

---

## 6. Cross-validation reference — QUARANTINED

> ⚠️ **THIS SECTION IS NOT DEPLOYMENT TESTING AND IS NOT CLINICAL VALIDATION.** It is nested participant-grouped cross-validation output on the same 149-participant development dataset. **Never quote these numbers as deployment or clinical performance, and never mix them with §4 or §5.**

Source: `results\phase3_full_run1\predictions\outer_test_predictions_all.csv` — 4,074 rows, `split='outer_test'` only, **149 participants / 291 eye rows** (2,037 reg + 2,037 cls rows across 9 models).

**Pooled outer-test regression (MAE, D):** UV2 **0.6347**, UV1 0.6627, Random_Forest 0.6497, MLP 0.6979, Linear_Regression 0.7046, XGBoost 0.7653, Baseline_mean 1.6968.

**Classification using the frozen −0.50 D rule applied to regression outputs (UV2, n = 291 eye rows):** TP 183, FP 18, TN 83, FN 7 → accuracy 0.9141, sensitivity 0.9632, specificity 0.8218, precision 0.9104, F1 0.9361.

*Note:* the file's own `threshold` column (0.25) is a **probability** threshold for the separate `task='cls'` rows; it is not the −0.50 D sphere cutoff and was not used for the numbers above.

---

## 7. Historical discrepancies — PRESERVED, NOT RESOLVED

No conflicting record was edited, reconciled or explained away.

| ID | Discrepancy | Where |
|---|---|---|
| **D-01** | `true_label` in `model_prediction_regression_tests.xlsx` is assigned from a **participant-set** selection (`integrated_app\_audit_run.py` lines 68–70), not per eye. Participant **87 OD** (actual −0.50 D) is stored `normal`; frozen rule gives `myopia`. **2 of 40 rows** affected: `T2-014`, `T2-015`. | `model_prediction_regression_tests.xlsx` vs frozen rule |
| **D-02** | `eye_level_dataset.label` disagrees with the frozen −0.50 D rule on **21 of 291 eye rows / 12 participants** — all measured > −0.50 D (−0.25/−0.35) yet labelled `myopia`. Affected participants: 16, 49, 87(L), 248, 249, 263, 305, 311, 372, 379, 380, 390. | `data\processed\eye_level_dataset.csv` |
| **D-03** | `eye_level_dataset.diagnosis` disagrees with the frozen rule on **22 of 291** eye rows. | same |
| **D-04** | `data\raw\real_participants.csv`: `condition` is folder-derived — **11 of 119** `condition=myopia` participants have a recorded first-row sphere > −0.50 D; 0 of 43 `condition=Normal` are ≤ −0.50 D. Raw `condition` counts: myopia 256 / Normal 86 rows; eye: left 171 / right 171. | `data\raw\real_participants.csv` |
| **D-05** | Documentation drift: `README.md:42` states **311** raw rows (actual **342**); `README.md:43` states **300** processed rows (actual **329**); `README.md:44,132` and `PREPROCESSING.md:228` state **148** participants (actual **149** in `eye_level_dataset.csv`, matching Phase 2/3 reports); `README.md:90` states confusion **39/1/0** while `results\best_model_confusion_matrix.csv` holds **45/0/2/22** (n=69). | README / PREPROCESSING / results |
| **D-06** | Label counts differ by definition: `label` myopia 211 / normal 80 vs frozen cutoff myopia **190 / normal 101** on the same 291 rows; `data_summary.md` reports 190/101 "at −0.50 D" while its own `label` column yields 211/80. | `eye_level_dataset.csv`, `data\processed\data_summary.md` |

---

## 8. Reported-case search (−1.69 D / 97.5 %)

**Exact reproduction: NOT FOUND.** No record anywhere pairs *Actual Normal* with *predicted −1.69 D at 97.5 %*.

| Search | Result |
|---|---|
| Content scan for `-1.69…`, `97.5%`, `0.975…` across 3,900 text files | `-1.69` appears in 15 files — prior audit reports quoting the reported case, plus unrelated CV/data values; `97.5%` only inside `execution_manifest.json` / the two prior audit reports (i.e. the report of the case, not the case itself) |
| Closest **deployed-pipeline** record | `model_prediction_regression_tests.xlsx` row 14 — participant **87, OD, both mode: −1.684014 D, p_myopia 0.993**, true_label `normal` (frozen rule: actual −0.50 D → `myopia`) |
| Closest simulation | sheet `before_after_fix` — `perfect_normal_letter_counts` before-fix **−1.769686 D, p 0.986**; after-fix −0.611557 D, p 0.463 |
| Closest CV values | `outer_test_predictions_all.csv` — UV1 pid 204 OD −1.690044 (sphere_true −1.00); Linear_Regression pid 42 OS −1.687374 (sphere_true −2.00) — **CV rows, not deployment sessions** |

**No input payload was fabricated to force a match.**

---

## 9. Missing evidence

See `missing_evidence_register.md` (deliverable 4) for every NOT FOUND item, the directories/file types searched, the evidence that would be required, and the impact on the FYDP paper.

---

## 10. Execution manifest & integrity verification

### 10.1 Deliverables created (5 — no other file written)

| # | Path (relative to project root) | Purpose |
|---|---|---|
| 1 | `PHASE10_EXECUTION_EVIDENCE_REPORT.md` | this report |
| 2 | `tier2_replayed_dataset_regression_records.csv` | 40 verified Tier-2 paired records |
| 3 | `tier2_replayed_dataset_regression_metrics.json` | per-mode metrics + NOT FOUND clinical block |
| 4 | `missing_evidence_register.md` | NOT FOUND register |
| 5 | `deployment_test_summary.md` | software/deployment test inventory |

*Pre-approved alternate names `clinical_validation_records.csv` / `clinical_validation_metrics.json` were **not** used (renamed to the Tier-2 names per requirement 1). No target filename existed before creation — **no overwrite conflict**.

### 10.2 Integrity baseline

| Step | Result |
|---|---|
| Baseline captured before any write | **8,584 files** with `(size, mtime)` — stored at `C:\Users\User\AppData\Local\Temp\opencode\phase10_baseline.json` (outside the repository, so the baseline itself does not alter the project) |
| Target filename pre-check | all 5 names reported **clear** (no existing file) |
| Final comparison | see §10.4 — **only the 5 new deliverables differ** |

### 10.3 Test results re-verified during this audit

| Check | Result |
|---|---|
| Tier-2 source integrity (duplicates / missing) | **PASS** — 0 duplicates, 0 missing values, 40 rows |
| Join to `eye_level_dataset.csv` | **PASS** — 40/40 |
| Join to `participant_level_dataset.csv` | **PASS** — 40/40 |
| Cross-file actual-sphere agreement | **PASS** — 0 mismatches |
| Stored `label_cutoff` vs frozen rule | **PASS** — 0/40 disagreements |
| Stored `true_label` vs frozen per-eye rule | **FAIL (documented)** — 2/40 disagreements → D-01, preserved |
| Out-of-scope exclusion applied | **PASS** — 0 records excluded (range fully in scope) |
| Phase-10/OpenCode search | **NOT FOUND** (0 hits / 3,900 files / 54 zip entries) |
| Existing software test evidence | 157 test cases PASS, 1 FAIL (Phase 7 consecutive load, WinError 10054), 2,619 parity cell checks PASS |
| Model retrained / config changed / cutoff changed | **NO — none** |

### 10.4 Final integrity verification — **PASS**

Verified `2026-11-28T15:20:27Z` (full-tree re-scan, `.venv`/`__pycache__` excluded), report: `C:\Users\User\AppData\Local\Temp\opencode\phase10_integrity_final.json`.

| Check | Result |
|---|---|
| Baseline file count | **8,584** |
| Current file count | **8,589** (+5) |
| Added files | exactly the **5** deliverables — `unexpected_added: []` |
| Removed files | **[] (0)** |
| Modified existing files | **[] (0)** — every pre-existing file keeps its original size **and** mtime |
| Deliverables present | **5/5**, `missing_deliverables: []` |
| `tier2_replayed_dataset_regression_records.csv` parse | **40 rows** |
| `tier2_replayed_dataset_regression_metrics.json` parse | **OK** — `clinical_deployment_session_metrics.status = "NOT FOUND"`, `frozen_cutoff_d = -0.5`, modes `both/right_only/left_only`, `records_excluded_total = 0` |
| **`integrity_pass`** | **`true`** |
| Target filename pre-check before writing | all 5 names were **clear** — no overwrite occurred |
| Research artifacts, model artifacts, datasets, Phase 2–8 results, original HTML backup | **untouched (0 modifications)** |

### 10.5 Commands executed (read-only except deliverable writes)

1. Baseline snapshot → temp storage.
2. Filename/content/zip/git search → `phase10_search_log.json`.
3. Record extraction + double join + discrepancy audit → `phase10_records.json`.
4. Metrics computation (frozen rule, per mode) → deliverables 2 and 3.
5. Software-test evidence verification → `phase10_checks.json`.
6. Final integrity diff → deliverables written, verification output reported in `deployment_test_summary.md`.

**END OF PHASE 10 EXECUTION EVIDENCE REPORT**
