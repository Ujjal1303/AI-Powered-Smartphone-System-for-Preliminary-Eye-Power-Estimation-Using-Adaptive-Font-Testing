# Final V4 Verification Report

## Verdict: **PASS**

- Directory: `results/phase3_run1/confirmation_reg_fold1_v4/`
- Scope: regression outer fold 1 only (233 train / 58 test eyes), seed 42, cutoff -0.50 D
- Exit code: 0
- Predictions rows: 406 (expected 406)
- Participant overlap: [] (no overlap=True)
- All artifacts exist+nonzero: True
- All fresh-process loads: True
- All prediction diffs <= 1e-8 (aligned by participant_id+eye): True
- Required files reopen: True

## Per-model fresh-process verification
| Model | joblib | size | keras | fresh exit | n | max abs diff | <=1e-8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline_mean | True | 43093 | - | 0 | 58 | 4.440892098500626e-16 | True |
| Linear_Regression | True | 43397 | - | 0 | 58 | 4.440892098500626e-16 | True |
| Random_Forest | True | 2739685 | - | 0 | 58 | 4.440892098500626e-16 | True |
| XGBoost | True | 594597 | - | 0 | 58 | 4.440892098500626e-16 | True |
| MLP | True | 43034 | True | 0 | 58 | 4.440892098500626e-16 | True |
| UV1 | True | 21304289 | - | 0 | 58 | 8.881784197001252e-16 | True |
| UV2 | True | 8075814 | - | 0 | 58 | 4.440892098500626e-16 | True |

## Required files
- fold1_predictions.csv, fold1_metrics.json, selected_uv2_config.json, checkpoint_manifest.json, final_v4_execution_manifest.json, final_v4_artifact_verification.xlsx, final_v4_verification_report.md

## Restrictions honored
- No retraining/tuning/other folds/full Phase 3.
- No original dataset/model/architecture/cutoff changes.
- V1-V3 and prior diagnostics untouched; historical manifests not overwritten.