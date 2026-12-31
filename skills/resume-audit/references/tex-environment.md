# TeX environment setup

Read this reference only for an authorized LaTeX PDF generation task. Audit-only, reuse and source-only requests do not need a TeX installation.

## Required order

1. Select the original compiler for CUSTOM_LATEX or XeLaTeX for DEFAULT_LATEX. Inspect the source for required packages and exact font names. Check the actual execution environment, not the user's device or a previous session.
2. Never stop merely because the first PATH check fails. Run the engine's version command. Where available, use kpsewhich to check required .sty files, and fontconfig (fc-list / fc-match) to check font families. A fontconfig fallback is not proof that the requested family is installed; verify the family name. If a diagnostic utility is missing, use host equivalents or a smoke compile.
3. If dependencies are missing, **attempt authorized installation** using the host's supported package manager and official distribution packages. If the existing permissions cover dependency installation, proceed; otherwise request approval for the specific packages and expected scope. Do not bypass network, sandbox, administrator or approval restrictions. Prefer an isolated or project-local environment if supported. Never install an unrelated full distribution when smaller packages suffice.
4. Recheck the compiler, packages and fonts after installation. Run a small trusted smoke document exercising the required fonts, packages and hyperlinks, or compile a trusted baseline source in an isolated environment. Use no shell escape. Compilation must actually succeed; an installation command returning zero is not proof.
5. Compile the edited .tex via the selected engine, then run the PDF quality gate and visual review. Record the actual commands, installation outcomes, compiler version and compilation result.
6. Prepare the edited .tex even if setup is blocked. If installation is denied, restricted, unavailable, or fails, preserve and deliver the edited .tex/project with BLOCKED and PDF production NOT RUN, naming the blocker. If document compilation was attempted and failed, report FAILED / FAIL and retain the source. Never fall back to a different renderer, substitute fonts, or claim a generated PDF.

## Default template requirements

XeLaTeX, fontspec, xeCJK, geometry, tabularx, hyperref, xcolor, fancyhdr; Liberation Serif and Noto Sans CJK TC. Poppler pdftotext is useful for independent PDF extraction. No fonts or TeX binaries are bundled.

On Debian/Ubuntu, typical distribution packages are texlive-xetex, texlive-latex-recommended, texlive-lang-chinese, fonts-liberation and fonts-noto-cjk, plus poppler-utils for independent extraction. CI installs the same set so `default.tex` can compile. Check package availability for the actual OS release. For an authorized Debian/Ubuntu environment with administrator access, an example is:

~~~bash
sudo apt-get update
sudo apt-get install -y texlive-xetex texlive-latex-recommended texlive-lang-chinese fonts-liberation fonts-noto-cjk poppler-utils
xelatex --version
kpsewhich xeCJK.sty
fc-match -f '%{family}\n' 'Liberation Serif'
fc-match -f '%{family}\n' 'Noto Sans CJK TC'
~~~

Install only missing packages; use sudo only when the host allows it and it is necessary. On macOS or Windows, use the host-approved TeX distribution and font installation process rather than Linux commands. Custom projects can require different engines, packages or fonts.

Installation may require network access, but compilation of candidate documents should remain isolated with network disabled. Do not upload candidate data to a remote compiler without explicit approval. No automatic dependency installation is performed by the rendering script.
