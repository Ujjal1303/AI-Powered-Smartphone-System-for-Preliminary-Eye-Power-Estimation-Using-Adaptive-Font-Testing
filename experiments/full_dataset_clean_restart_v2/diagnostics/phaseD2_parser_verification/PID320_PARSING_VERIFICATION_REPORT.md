# PID 320 OD Parsing Verification Report (Phase D.2)

- Generated: 2026-11-29T01:21:44
- Read-only investigation. No files modified, no training, no predictions, no figures.

## 1. Original source
- File: `data/raw/real_participant/Normal/p(320)_right_normal.csv`
- SHA-256: `b3d887e1f003193a2ee5b49b1f7043ed93f1a1a325f667e30a172cd8afb563b8`
- Raw CSV header includes `sphere_od,sphere_os`; inspected data row has these fields empty/NaN. Pipelines use label parsing, not raw sphere_od/os columns.
- Inventory token: `sphere_raw="nomal"`, PID 320, right, Normal folder, diagnosis normal.

## 2. Historical parsing comparison
| Pipeline | ZERO_TEXT/parse rule | "nomal" result | PID 320 OD |
|---|---|---|---|
| Phase 3 / build_dataset.py (current src) | contains nomal,normal,no,nil,plano,none,zero,0,... | matched as zero_text -> 0.0 D | sphere 0.0, power_parse_action zero_text, label normal |
| Full Dataset V1 / temp pfd_build.py | contains normal,nil,nill,no,none,-,plano,plan,0,0.00 (missing nomal) | not in ZERO_TEXT; regex rejects alphabetic -> unparseable | sphere_parsed NaN, sphere_parse_action unparseable, supervised eligible False |
| Phase D clean restart | inherited V1 behavior (missing nomal) | unparseable | excluded from 941/933; missing from OOF |

- Phase 3/build_dataset.py includes `nomal` in ZERO_TEXT and maps to 0.0 `zero_text`.
- V1 temp builder `pfd_build.py` omitted `nomal`; regex rejected alphabetic content as unparseable. Phase D inherited V1 inventory behavior, causing 290/291 OOF coverage.

## 3. Comparable records in 958-file inventory
- Text-like sphere_raw token groups: 5

| token | parsed | action | diagnosis | folder | count |
|---|---:|---|---|---|---:|
| - o.75 | 75.0 | parsed_extract | myopia | myopia | 1 |
| Normal | 0.0 | zero_text | normal | Normal | 356 |
| Normal | 0.0 | zero_text | normal | myopia | 46 |
| normal | 0.0 | zero_text | normal | Normal | 15 |
| normal | 0.0 | zero_text | normal | myopia | 2 |

- `nomal` appears once in 958 files: PID 320 right, Normal folder, diagnosis normal; V1/D parse action unparseable.
- No `nornal/nomral/n0rmal` variants found. `normal/Normal` tokens (419) are mapped as 0.0 zero_text.

## 4. Scientific determination
- **Classification: B — Partially supported.**
- Supporting evidence: plausible misspelling of normal; Normal folder/diagnosis; Phase 3/build_dataset convention maps to 0.0 D; consistent with normal/Normal token handling.
- Limitations: exact 0.0 D not independently verified by raw measurement fields in inspected CSV; single occurrence; convention != measured refraction.

## 5. Consequences
- **If explicitly approved as supported (not default):** 942 reg / 934 cls; fold 5 test gains 1 record; requires versioned correction/retraining for affected fold 5 predictions, aggregate metrics, final full-data fit, manifests/reports. No silent fabrication.
- **Default/B-C:** keep unassigned; qualify Phase D/D.1 as 290/291 canonical OOF due documented parse-rule discrepancy; block scientific figure generation until resolved/qualified with explicit approval.

## 6. Deliverables
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\experiments\full_dataset_clean_restart_v2\diagnostics\phaseD2_parser_verification\PID320_PARSING_VERIFICATION_REPORT.md`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\experiments\full_dataset_clean_restart_v2\diagnostics\phaseD2_parser_verification\comparable_raw_text_values.csv`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\experiments\full_dataset_clean_restart_v2\diagnostics\phaseD2_parser_verification\parser_rule_comparison.csv`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\experiments\full_dataset_clean_restart_v2\diagnostics\phaseD2_parser_verification\recommended_population_correction.json`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\experiments\full_dataset_clean_restart_v2\diagnostics\phaseD2_parser_verification\phaseD2_integrity_report.json`
