# Final Dataset Recommendation

**Status: WAITING FOR APPROVAL - no model training performed.**

## A+C Policy
- **A (Confirmed duplicate/copy):** Excluded from primary training. Byte-identical same-ID variants/copies are not independent records.
- **C (Ambiguous cross-ID identical-measurement):** Placed in quarantine/review. Do NOT arbitrarily select one canonical record as an independent participant. Ownership/origin uncertain.
- **MAX_VALID_INDEPENDENT:** Only unique, valid, independently collected, real participant records with verified identity, valid in-scope Excel label, valid per-eye sphere parse, readable feature-complete CSV, and no unresolved ambiguity.
- Original raw files preserved; no raw data/model files modified.

## Why 958 raw CSVs did not become PRIMARY
- Raw CSV files: **958**
- PRIMARY eye rows: **291** (149 participants)
- SENSITIVITY eye rows: **745** (377 participants)
- SENSITIVITY_B eye rows: **355** (181 participants)
- MAX_VALID_INDEPENDENT recommended: **291** eyes (149 participants)

Primary excludes confirmed duplicates/copies, cross-ID identical-measurement clusters (ambiguous ownership), both-folder ID conflicts, same-(id,eye) different-content conflicts, out-of-scope diagnoses, missing/unparseable/invalid labels or spheres, Excel duplicate/conflicting IDs, missing files, and invalid measurements. Cross-ID measurement-identical clusters are quarantined under A+C, not assigned as independent participants.

## Disposition Counts (file-level)

| Disposition | Can include in primary | Files |
|---|---:|---:|
| excluded | no | 45 |
| included_primary | yes | 291 |
| quarantined | review_required | 562 |
| sensB_only | no | 2 |
| sensB_only | review_required | 58 |

## Final Counts

| Dataset | Participants | Eyes | Myopia eyes | Normal eyes |
|---|---:|---:|---:|---:|
| PRIMARY | 149 | 291 | 211 | 80 |
| SENSITIVITY | 377 | 745 | 418 | 327 |
| SENSITIVITY_B | 181 | 355 | 229 | 126 |
| MAX_VALID_INDEPENDENT (recommended) | 149 | 291 | 211 | 80 |

## MAX_VALID_INDEPENDENT Definition
- Includes only records with `can_safely_include_in_primary=yes` after conservative review.
- Excludes: confirmed duplicates/copies, cross-ID identical-measurement clusters (ambiguous ownership), same-(id,eye) different-content conflicts, both-folder different-content whole-ID conflicts, Excel duplicate/conflicting IDs (213,214,215,242,353), out-of-scope diagnoses, missing/unparseable sphere, invalid eye power/range, unreadable/feature-incomplete CSV, uncertain identity.
- SENSITIVITY_B assumptions (e.g., folder chosen by Excel diagnosis) are **not** treated as proof of independence for MAX_VALID_INDEPENDENT unless independently verified; ambiguous cases remain quarantined/review.

## Exclusion/Quarantine Stats

- quarantined: 562
- included_primary: 291
- sensB_only: 60
- excluded: 45

## Recommendation
Use **MAX_VALID_INDEPENDENT** for any primary modeling/claims requiring verified independent real-participant records. Keep PRIMARY/SENSITIVITY/SENSITIVITY_B for comparison/sensitivity only, with explicit caveats. Resolve quarantined/ambiguous records only with manual provenance verification; do not auto-canonicalize cross-ID identical-measurement clusters.

**WAITING FOR APPROVAL before any model training.**