# Default LaTeX resume

A single-file example adapted from Jake's Resume and the underlying MIT-licensed sb2nov/resume. See LICENSE-MIT.txt. The upstream format is reused, not any upstream or contributor's resume data.

- Prefer the candidate's own LaTeX project whenever supplied; otherwise this is the mandatory default for authorized new resume generation.
- Disclose the default layout; if a different original design must be preserved, request the original source or layout-change approval. Copy it to a private job workspace; never edit the installed asset.
- Replace **all** fictional content (including contact links, local name, employers, dates, degree, skills, and projects). Omit unsupported fields. For a nontechnical role rename or omit irrelevant sections.
- The two editable markers define a single content region. Keep everything outside unchanged and do not insert style overrides inside the editable region.
- XeLaTeX with fontspec, xeCJK, geometry, tabularx, hyperref, xcolor, fancyhdr, Liberation Serif and Noto Sans CJK TC is required. The default layout is A4; Letter users must edit geometry outside the editable region only with explicit approval. Fonts are not distributed here. Do not silently substitute missing fonts or install dependencies without approval. If XeLaTeX or dependencies are missing, follow [TeX environment setup](../../references/tex-environment.md) and attempt authorized installation first. If setup remains blocked, still prepare and deliver the edited .tex; mark PDF production NOT RUN. Never use Markdown, HTML or PyMuPDF as a substitute.
- For custom projects, use their original engine and assets; do not impose these markers or macros. Inspect the source diff instead.

From the skill directory, with absolute private workspace paths:

~~~bash
python scripts/check_template_lock.py assets/latex/default.tex /private/job/resume.tex
python scripts/render_latex_resume.py /private/job/resume.tex /private/job/resume.pdf --engine xelatex --trusted-source
~~~

The lock checks protected source bytes (with `\begin{document}` outside the editable markers) and a small editable denylist; it does not sandbox TeX or guarantee identical layout. Inspect the edited region for style overrides and verify the PDF using the quality gate, audit, visual inspection and candidate approval. For a new default layout, first create a baseline with the candidate's unchanged content; never use the fictional sample as the candidate baseline.
