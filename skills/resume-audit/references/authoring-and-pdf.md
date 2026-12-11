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
   for approval before reconstruction, or keep `REUSE_EXISTING`.

## PDF production toolchains

| Source format | Toolchain in this skill | If unavailable |
| --- | --- | --- |
| Markdown (`.md`) | `python scripts/render_markdown_resume.py <copy.md> <out.pdf>` | — |
| LaTeX / DOCX / other | Host-provided verified toolchain only | Mark PDF production `NOT RUN` and explain |

The Markdown renderer is intentionally simple. It is not a full typesetting
system. Prefer the candidate's existing LaTeX/DOCX toolchain when that is the
approved authoring source.

Preserve the master PDF and the master authoring source. Write outputs under a
job-specific directory.

## Visual QA

After a PDF is selected or produced:

1. Run existing text-layer checks: `python scripts/audit_pdf.py check <pdf> ...`
2. Run deterministic geometry checks:
   `python scripts/visual_qa.py <pdf>`
3. Report `validation.visual_rendering` as PASS / WARN / FAIL from that script,
   or `NOT RUN` if the script cannot execute.
4. Never treat text extraction success alone as proof the PDF looks correct.

`visual_qa.py` currently flags empty pages, page overflow, and overlapping text
spans. Missing-glyph and spacing heuristics beyond geometry remain agent or
host judgment and must not be reported as deterministic PASS without inspection.

## Handoff reminders

Include the resume action, final PDF path when generated, change log (or empty),
visual_rendering status, unresolved questions, and an explicit note that
application submission requires human approval.
