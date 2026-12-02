# Safe Word Editing Strategy (Phase G.4)

## Recommended recovery
1. Create a NEW working copy from the verified checkpoint. Never edit checkpoint or original masters. Keep failed working copy untouched for audit.
2. Ban Range.Text replacement on multi-paragraph or field-bearing ranges. No full-body replacement. No overwrite of TOC/LOF/LOT/caption/REF/PAGEREF/SEQ/field paragraphs.
3. Use bounded micro-edits only: target existing Normal/body paragraphs with Fields.Count==0 and expected style; replace text excluding final paragraph mark, or use targeted Find.Execute in a constrained range; re-assert original style.
4. Pre-edit guard per paragraph: record style, fields, bookmarks, drawings, text. Abort on unexpected structure.
5. Transactional validation after every small edit: save/reopen and compare paragraph/heading/table/drawing/field/TOC/TOF/bookmark/section counts with same method. Unexpected delta => rollback from checkpoint.
6. Figures/tables: do not regenerate scientific data. Preserve existing image relationships; update only safe caption/body text; document actual integration status honestly.
7. Safer workflow: prepare separate manuscript draft mapped to anchors, then apply small verified substitutions in Word COM.
8. Abstract fix: edit only existing Normal paragraphs under ABSTRACT before next heading, one at a time, excluding paragraph mark; confirm heading/field counts unchanged after each save.