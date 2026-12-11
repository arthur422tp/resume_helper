# Authoring source, PDF production, and visual QA

Use this reference when `prepare-resume-for-job` returns `TAILOR_RECOMMENDED`,
or when the user explicitly asks to produce a tailored PDF. Follow
PRODUCT_DIRECTION: PDF is the delivery artifact; editable sources are for
controlled editing. Never overwrite the master resume or master authoring source.

## Controlled editing

1. If the resume action is `REUSE_EXISTING`, do not edit or re-render.
2. If an editable source exists, create a **job-specific copy** first:
   `python scripts/render_markdown_resume.py` exposes `prepare_authoring_copy`
   (or copy the file with the host tools into a new job directory). Refuse any
   path that would overwrite the master.
3. Edit only the copy. Change ordering, emphasis, wording, or selected evidence
   only where supported. Do not invent skills, metrics, or achievements.
4. If only a PDF exists, do not silently reconstruct an authoring source. Ask
   for the editable source or approval to use the bundled default LaTeX template;
   otherwise keep the original or provide content-only suggestions.

## PDF production toolchains

| Source format | Toolchain in this skill | If unavailable |
| --- | --- | --- |
| Markdown (`.md`) | `python scripts/render_markdown_resume.py <copy.md> <out.pdf>`; optional `--font-file <font.ttf>` and explicit `--force` | — |
| LaTeX | `python scripts/render_latex_resume.py <copy.tex> <out.pdf> --engine xelatex --trusted-source` (select original engine) | Mark PDF production `NOT RUN` and explain |
| DOCX / other | Host-provided verified toolchain only | Mark PDF production `NOT RUN` and explain |

The candidate's existing editable source and toolchain take priority. The optional [single-file LaTeX template](../assets/latex/README.md) is available for approved new layouts. Markdown is a draft/preview fallback, not the default final production route.

Preserve the master PDF and the master authoring source. Write outputs under a
job-specific directory.

## Layout preservation and quality gate

Follow [layout preservation](layout-preservation.md) and [PDF quality gate](pdf-quality-gate.md). Rebuild an unchanged source copy and compare with the master before tailoring. Use the original compiler and fonts; never silently fall back to a generic template. Markdown output is a draft until independent extraction and hyperlink regression pass. The current Markdown renderer can lose links and use nonembedded CJK fonts.

## Visual QA

After a PDF is selected or produced:

1. Run existing text-layer checks: `python scripts/audit_pdf.py check <pdf> ...`
2. Run deterministic geometry checks: `python scripts/visual_qa.py <pdf>`
3. Report `validation.pdf_geometry` as PASS / WARN / FAIL from that script, or `NOT RUN` if it cannot execute.
4. Report `validation.visual_inspection` as `NOT RUN` unless rendered page images were actually inspected by a person or a capable vision workflow.
5. Never treat text extraction or geometry PASS alone as proof that the PDF looks correct.

The Markdown renderer supports basic headings, paragraphs, and ordered/unordered lists with automatic text-box wrapping and page flow. It uses PyMuPDF's built-in Traditional Chinese CJK font for non-ASCII text by default; supply `--font-file` when a different Unicode font is required. Existing output files are protected by default; `--force` is an explicit overwrite opt-in.

`visual_qa.py` checks text-span page bounds and substantial text-span overlap. A page without extractable text is reported as `no_extractable_text`, which may include scanned/image-only pages and is not automatically an empty-page diagnosis. This script does not render or visually inspect page images. Missing glyphs, spacing, hierarchy, and visual layout remain unverified unless separately inspected.

## Handoff reminders

Include the resume action, final PDF path when generated, change log (or empty),
`pdf_geometry` and `visual_inspection` statuses, unresolved questions, and an explicit note that
application submission requires human approval.
