# Authoring source, PDF production, and visual QA

Use for authorized tailoring or new resume production. The mandatory route in SKILL.md governs. Never overwrite the master.

## Controlled editing

1. REUSE_EXISTING: keep the original PDF unchanged.
2. CUSTOM_LATEX: copy the candidate's project, preserving the original style and engine. CUSTOM_OTHER: use a non-LaTeX source only if explicitly selected by the user, with its original verified toolchain.
3. DEFAULT_LATEX: otherwise copy the exact installed [default.tex](../assets/latex/default.tex) into a private job workspace. Fill the editable region from verified facts. Disclose the layout choice; if the user requires a different original layout, request their source or approval of the change.
4. Prepare the editable source even when compilation is unavailable. Check protected bytes with `scripts/check_template_lock.py` for the default, and inspect source diffs for custom projects. Do not modify style or invent content.

## PDF production toolchains

For LaTeX, first follow [TeX environment setup](tex-environment.md). Attempt authorized installation of missing engine, packages and fonts, verify with a smoke compile, and only then declare the route unavailable if setup remains blocked. Do not require TeX for audit-only or reuse workflows.

| Route | Toolchain | If unavailable |
| --- | --- | --- |
| DEFAULT_LATEX | `python scripts/render_latex_resume.py <copy.tex> <out.pdf> --engine xelatex --trusted-source` | Deliver .tex; BLOCKED / NOT RUN (after setup is blocked) |
| CUSTOM_LATEX | Original engine with the same helper, or original verified build workflow | Deliver project or patch; BLOCKED / NOT RUN |
| CUSTOM_OTHER | User-selected source and its original verified toolchain | Deliver source or patch; BLOCKED / NOT RUN |

Use trusted, reviewed sources in an isolated execution environment; the helper is not a sandbox. Compilation sets TeX `openin_any=p` and `openout_any=p` and refuses shell escape, but that does not make TeX safe against every file-access primitive. Prefer a host-isolated workspace. Atomic PDF publication uses hard links, so destination filesystems must support them (for example not exFAT). On compilation failure, deliver the edited source and report FAILED / FAIL. Never substitute another renderer or font. The repo-local `legacy/render_markdown_resume.py` is only for explicitly requested draft previews, not final resume production, and is not shipped inside the skill package. Its `prepare_authoring_copy` helper and `--force` option do not authorize fallback or master overwrite.

## Layout preservation and quality gate

Follow [layout preservation](layout-preservation.md) and [PDF quality gate](pdf-quality-gate.md). When compilation is possible, rebuild a candidate-content baseline and compare with the master before tailoring; compare again after tailoring. A Markdown preview is never a final resume, even if it passes parser checks.

## Visual QA

On a genuinely compiled PDF, run `validate_generated_pdf.py`, `audit_pdf.py` and `visual_qa.py`. Report `pdf_geometry` separately from `visual_inspection`, which remains NOT RUN unless rendered pages were actually inspected. Geometry and parser PASS cannot establish visual quality. If no PDF was compiled, mark all dependent checks NOT RUN. No submission-ready handoff without evidence, visual review and approval.

## Handoff

Include resume action, selected route, dependency checks and installation outcome, actual template/source path, edited source/project, compiler command and result (or NOT RUN), template-lock/source-diff result, PDF path only if genuinely generated, quality gate, geometry and visual statuses, changes and unresolved questions. When the employer uses an on-site form (for example 104, 1111, or CakeResume), end with a short field-mapping checklist so approved wording can be pasted into title, summary, experience and skills fields; keep that checklist in the agent handoff, not inside the PDF. Require human approval before submission.
