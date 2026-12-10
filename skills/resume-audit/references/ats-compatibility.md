# ATS compatibility

ATS products and employer configurations differ. The goal is interoperable, searchable text, not reverse-engineering an unknown ranking algorithm.

## Checks

- Confirm file opens and each visually text-bearing page has a text layer. Image-only pages require separate OCR or a source document; do not silently pass.
- Compare content-order, coordinate-sorted, and optionally independent Poppler extraction. Inspect rendered pages for omissions, columns, reordered headings, headers/footers, clipping and text that is not visible.
- Check replacement characters, private-use codepoints, unexpected control characters, broken ligatures and joined words. Legitimate CJK characters, technical tokens (FastAPI, SQLGlot), and icon glyphs are not automatically failures.
- Verify contact fields, employer names, dates, job titles, conventional section headings and high-priority technical terms against visible text.
- Test exact phrase coverage with the script only for terms supplied from known facts or the JD. A missing phrase may be an alias, line-break/hyphenation issue, or genuine omission; inspect before recommending a change.
- Flag complicated tables, multiple columns or text boxes only where there is evidence of extraction/readability risk. Do not categorically reject PDF or all LaTeX layouts.
- For DOCX use native paragraph/table extraction and visual review; the PDF script does not support it.

## Severity

FAIL: material visible information is absent/corrupted in extracted text, or text-layer absence is verified for a text-bearing resume page. WARN: suspicious Unicode, extraction-order discrepancy, potential token join, or a missing requested literal term pending inspection. NOT RUN: rendering or parser unavailable. PASS: no material issue found in executed checks.

A parser warning is not proof of an ATS rejection. Do not automatically penalize formatting solely because it is unconventional.
