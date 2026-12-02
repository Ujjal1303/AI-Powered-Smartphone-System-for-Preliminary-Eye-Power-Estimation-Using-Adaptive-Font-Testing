# Manuscript Integration Plan (Phase G.6, pending approval)

## Baseline
- Create NEW working copy from `VisionScreen_FYDP_PRE_EDIT_CHECKPOINT.docx` only. Never edit checkpoint/original masters. Keep failed working copy untouched.

## Safe COM method
1. Anchor by heading. Edit only Normal/body paragraphs with `Fields.Count==0`, no bookmarks/drawings, expected style.
2. Replace text excluding final paragraph mark or use constrained `Find.Execute`; re-assert style.
3. After every micro-edit: save/reopen; compare paragraphs, headings, tables, fields, TOC/TOF, bookmarks, inline shapes, sections. Unexpected delta => rollback.
4. Never replace multi-paragraph/field-bearing ranges. Never touch TOC/LOF/LOT/caption/cross-reference fields.
5. Figures/tables: use existing Phase E assets only; do not regenerate. Record actual integration status honestly.
6. Final field update/PDF export only after structural checks pass; human visual proofing required.
