# Phase 5 — Prediction Validation Plan

## Goal
Validate deployment pipeline behavior before HTML integration. No fabricated clinical records; use synthetic/simulated input vectors constructed only for software validation, clearly labeled non-clinical.

## Test cases
| ID | Case | Input | Expected behavior |
|---|---|---|---|
| PV-01 | Normal-like | Feature vector yielding sphere > -0.50 D in model output | Reg output numeric; cls label Normal at -0.50 D; no crash |
| PV-02 | Myopic-like | Feature vector yielding sphere <= -0.50 D | Cls label Myopia; probability reported |
| PV-03 | Borderline -0.50 D | Input near decision boundary | Label follows <= -0.50 rule; report probability/uncertainty |
| PV-04 | Missing required feature | Omit `age` or a required font metric | 400/validation error; no prediction; clear message |
| PV-05 | Invalid input | Out-of-range age, negative RT, NaN/Inf, wrong type | Validation error; no crash; no model call |
| PV-06 | Both-eye participant | Left+right records with same participant_id | UV2 fellow-eye features computed; both predictions returned; no leakage across participants |
| PV-07 | Single-eye participant | Only one eye provided | UV2 missing fellow handled by train-median/default behavior; warning emitted |
| PV-08 | Repeated prediction | Same input twice | Identical outputs (deterministic) |
| PV-09 | Model reload consistency | Reload artifact, same input | Output matches within 1e-8 |
| PV-10 | Schema mismatch | Extra/renamed fields | Ignored or rejected per spec; logged |
| PV-11 | Batch size 1 vs many | Single and batch requests | Same per-record outputs |
| PV-12 | Cutoff integrity | Any request | Classification uses -0.50 D only; no configurable override in production mode |

## Execution prerequisites
- Approved production model strategy (single fold/ensemble/approved refit).
- Flask endpoint implemented.
- Test fixtures stored as software-validation fixtures, labeled non-clinical.

## Pass criteria
All cases produce expected behavior; no unhandled exceptions; deterministic repeat/reload; cutoff/feature schema enforced.
