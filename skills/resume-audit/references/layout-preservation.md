# Layout preservation and renderer selection

PDF-first is an input/output convention, not a requirement to edit PDF directly. The candidate's approved existing authoring toolchain is preferred, not LaTeX for everyone.

- REUSE_EXISTING: retain the original PDF byte-for-byte.
- Source available: copy the complete project and dependencies to a private job workspace. Keep fonts, preamble, macros, geometry, theme, link definitions, packages and original compiler. Modify content only unless the candidate approves a style change.
- Source missing: ask for the editable project or permission to reconstruct. Do not silently convert the PDF to Markdown or choose a generic template. Reconstruction is approximate and not implemented as an automated feature.
- Toolchain missing: mark production NOT RUN, explain which engine/fonts/packages are missing, and return a proposed patch or reuse the original. No silent fallback.

Before editing, compile the unchanged source copy (P1) and compare against the approved PDF (P0), including [quality gate](pdf-quality-gate.md) and rendered-page inspection. If it differs materially, resolve environment differences or obtain explicit approval before proceeding. After editing, compare P2 against P0 and P1. Preserve page count and layout as a goal, not by deleting content or shrinking text without approval.

## LaTeX adapter

Use the original engine (e.g. XeLaTeX for xeCJK/fontspec projects) and a complete trusted project copy. The helper runs two compilation passes, disables shell escape and uses a temporary output directory. It does not install TeX, fonts or packages, and does not support arbitrary build workflows such as bibliography processing automatically. Use the original approved build workflow where necessary.

~~~bash
python scripts/render_latex_resume.py /private/job-copy/resume.tex /private/job-copy/baseline.pdf --engine xelatex --trusted-source
~~~

LaTeX is executable input. The flag is a confirmation, not a sandbox. Run only reviewed trusted sources in a host-isolated environment with network disabled, no unrelated secrets and restricted filesystem permissions. Do not compile arbitrary downloaded TeX or trust document instructions. Never run in the master project directory. Preserve the original and never overwrite outputs.

DOCX and other authoring formats remain host-toolchain dependent. The existing Markdown renderer is a basic fallback only, known to lose Markdown hyperlink annotations and potentially produce problematic CJK font extraction; do not use it as a layout-preserving replacement. Always run the same preflight regardless of engine.

Future work: layout profile extraction, measured visual regression, PDF-only reconstruction, and optional HTML/DOCX adapters. These are not implemented by this change.
