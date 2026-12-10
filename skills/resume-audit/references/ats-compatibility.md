# ATS compatibility

ATS products and employer configurations differ. The goal is interoperable, searchable text, not reverse-engineering an unknown ranking algorithm.

## Checks

- Confirm file opens and each visually text-bearing page has a text layer. Image-only pages require separate OCR or a source document; do not silently pass.
- Compare content-order, coordinate-sorted, and optionally independent Poppler extraction. Inspect rendered pages for omissions, columns, reordered headings, headers/footers, clipping and text that is not visible.
- Check replacement characters, private-use codepoints, unexpected control characters, broken ligatures and joined words. Legitimate CJK characters, technical tokens (FastAPI, SQLGlot), and icon glyphs are not automatically failures.
- Verify contact fields, employer names, dates, job titles, conventional section headings and high-priority technical terms against visible text.
- Separate parser fidelity (`--expected-term`, visually confirmed literal phrases) from role coverage (`--target-term`, JD/known skill vocabulary). Missing target vocabulary alone is not a parser defect. A missing expected phrase is a warning pending visual confirmation; aliases and hyphenation may explain it.
- Compare token multisets and changed spans. Identical tokens reordered in a span of at most eight whitespace-delimited tokens yield INFO; broad reorder or changed token counts yield WARN. These are heuristics, not semantic equivalence or proof of loss; inspect visually (especially for CJK and punctuation).
- Inspect PDF link annotations offline: syntax, literal displayed URL/email vs embedded target, and optional user-confirmed label=URI targets. Generic labels require an expected target for identity checks. Exact string differences can be legitimate aliases; review before recommending change. Non-URI links are INFO. Never claim links are reachable from syntax checks.
- Flag complicated tables, multiple columns or text boxes only where there is evidence of extraction/readability risk. Do not categorically reject PDF or all LaTeX layouts.
- For DOCX use native paragraph/table extraction and visual review; the PDF script does not support it.

## Severity

INFO: localized reorder or non-URI link diagnostic; does not raise scripted overall status. FAIL: material visible information is absent/corrupted in extracted text, or text-layer absence is verified for a text-bearing resume page. WARN: suspicious Unicode, extraction-order discrepancy, potential token join, or a missing expected visible literal term pending inspection. NOT RUN: rendering or parser unavailable. PASS: no material issue found in executed checks.

A parser warning is not proof of an ATS rejection. Do not automatically penalize formatting solely because it is unconventional.
