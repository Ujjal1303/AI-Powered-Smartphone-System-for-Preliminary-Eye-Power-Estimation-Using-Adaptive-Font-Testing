# PHASE14 Figure Provenance Audit

- Generated (UTC): 2026-11-28T17:13:51Z
- Scope: Read-only audit of figures/charts/diagrams/tables/plotting artifacts. No files modified except creation of 5 Phase 14 deliverables.
- Integrity baseline: `C:\Users\User\AppData\Local\Temp\opencode\phase14_baseline.json` (2233 files, SHA-256, excludes .venv/browser_artifacts/.git/__pycache__).
- Authoritative statistical reference: Phase 13 frozen OOF recalculation (`PHASE13_STATISTICAL_AUDIT_REPORT.md`, `recalculated_regression_metrics.csv`, `recalculated_classification_metrics.csv`, `uv1_uv2_statistical_comparison.csv`; source `results/phase3_full_run1/predictions/outer_test_predictions_all.csv`, -0.50D cutoff, myopia positive).

## 1. Inventory Summary

- **Figure files found (PNG/JPG/JPEG/SVG/PDF figure candidates):** 206
- **Unique scientific figure entities:** 139 (PDF+PNG same basename treated as format variants of same entity)
- **XLSX tables found:** 47
- **Plotting scripts found:** 9
- **HTML artifacts found:** 4 (no scientific Mermaid/chart content detected)
- **Mermaid diagrams:** 0 (`.mmd` or Mermaid blocks in md/html) — NOT FOUND
- **PPTX/DOCX:** 0 — NOT FOUND
- **'76 figures' reference:** NOT FOUND in repo text/code search.

## 2. Entity Classification (unique figure entities)

| Classification | Count |
|---|---:|
| APPROVED | 0 |
| APPROVED_WITH_CAPTION_CORRECTION | 28 |
| APPROVED_WITH_DATA_CORRECTION | 0 |
| NEEDS_REGENERATION | 38 |
| DUPLICATE | 0 |
| NOT_SUITABLE_FOR_FINAL_PAPER | 71 |
| SOURCE_NOT_VERIFIED | 2 |

## 3. Key Findings

### Authoritative / traceable
- Phase 3 full-run figure set (`results/phase3_full_run1/figures/01-18`, 19 entities, PNG+PDF) is traceable to frozen Phase 3 OOF predictions/tables and generator `results/phase3_full_run1/_figures.py`. Phase 13 confirms underlying reg/cls/paired metrics match frozen OOF recalculation. Classified **APPROVED_WITH_CAPTION_CORRECTION** (captions need explicit n/units/OFF/aggregation/cutoff labeling; figure index has minor R² encoding artifact).
- Phase 4/4.1 audit tables and Phase 3 tables are traceable to frozen OOF; suitable for supporting appendix with caption/caveat corrections.

### Major discrepancies / risks
- **Historical legacy figures (`figures/`, 72 files, 71 entities):** generated from pre-Phase 3/UV v2 dev scripts (`generate_full_report.py`, `visualise_results.py`, `train_models.py`, `run_uv_v2.py`). Split/cutoff/holdout context not verified against frozen -0.50D Phase 3 OOF; may reflect -0.25D or old holdout era. Classified NOT_SUITABLE_FOR_FINAL_PAPER unless regenerated and verified.
- **PRIMARY/v3 figures (`results/figures/primary_*`, 38 entities):** from `train_models_v3.py` historical pipeline. Phase 12/13 established R3 PRIMARY CV rows are not reproducible without retraining and primary holdout was overlapping/non-independent in historical context. Diagnostic/model figures classified NEEDS_REGENERATION; dataset/EDA/duplicate figures (01-08,22) APPROVED_WITH_CAPTION_CORRECTION after count/cutoff verification.
- **Phase 5 model selection prose metric discrepancy:** Phase 13 D13-02/03/10 found Phase 5 prose values inconsistent with frozen OOF (e.g., UV2 MAE 0.6114±0.0835 cited vs verified 0.634819±0.050005 fold-mean). Deployment figures/tables must not be used as CV performance evidence without correction.
- **Cutoff confusion:** historical -0.25D vs frozen -0.50D must be labeled; no legacy figure may be presented as -0.50D final result without regeneration.
- **Aggregation confusion:** fold-mean±SD vs pooled OOF must not be mixed. Phase 3 figures 09/10/15/16/18 use fold/participant-bootstrap/foldwise as designed; captions must state aggregation.
- **No genuine clinical validation:** any clinical validation claim is unsupported (Phase 10/13). No deployment regression test figure may be presented as clinical validation.
- **76 figures claim:** not found in repository documentation; actual unique figure entities = 139 (206 files including format variants).

## 4. Reproducibility/Traceability Gaps

- Legacy `figures/` outputs: scripts present but input data/model artifacts and exact historical run context are not fully verifiable; values not matched to Phase 13 frozen OOF.
- `results/shap_summary_classification.png`, `results/shap_summary_regression.png`: no verified generating script/source mapping found; SOURCE_NOT_VERIFIED.
- `results/phase3_full_run1/_postprocess.py`, `results/phase4_audit/_figaudit.py`: plotting-keyword scripts but no savefig outputs; treated as audit/processing scripts.
- Many xlsx tables lack embedded captions/sample-size/aggregation labels; require caption correction in manuscript use.

## 5. Recommended Final Figure Policy

- Use Phase 3 frozen OOF figures (01-18) as the core CV evidence, with caption corrections and Phase 13-verified metric values.
- Exclude legacy UV v1/v2 dev figures, old holdout/PRIMARY diagnostic figures, and any figure with unverified -0.25D/holdout provenance from final FYDP claims.
- Regenerate any needed regression/classification diagnostic plots directly from `results/phase3_full_run1/predictions/outer_test_predictions_all.csv` and Phase 13 metric tables.
- Do not include deployment inference reproducibility as clinical validation; label as software/deployment reproducibility only.

## 6. Deliverables

| File | Path | Rows/Notes |
|---|---|---|
| Complete inventory | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\complete_figure_inventory.csv` | 266 rows |
| Source traceability | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\figure_source_traceability.csv` | 266 rows |
| Correction register | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\figure_correction_register.csv` | 265 rows |
| Provenance audit report | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\PHASE14_FIGURE_PROVENANCE_AUDIT.md` | this file |
| Recommended final sequence | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\final_fydp_figure_sequence.md` | see file |

## 7. Integrity Verification

- Post-run verification (SHA-256, same excludes): baseline=2233, current=2238, added=5, removed=0, modified=0. Added exactly the 5 expected Phase 14 deliverables.
