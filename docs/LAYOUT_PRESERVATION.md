# Layout-preserving PDF production (development branch)

The Muse trial exposed a three-page replacement for a one-page resume, missing hyperlinks and almost empty Poppler extraction. This is a regression in document production, not evidence of a specific commercial ATS rejecting it.

The design is PDF-first, source-aware, renderer-agnostic and validation-gated. The candidate's source is authoritative for typography and layout; the PDF is authoritative for the approved appearance. Reuse unchanged PDFs when appropriate. Prioritize original LaTeX projects without requiring LaTeX from other users. Use original DOCX or other host toolchains where available.

P0: trusted LaTeX compilation and common PDF quality gate. P1: layout extraction, measured layout regression and approved PDF-only template reconstruction. P2: dedicated HTML and DOCX adapters. The existing Markdown renderer is not a faithful reconstruction engine.

See [layout preservation](../skills/resume-audit/references/layout-preservation.md) and [quality gate](../skills/resume-audit/references/pdf-quality-gate.md). This does not change the released v0.3.0 package. No automatic submission or mandatory TeX dependency.
