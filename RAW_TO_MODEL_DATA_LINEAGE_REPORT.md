# Raw-to-Model Data Lineage Report

- Generated: 2026-11-28T23:42:40
- Scope: read-only audit; no retraining, no threshold/cutoff change, no dataset/model/HTML/deployment changes, no records added to modelling datasets.
- Frozen constraints preserved: `MYOPIA_CUTOFF = -0.50 D`; Phase 1–15 artifacts preserved; D-01…D-06 discrepancies preserved; no clinical-validation claims (genuine prospective clinical sessions NOT FOUND; clinical validation NOT COMPLETED); exact −1.69 D / 97.5% case NOT FOUND.

## 1. Raw Source Confirmation

| Source | Count |
|---|---:|
| `data/raw/real_participant/myopia/*.csv` | 566 |
| `data/raw/real_participant/Normal/*.csv` | 392 |
| **Total raw CSV files audited** | **958** |
| `raw_file_disposition_inventory.csv` rows | 958 |

All 958 raw files were inventoried one-row-per-file with filename, parsed participant ID/eye, SHA-256, 46-col measurement MD5, clinical reference sphere/diagnosis fields, processed match, final modelling status, and documented disposition basis.

## 2. Why 958 Raw Files Became 291 PRIMARY Eye-Level Records

PRIMARY contains 291 eye-level records from 149 participants. The reduction is explained by documented disposition/evidence, not by adding recoverable records to modelling:

| Primary disposition | Count | Meaning |
|---|---:|---|
| `AMBIGUOUS_DUPLICATE_QUARANTINE` | 514 | Not included in PRIMARY; see disposition basis in inventory. |
| `INCLUDED_IN_PRIMARY` | 291 | Included in frozen PRIMARY dataset. |
| `MISSING_OR_CONFLICTING_DIAGNOSIS` | 60 | Not included in PRIMARY; see disposition basis in inventory. |
| `EYE_ASSIGNMENT_CONFLICT` | 48 | Not included in PRIMARY; see disposition basis in inventory. |
| `OTHER_DOCUMENTED_REASON` | 24 | Not included in PRIMARY; see disposition basis in inventory. |
| `OUT_OF_SCOPE_REFRACTION` | 8 | Not included in PRIMARY; see disposition basis in inventory. |
| `CONFIRMED_DUPLICATE` | 8 | Not included in PRIMARY; see disposition basis in inventory. |
| `MISSING_REFERENCE_SPHERE` | 4 | Not included in PRIMARY; see disposition basis in inventory. |
| `MISSING_OR_INVALID_PARTICIPANT_ID` | 1 | Not included in PRIMARY; see disposition basis in inventory. |

Key reconciliation:
- INCLUDED_IN_PRIMARY: 291 files/eye records match frozen PRIMARY (291 eyes, 149 participants).
- AMBIGUOUS_DUPLICATE_QUARANTINE: 514 files have ambiguous ownership/duplicate identity or SENSITIVITY_B-only review-required status; excluded from PRIMARY.
- MISSING_OR_CONFLICTING_DIAGNOSIS: 60 files have conflicting folder/identity/diagnosis context.
- EYE_ASSIGNMENT_CONFLICT: 48 files have same ID+eye conflicting measurement content.
- OTHER_DOCUMENTED_REASON: 24 files excluded by documented processed-audit reasons.
- OUT_OF_SCOPE_REFRACTION / MISSING_REFERENCE_SPHERE / MISSING_OR_INVALID_PARTICIPANT_ID / CONFIRMED_DUPLICATE: 21 files.

## 3. Workbook/Label Reconciliation (477 rows / 471 IDs vs 958 raw files)

Existing processed evidence (`results/tables/dataset_reconciliation.xlsx`, `complete_file_inventory.xlsx`) reconciles `Blank Quiz (Responses).xlsx`/label context: 477 Excel rows, 471 unique participant IDs, against 958 raw CSV files. The 958 raw files include many files not safely mappable to PRIMARY due to duplicates/quarantine/conflicts/missing reference/identity issues. The inventory preserves this mapping at file level: every raw file is either matched to processed datasets or explicitly marked `NOT_MATCHED_TO_PROCESSED_DATASETS` with disposition basis.

## 4. Dataset Lineage

| Dataset | Files in inventory | Eye rows | Participants | Notes |
|---|---:|---:|---:|---|
| PRIMARY | 291 | 291 | 149 |  |
| SENSITIVITY | 745 | 745 | 377 |  |
| SENSITIVITY_B | 355 | 355 | 181 |  |
| MAX_VALID_INDEPENDENT_recommended | N/A | 291 | 149 | Conservative: PRIMARY rows with can_safely_include_in_primary=yes per existing reconciliation; equals PRIMARY in this audit |

- PRIMARY: frozen 149 participants / 291 eyes; both eyes of a participant remain in same validation group (frozen cohort constraint).
- SENSITIVITY: 377 participants / 745 eyes; includes quarantined/ambiguous content-cluster records per existing processed design.
- SENSITIVITY_B: 181 participants / 355 eyes; includes SENSITIVITY_B-only records.
- MAX_VALID_INDEPENDENT_recommended: conservative and equals PRIMARY (291/149) in this audit; no ambiguous/quarantined/conflict/uncertain-identity records added.

## 5. Potentially Recoverable Records

`potentially_recoverable_records.csv` contains 113 candidate rows where recovery *might* be possible only after authoritative verification. **No records were added to modelling datasets.** Candidates are limited to missing reference sphere, missing/invalid participant ID, conflicting diagnosis/identity, or eye-assignment conflict; ambiguous duplicates were not treated as recoverable without provenance.

## 6. Evidence Gaps / Non-Claims

- Genuine prospective clinical sessions NOT FOUND; clinical validation NOT COMPLETED.
- Exact −1.69 D / 97.5% case NOT FOUND.
- Participant 31/209 original per-eye provenance remains as previously documented (not altered).
- No retraining, no threshold/cutoff changes, no dataset/model changes performed.

## 7. Deliverables

- `RAW_TO_MODEL_DATA_LINEAGE_REPORT.md` — MISSING
- `raw_file_disposition_inventory.csv` — present
- `participant_eye_data_lineage.csv` — present
- `potentially_recoverable_records.csv` — present
- `data_utilization_summary.json` — present
