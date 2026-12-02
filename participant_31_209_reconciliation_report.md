# Participant 31 / 209 — Cross-Source Reconciliation Report

**Status:** complete (read-only investigation)
**Companion deliverable:** `participant_31_209_evidence_matrix.csv` (154 evidence rows: 81 for pid 31, 73 for pid 209)
**Investigation date:** 2026-11-28
**Workspace:** `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main`

---

## 1. Scope, rules and constraints applied

| Item | Applied |
|---|---|
| Mode | Read-only. No source, processed, result or Phase 2–10 artifact was created, modified, renamed or deleted. |
| Labels | Never changed, never invented. Values reported are transcribed from the artefact named in the row. |
| Cutoff | Frozen rule `MYOPIA_CUTOFF = -0.50 D` applied **as a read-only recomputation** (myopia ≤ −0.50 D; normal −0.50 < s < +0.50 D; ≥ +0.50 D out-of-scope). No cutoff, threshold, config or model was touched. |
| Cohort | The 149-participant / 291-eye PRIMARY modelling cohort was not altered. |
| Discrepancies | Preserved and reported, not silently resolved. Where the repository contains no evidence, the outcome is recorded as `NOT RESOLVED` rather than inferred. |
| Clinical claims | None. This report makes no diagnostic or deployment claim. |
| Target names | Pre-checked: neither `participant_31_209_reconciliation_report.md` nor `participant_31_209_evidence_matrix.csv` existed before this run. |

---

## 2. Artefacts consulted (with exact row references)

| # | Artefact | Path | pid 31 | pid 209 |
|---|---|---|---|---|
| 1 | Raw measurement CSV (left/right) | `data/raw/real_participant/myopia/p(31)_{left,right}_myopia.csv`, `p(209)_{left,right}_myopia.csv` | 2 files, 772 B each | 2 files, 775 B each |
| 2 | `label.xlsx` | `data/raw/label.xlsx`, sheet *Form Responses 1* | row 83 (ts `2026-07-31 14:39:53.972`) | **absent** |
| 3 | `Blank Quiz (Responses).xlsx` | `data/raw/Blank Quiz (Responses).xlsx`, sheet *Form Responses 1* | row 83 (same timestamp) | row 120 (ts `2026-11-14 13:52:54.211`) |
| 4 | Labelled raw aggregate | `data/raw/real_participants.csv` (342 rows / 156 ids) | present (2 rows) | **absent** |
| 5 | Labelled processed aggregate | `data/real_participants_processed.csv` (329 rows / 156 ids) | present | **absent** |
| 6 | Prediction input | `data/prediction_dataset.csv` (244 rows / 114 ids) | absent (by design) | present (2 rows, `sphere` blank) |
| 7 | Eye-level dataset | `data/processed/eye_level_dataset.csv` (291 rows / 149 ids) | 2 rows | 2 rows |
| 8 | Participant-level dataset | `data/processed/participant_level_dataset.csv` | 1 row, `status=included` | 1 row, `status=included` |
| 9 | Reconciliation workbook | `results/tables/dataset_reconciliation.xlsx`, `participant_level` | 1 row | 1 row |
| 10 | Duplicate classification | `results/tables/_tmp_dup_file_classes.csv` (1241 rows) | classification row | classification row |
| 11 | File inventory | `data/processed/file_inventory.csv` | 2 rows | 2 rows |
| 12 | Build QC report | `results/build_qc_report.csv` (586 rows) | 2 rows | 2 rows |
| 13 | Label cross-source diff | `data/processed/label_xlsx_diff.csv` (624 rows) | **no row** | 1 row (`row_presence`) |
| 14 | Missing-data report | `data/processed/missing_data_report.csv` (1348 rows) | **no row** | 1 row (`label_xlsx_diff`, `action=audit_only`) |
| 15 | Exclusion / re-collection lists | `results/tables/excluded_records_with_reasons.xlsx`, `recollection_list.csv`, `out_of_scope_excluded.csv` | not listed | not listed |
| 16 | Model audit (context only) | `results/model_audit/participant_error_analysis.xlsx` | CV participant | CV + holdout participant |

All values in the companion CSV are read from these artefacts by script (no hand-transcription).

---

## 3. Flag provenance — what the repository actually records

The investigation does **not** assume why the two participants were flagged; it reports only what the files contain.

### 3.1 Shared flag: byte-identical left/right measurement files

| pid | content MD5 (both eyes) | measurement MD5 (both eyes) | cross-ID sharing |
|---|---|---|---|
| 31 | `ce8615ff768918689d6c0725c22fb7d5` | `b6dada8f8e932987c0589b78fab15def` | none (`ids_sharing_content=0`, `measurement_cluster_size=0`) |
| 209 | `55545c5c705d665dc24b43d8cd552f48` | `af42c5d9aed4105ff6ed2b9880ed596b` | none (`ids_sharing_content=0`, `measurement_cluster_size=0`) |

`results/tables/_tmp_dup_file_classes.csv` classifies both as
**`a_same_participant_left_right_identical`**. The content is unique to the participant — no other participant ID shares it — so this is **not** a cross-ID copy/ownership problem (unlike the 610 `b_cross_id_same_folder` rows excluded from PRIMARY).

Consequence in the processed data: the `left` and `right` rows of `eye_level_dataset.csv` are **identical in all 41 measurement feature columns** while carrying **different** sphere values.

### 3.2 pid 209 only: absent from `label.xlsx`

* `label_xlsx_diff.csv`: `field=row_presence`, `blank_quiz="present dx=myopia OD=-3.25 OS=-3.2"`, `label_xlsx="absent"`, `note="ID only in Blank Quiz"`.
* `missing_data_report.csv`: same finding, `action=audit_only`.
* `build_qc_report.csv`: `outcome=unlabeled`, `reason=no_label_row`, `age_present=False`, `sphere_present=False`, `newer_than_processed=True`.

### 3.3 Prevalence check (so neither flag is overstated)

| Condition | Repository-wide count | pid 31 | pid 209 |
|---|---|---|---|
| files classified `a_same_participant_left_right_identical` | 358 file rows / **175 participants** | yes | yes |
| class-a **and** OD ≠ OS (per-eye labels differ) | **21 participants** | yes (−1.5 / −1.75) | yes (−3.25 / −3.2) |
| …of which members of the 149-pid PRIMARY cohort | **3 participants: 31, 201, 209** | yes | yes |
| rows with `reason=no_label_row` | 244 rows / **114 participants** | no | yes |
| ids present only in Blank Quiz (absent from `label.xlsx`) | **311 participants** | no | yes |
| listed in excluded / recollection / out-of-scope lists | 0 rows for either id | no | no |

**Provenance limitation (recorded, not resolved):** no artefact in the repository names participants 31 and 209 together as a flagged pair. The flags substantiated above are (a) identical left/right measurement content for both, and (b) the `label.xlsx` absence additionally for 209. Whether an earlier session selected these two as exemplars cannot be determined from repository evidence.

---

## 4. Participant 31 — cross-source comparison

### 4.1 Values by source

| Source | OD (right) | OS (left) | Age | Gender | Diagnosis | Notes |
|---|---|---|---|---|---|---|
| Raw CSV `p(31)_*_myopia.csv` | *(blank)* | *(blank)* | *(blank)* | *(blank)* | — | identity/clinical columns blank in **all 958** raw files; left/right byte-identical |
| `label.xlsx` row 83 | −1.5 | −1.75 | 24 | Male | Myopia (Nearsightedness) | DIU ID `0242310005101085`, test date 2026-07-27 |
| `Blank Quiz (Responses).xlsx` row 83 | −1.5 | −1.75 | 24 | Male | Myopia (Nearsightedness) | identical to `label.xlsx` in every field |
| `data/raw/real_participants.csv` | −1.5 | −1.75 | 24 | Male | `condition=myopia` | 2 rows (left/right) |
| `data/real_participants_processed.csv` | −1.5 | −1.75 | 24 | Male | — | present |
| `data/prediction_dataset.csv` | — | — | — | — | — | **absent**, which is correct: this file is the unlabelled 114-id prediction cohort |
| `eye_level_dataset.csv` | −1.5 (`right`) | −1.75 (`left`) | 24 | Male | `myopia` / `myopia` | `is_duplicate_content=0` |
| `participant_level_dataset.csv` | `power_right=-1.5` | `power_left=-1.75` | 24 | Male | `diagnosis=myopia` | `eyes_included=2`, `status=included` |
| `dataset_reconciliation.xlsx` | — | — | — | — | — | `excel_rows=1`, `raw_files=2`, `primary_eyes=2`, `file_dispositions=included_primary`, `any_review_required=False` |
| `build_qc_report.csv` | — | — | — | — | — | `outcome=labeled`, `reason` empty, `age_present=True`, `sphere_present=True`, `newer_than_processed=False` |

### 4.2 Frozen-cutoff recomputation (read-only)

| Eye | Sphere | Rule ≤ −0.50 D | Historical diagnosis | Agreement |
|---|---|---|---|---|
| right (OD) | −1.50 D | myopia | Myopia (Nearsightedness) | consistent |
| left (OS) | −1.75 D | myopia | Myopia (Nearsightedness) | consistent |

### 4.3 What agrees and what does not

* **Agrees:** `label.xlsx` ≡ `Blank Quiz` ≡ `real_participants(.processed).csv` ≡ `eye_level` ≡ `participant_level` ≡ frozen-cutoff class, for both eyes and for age/gender. There is **no label disagreement anywhere** for pid 31.
* **Does not hold:** the two eye rows are indistinguishable from a measurement standpoint — 0 of 41 measurement feature columns differ between `left` and `right`, because the two raw files are byte-identical. The 0.25 D OD/OS difference therefore has **no supporting distinct measurement** in the repository.

### 4.4 Determination — pid 31

| Dimension | Outcome flag | Basis |
|---|---|---|
| Label consistency across sources | **CONSISTENT** | 5 independent artefacts carry identical OD/OS/age/gender/diagnosis |
| Cutoff classification vs historical diagnosis | **CONSISTENT** (read-only recomputation) | both eyes myopia, dx myopia |
| Disposition in dataset audits | **CONSISTENT — included** | `included_primary`, `any_review_required=False`, not on any exclusion/re-collection list |
| Per-eye label support (distinct measurements) | **UNSUPPORTED** | left/right files byte-identical; 0/41 feature columns differ |
| Overall | **NOT RESOLVED (per-eye)** | resolution requires the original separate left/right recordings, which are not in the repository |

---

## 5. Participant 209 — cross-source comparison

### 5.1 Values by source

| Source | OD (right) | OS (left) | Age | Gender | Diagnosis | Notes |
|---|---|---|---|---|---|---|
| Raw CSV `p(209)_*_myopia.csv` | *(blank)* | *(blank)* | *(blank)* | *(blank)* | — | left/right byte-identical |
| `label.xlsx` | **absent** | **absent** | — | — | — | flagged: `ID only in Blank Quiz`, `action=audit_only` |
| `Blank Quiz (Responses).xlsx` row 120 | −3.25 | −3.2 | 23 | Female | Myopia (Nearsightedness) | test date 2026-11-14, DIU ID blank |
| `data/raw/real_participants.csv` | **absent** | **absent** | — | — | — | not in the 156-id labelled aggregate |
| `data/real_participants_processed.csv` | **absent** | **absent** | — | — | — | same |
| `data/prediction_dataset.csv` | blank | blank | blank | blank | — | present (2 rows), `measurement_ready=True`, `fully_model_ready=False` |
| `eye_level_dataset.csv` | −3.25 (`right`) | −3.2 (`left`) | 23 | Female | `myopia` / `myopia` | `is_duplicate_content=0`; label sourced from Blank Quiz |
| `participant_level_dataset.csv` | `power_right=-3.25` | `power_left=-3.2` | 23 | Female | `diagnosis=myopia` | `eyes_included=2`, `status=included` |
| `dataset_reconciliation.xlsx` | — | — | — | — | — | `excel_rows=1`, `raw_files=2`, `primary_eyes=2`, `file_dispositions=included_primary`, `any_review_required=False` |
| `build_qc_report.csv` | — | — | — | — | — | `outcome=unlabeled`, `reason=no_label_row`, `age_present=False`, `sphere_present=False`, `newer_than_processed=True` |

Documented pipeline rule (`data/processed/data_summary.md`): *"diagnosis from Blank Quiz (Responses).xlsx only; label.xlsx audit-only."* — i.e. the modelling label source for 209 **is** the artefact that contains it.

### 5.2 Frozen-cutoff recomputation (read-only)

| Eye | Sphere | Rule ≤ −0.50 D | Historical diagnosis | Agreement |
|---|---|---|---|---|
| right (OD) | −3.25 D | myopia | Myopia (Nearsightedness) | consistent |
| left (OS) | −3.20 D | myopia | Myopia (Nearsightedness) | consistent |

### 5.3 What agrees and what does not

* **Agrees:** `Blank Quiz` ≡ `eye_level` ≡ `participant_level` ≡ frozen-cutoff class for both eyes, and age/gender (23 / Female) match between Blank Quiz and the processed datasets.
* **Does not agree (preserved):** the participant is simultaneously
  * **labelled** in `eye_level_dataset.csv` / `participant_level_dataset.csv` (`status=included`, PRIMARY cohort), and
  * **unlabelled** in `build_qc_report.csv` / `data/prediction_dataset.csv` (`sphere` blank, `fully_model_ready=False`), and
  * **absent** from `label.xlsx`, `data/raw/real_participants.csv` and `data/real_participants_processed.csv`.

  This is the same underlying fact recorded three ways — the row exists only in Blank Quiz — but the artefacts do not agree on the participant's role. Nothing in the repository authorises closing this gap, so it is reported, not resolved.
* **Does not hold:** as for pid 31, the two eye rows are identical in all 41 measurement features while carrying different sphere values (−3.25 vs −3.2).

### 5.4 Determination — pid 209

| Dimension | Outcome flag | Basis |
|---|---|---|
| Label consistency (Blank Quiz ↔ processed datasets ↔ cutoff) | **CONSISTENT** | OD/OS/age/gender/diagnosis agree across Blank Quiz, `eye_level`, `participant_level`; both eyes myopia by the frozen rule |
| `label.xlsx` row | **NOT RESOLVED** | row absent; recorded as `audit_only`; a row cannot be reconstructed from repository evidence |
| Cohort-role consistency (labelled vs prediction input) | **NOT RESOLVED** | present in PRIMARY labelled cohort **and** in the unlabelled prediction input with blank `sphere` |
| Disposition in dataset audits | **CONSISTENT — included** | `included_primary`, `any_review_required=False`, not on any exclusion/re-collection list |
| Per-eye label support (distinct measurements) | **UNSUPPORTED** | left/right files byte-identical; 0/41 feature columns differ |
| Overall | **NOT RESOLVED (label.xlsx absence + per-eye support)** | modelling label itself is consistent and cutoff-consistent |

---

## 6. Determination summary

| pid | Label-source consistency | Cutoff vs historical dx | Per-eye measurement support | Dataset disposition | Overall outcome |
|---|---|---|---|---|---|
| 31 | consistent (5 artefacts) | consistent (−1.50 / −1.75 D → myopia) | **unsupported** (L/R byte-identical) | included_primary, no review | **NOT RESOLVED — per-eye evidence missing** |
| 209 | consistent within Blank Quiz lineage | consistent (−3.25 / −3.20 D → myopia) | **unsupported** (L/R byte-identical) | included_primary, no review | **NOT RESOLVED — `label.xlsx` row missing + per-eye evidence missing** |

Neither participant is on `recollection_list.csv`, `excluded_records_with_reasons.xlsx` or `out_of_scope_excluded.csv`; both remain `status=included` in the processed datasets. **No disposition was changed by this investigation.**

---

## 7. Missing-evidence register (these two participants)

| ID | Missing evidence | Participants | Consequence | Status |
|---|---|---|---|---|
| M-31-01 | Distinct left- and right-eye measurement recordings | 31 | The 0.25 D OD/OS difference cannot be tied to different measurements | NOT FOUND |
| M-31-02 | Any second/independent record for this participant (no clinical or deployment record exists anywhere in the repository — see `missing_evidence_register.md`) | 31 | Only form transcription available | NOT FOUND |
| M-209-01 | `label.xlsx` row for id 209 | 209 | Cross-source row-presence discrepancy remains open (`action=audit_only`) | NOT FOUND |
| M-209-02 | `sphere` / `age` / `gender` in the raw measurement CSVs and in `prediction_dataset.csv` | 209 | Prediction input carries no reference value | NOT FOUND (blank) |
| M-209-03 | Distinct left- and right-eye measurement recordings | 209 | 0.05 D OD/OS difference unsupported by measurements | NOT FOUND |
| M-BOTH-01 | Original signed examination forms / source-of-truth beyond the two Excel transcriptions | 31, 209 | Transcription cannot be independently verified | NOT FOUND |

---

## 8. What was deliberately *not* done

* No retraining, no threshold/cutoff/config/architecture change; `MYOPIA_CUTOFF = -0.50 D` used only as a read-only comparison rule.
* No raw CSV, Excel workbook, processed dataset, Phase 2–10 result or Phase 10 deliverable was written, renamed or deleted.
* No label was altered, no missing value invented, no `label.xlsx` row fabricated for 209, no clinical or deployment claim made.
* Historical discrepancies (Section 5.3) are preserved verbatim rather than reconciled by assumption.
* The 149-participant / 291-eye modelling cohort is unchanged.

---

## 9. How to read `participant_31_209_evidence_matrix.csv`

154 rows, one observation per `participant_id × eye × source artefact × field`.

| Column | Meaning |
|---|---|
| `participant_id`, `eye` | `both` where the artefact holds one row per participant |
| `source_artifact`, `source_path`, `row_ref` | artefact identity, file path, and the row/timestamp used (provenance) |
| `field`, `observed_value` | field read and its verbatim value (`""` = blank in source) |
| `eye_level_reference` | the corresponding `eye_level_dataset.csv` value used as comparison baseline |
| `match_status` | `match` (27) · `mismatch` (0) · `missing` (5) · `blank` (2) · `blank_by_design` (20) · `flag` (6) · `disposition` (34) · `identical_feature_rows` (2) · `identical` (4) · `not_listed` (6) · `no_flag` (2) · `reference` (16) · `measurement` (12) · `metadata` (9) · `hash` (4) · `not_applicable` (2) · `present` (3) |
| `flag` | the repository-recorded flag text, empty when none |
| `evidence_status` | `present` / `missing` / `not_applicable` / `derived_from_present_evidence` |
| `note` | interpretation or prevalence context |

The two `frozen_cutoff_rule` rows per participant/eye are the **only** derived rows (`evidence_status=derived_from_present_evidence`); every other row is a verbatim read.
