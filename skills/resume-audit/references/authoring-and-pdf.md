# Authoring source, PDF production, and visual QA

Use for authorized tailoring or new resume production. The mandatory route in SKILL.md governs. Never overwrite the master.

## Controlled editing

REUSE_EXISTING keeps the original PDF. For tailoring, follow the mandatory route
in SKILL.md. Work on a private source copy, check protected bytes with
`scripts/check_template_lock.py` for LaTeX. For a custom project, pass its original and edited main `.tex` files and review the full source diff, including the body and included files.

## PDF production toolchains

Follow [TeX environment setup](tex-environment.md) for LaTeX dependencies and
source-only delivery. Use the original verified toolchain for CUSTOM_OTHER.

| Route | Toolchain |
| --- | --- |
| DEFAULT_LATEX | `python scripts/render_latex_resume.py <copy.tex> <out.pdf> --engine xelatex --trusted-source` |
| CUSTOM_LATEX | Original engine with the same helper, or original verified build workflow |
| CUSTOM_OTHER | User-selected source and its original verified toolchain |

Use trusted, reviewed sources in an isolated execution environment; the helper is not a sandbox. Compilation sets TeX `openin_any=p` and `openout_any=p` and refuses shell escape, but that does not make TeX safe against every file-access primitive. Prefer a host-isolated workspace. Atomic PDF publication uses hard links, so destination filesystems must support them (for example not exFAT). The repo-local `legacy/render_markdown_resume.py` is only for explicitly requested draft previews, not final resume production, and is not shipped inside the skill package. Its `prepare_authoring_copy` helper and `--force` option do not authorize fallback or master overwrite.

## Layout preservation and quality gate

Follow [layout preservation](layout-preservation.md) and [PDF quality gate](pdf-quality-gate.md). A Markdown preview is never a final resume, even if it passes parser checks.

## Visual QA

On a genuinely compiled PDF, run `validate_generated_pdf.py` and `audit_pdf.py`. The gate already includes the geometry check; run `visual_qa.py` only when the gate reports `pdf_geometry` other than PASS, to see the individual issues. Report `pdf_geometry` separately from `visual_inspection`, which remains NOT RUN unless rendered pages were actually inspected. Geometry and parser PASS cannot establish visual quality. If no PDF was compiled, mark all dependent checks NOT RUN. No submission-ready handoff without evidence, visual review and approval.

## Handoff

Include resume action, role fit, selected route, dependency checks and installation outcome, actual template/source path, edited source/project, compiler command and result (or NOT RUN), template-lock/source-diff result, PDF path only if genuinely generated, quality gate, geometry and visual statuses, changes and unresolved questions. When the employer uses an on-site form (for example 104, 1111, or CakeResume), end with a short field-mapping checklist so approved wording can be pasted into title, summary, experience and skills fields; keep that checklist in the agent handoff, not inside the PDF. Require human approval before submission.
