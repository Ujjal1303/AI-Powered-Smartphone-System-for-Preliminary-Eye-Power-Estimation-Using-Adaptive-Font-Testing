# Phase D OOF Reconciliation Report

- Generated: 2026-11-29T01:13:54
- Read-only audit. No retraining, no prediction modification, no Phase 3/PRIMARY/HTML changes.

## Result
- Expected test records: **291**
- Actual unique OOF test records: **290**
- Missing: **1**

## Missing record
- participant_id=320, eye=right, fold=5
- Phase 3 source: Normal/p(320)_right_normal.csv, Phase 3 sphere=0.0
- Inventory sphere_raw=nomal, parse_action=unparseable, reg_eligible=False, cls_eligible=False
- Reason: Excluded from supervised populations because sphere_raw="nomal" was unparseable (sphere_parse_action=unparseable, sphere_parsed=NaN) in clean restart inventory/protocol manifest; therefore not regression/classification eligible and no OOF supervised prediction generated. Phase 3 had same raw value but parse_action zero_text->0.0 in its fold assignment, indicating parse-rule discrepancy across pipelines.

## Other 290 records
- Correctly mapped to Phase 3 fold: **1** (fold mismatches=0)
- Duplicate prediction rows: **0**
- Regression/classification key sets identical: **True**

## Impact
- The missing record is a single ineligible supervised test record (unparseable sphere in clean-restart parsing). It does **not** indicate leakage or wrong-eye mapping in the other 290 records.
- Phase D metrics are computed on 290/291 expected canonical test records for this fold; fold 5 has 56 instead of 57. Results require qualification before scientific figure generation/publication claims. A targeted correction (deterministic parse-rule reconciliation and single-record prediction generation, if approved) may be needed.
