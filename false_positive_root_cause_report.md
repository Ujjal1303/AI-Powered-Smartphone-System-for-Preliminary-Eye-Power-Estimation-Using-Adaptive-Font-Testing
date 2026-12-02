# False Positive Root Cause Report

## Scope
Audit/fix for VisionScreen integrated app false-positive normal->myopia prediction. No retraining, no architecture change, no cutoff change (-0.50 D), no research artifact overwrite.

## Reported case
- Reported: Actual Normal, predicted sphere -1.69 D, myopia probability 97.5%.
- **Exact reproduction not possible**: exact original input payload/participant record producing this value was not found in repository files, logs, or tests. No values were invented.

## Confirmed root causes

1. **Accuracy denominator/semantics mismatch (critical)**
   - Training/raw semantics: near_accuracy/far_accuracy = total correct letters / 25 (5 sizes * 5 letters). near_correct_*/far_correct_* in processed/training raw are 0/1 pass flags per size.
   - Frontend sends per-size letter counts 0-5.
   - Old integrated app_feature_engineering.py computed mean(correct_counts)/6.
   - Effect: old-bug simulation on a normal all-pass 0/1-style input produced sphere -3.5536 D, p_myopia 0.992, demonstrating severe false-myopia shift. Reported -1.69/97.5% is directionally consistent with corrupted feature semantics, but exact payload unavailable.
   - Fix: normalize explicit correct_format; compute accuracy as sum(letter_counts)/25; emit 0/1 pass flags for RAW_V2.

2. **Minimum font selection bug (critical)**
   - Old code selected first passed size in NEAR_SIZES order [8,5,3,2,1.5], yielding largest passed font instead of smallest passed font.
   - Training/processed semantics use smallest passed font; fallback 10.0 near / 20.0 far when no size passed.
   - Fix: min(passed_sizes) with training fallbacks.

3. **RAW_V2 correct-field semantic mismatch (critical for UV2 folds)**
   - UV2 RAW_V2 extra cols include near_correct_*/far_correct_*; training used 0/1 pass flags.
   - Deployment passed 0-5 counts into RAW_V2, out of training distribution.
   - Fix: convert letter counts to binary pass flags (>=4/5 => 1) before passing RAW_V2.

4. **Validation too permissive / ambiguity unguarded (high)**
   - Old validation allowed correct up to 1000 and had no format metadata.
   - 0/1 is ambiguous (letter count or pass flag). Guessing is unsafe.
   - Fix: accept integer 0-5; require explicit correct_format (letter_counts_0_5 or binary_pass_flags_0_1) when all correct values are 0/1. Reject ambiguous payloads.

## Files changed
- integrated_app/app_feature_engineering.py - format-aware normalization, accuracy/min-font/slope parity, RAW_V2 pass-flag emission.
- integrated_app/validation.py - 0-5 integer validation, explicit format/schema metadata.
- integrated_app/app.py - passes format metadata, returns input_meta.
- integrated_app/templates/index.html - sends correct_format="letter_counts_0_5".

## Safety
No model retraining, no architecture/cutoff/threshold changes, no dataset modification, no Phase 3/4/5 overwrite, no forced normal predictions, no clinical validation claim.
