# Staging Test Plan (Design Only)

No execution in H1.1. No server, no predictions.

## A. Schema/Mapping
- missing/extra/order/dtype/range checks; ambiguous 0/1 correct_format rejected.

## B. Loading
- manifest/hash/size/class/module/dependency checks.

## C. Inference fixtures (non-clinical, future only)
- right-eye, left-eye, bilateral; missing fellow-eye UV2 behavior verified; invalid input rejected.

## D. Compatibility
- Phase 3 default unchanged; required response keys preserved; cutoff -0.50D unchanged; staging metadata additive.

## E. Reproducibility/Safety
- deterministic reruns; non-finite rejection; no fabricated CI/std; explicit fallback behavior.

## F. Regression
- all existing Phase 3 smoke tests pass; staging disable restores default; corrupt staging artifact does not affect Phase 3.
