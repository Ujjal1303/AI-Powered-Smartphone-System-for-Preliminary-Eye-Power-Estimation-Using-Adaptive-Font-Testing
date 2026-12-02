# Phase G.4 Damage Investigation

Generated: 2026-11-29T02:21:07
Mode: READ-ONLY. Failed document not repaired; checkpoint not edited.

## 1. Editing operation (exact script inspected)
- Script inspected: C:/Users/User/AppData/Local/Temp/opencode/phaseG3_edit.ps1 (Abstract-only test).
- Function: Replace-AfterHeading("^ABSTRACT$", abs, "^TABLE OF CONTENTS$|^LIST OF FIGURES$").
- Range modified: doc.Range(h.Range.End, stop.Range.Start) where h is ABSTRACT Heading 1 and stop is next heading matching TOC/LIST OF FIGURES.
- Replacement used: $rng.Text = ($newParas -join "`r") + "`r" (plain text assignment).

## 2. Root cause
- Range.Text overwrites paragraph marks/styles/field XML in the target range; it does not preserve w:pPr/w:pStyle, w:fldChar/w:instrText, TOC fields, bookmarks, or run formatting.
- Three replacement abstract paragraphs became Heading 1 in the resulting document, shifting heading sequence (LIST OF FIGURES/TABLES and chapter headings displaced by +3 positions).
- The stop regex included TOC/LIST OF FIGURES; replacing across this boundary consumed field-bearing/front-matter structure, reducing fields/TOC and paragraph count.

## 3. Evidence (consistent OOXML/COM extraction)
- Checkpoint SHA-256: d9b8ea5eef9a7c579721850b56b995e788edddeba37930ccb171d3c66a81c81f (matches original master)
- Failed working SHA-256: b9fa3761780c6872c07d9b5249c4b587f9e610ae98ece19aaba30a1ae7dc1609
- Original/backup/sample unchanged: d9b8ea5eef9a7c579721850b56b995e788edddeba37930ccb171d3c66a81c81f / 7a7fed1e48e86fbc832a1b633b14fe4beb8586f1da7d408653e89b584d15eab8 / 02ca301fcf0700ca399edf3581db41789066146c232cfeced1c479cf3ce658de
- Paragraphs: 1011 -> 951 (delta -60)
- Headings: 59 -> 62 (delta 3)
- Tables/Drawings/Media: 20/17/17 -> 20/17/17
- fldSimple/instrText/fldChar/begin/sep/end: 0/5/15/5/5/5 -> 0/40/120/40/40/40
- TOC instr/simple: 5/0 -> 40/0
- Styles/settings/rels/header/footer/numbering compared as byte-identical in checked parts; document.xml changed.

## 4. Conclusion
- Confirmed unsafe operation: multi-paragraph plain-text Range.Text replacement in style/field-sensitive region. Failed working copy must not be used. Checkpoint remains safe baseline.