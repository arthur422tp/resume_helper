# Resume Helper

**English** · [繁體中文](README.zh-TW.md)

Should you send your current resume or tailor it for this job? Resume Helper gives your AI agent a way to compare a job posting with your experience, explain what matters, and prepare a separate PDF when a few edits would help.

[Install](#install) · [Ongoing job search](#jobs) · [One job](#try) · [PDF help](#pdf) · [Developer tools](#tools)

## Demo



https://github.com/user-attachments/assets/2a4fa277-2201-4679-af77-924192c44580



<a id="jobs"></a>
## Let your personal assistant prepare resumes as it finds jobs

I already have GPT Dot scanning for openings that match my preferences. I use Resume Helper so that when a new match comes in, I can review the posting and the resume I’d send together.

If you use GPT Dot, Muse, or another personal assistant, start with **the job search you already run**. Your assistant handles monitoring and notifications. To use this workflow, it needs access to the full postings, your private resume files and the [complete Resume Helper skill](#install). PDF generation also requires a workspace that can run the [PDF tools](#pdf).

**Add this to your existing job search instructions**

> Keep monitoring jobs using my current sources, schedule and preferences. For each new match, read the full job description and run Resume Helper’s `prepare-resume-for-job` against my master resume.
>
> If the original fits, tell me to use it. When a small edit would help, you may prepare a separate copy for that role. Start from my master every time. Use only experience I’ve confirmed. If you can’t read the posting or need a fact from me, tell me exactly what’s missing.
>
> Include the company, role, link, fit assessment and resume recommendation in the same notification. For a tailored version, include the changes, edited source, PDF and check results when available. Flag any blocked steps. Leave the application to me.

**What a notification could look like** · [Fictional posting](examples/synthetic/tailor-recommended/job-description.md)

> **Adventure Works ML · Inference Platform Engineer** — Tailored copy recommended.
>
> This role emphasizes production reliability. I’d move your FastAPI on-call work, latency budgets and release checks into the first bullet. Your resume already supports these claims. Did you also operate a model inference endpoint, or only the document search API?

[Agent setup](docs/AGENT_INTEGRATION.md) · [Sample decisions](examples/synthetic/README.md) · [Optional career profile](templates/candidate-profile.template.md) · [Evidence ledger](templates/evidence-ledger.template.md)

<a id="try"></a>
## Try it with one job

1. [Install Resume Helper](#install) in your agent and start a new session in a private workspace.
2. Attach your **resume PDF** and paste the **job description**. A link works if your agent can read the full posting.
3. Copy this prompt. You can start with just the PDF for a general review.

> Use Resume Helper to review my resume for this role. Show me the three most important requirements and quote the experience that supports each one. Tell me whether to use my current PDF, make a small edit, or clarify a gap. Show me the proposed wording before editing.

**Example** · A platform role calls for someone who can run a production service. The candidate already mentions on-call work further down the resume. Moving it into the first bullet makes the match easier to see.

| | Experience bullet |
| --- | --- |
| Before | Built and operated a FastAPI service for internal document search. |
| Suggested | Built and operated a FastAPI document search service, owned on-call support, and managed latency budgets and pre-release regression checks. |

The candidate can substantiate API operations. Experience serving ML models still needs confirmation. [See the sample resume](examples/synthetic/candidate-resume-excerpt.md) and [job posting](examples/synthetic/tailor-recommended/job-description.md).

| Decision | What happens next |
| --- | --- |
| `REUSE_EXISTING` | Your current PDF already covers the important requirements. Use it as is. |
| `TAILOR_RECOMMENDED` | Review the suggested edits. Approve a separate copy with the prompt below. |
| `NEEDS_CANDIDATE_INPUT` | Answer a specific question about your experience or preferences before proceeding. |

**Ready to create the PDF?**

> Apply the approved edits to a copy of my master resume. Use my original LaTeX project if attached. If I provide only a PDF, use the bundled template to compile a baseline PDF with the unchanged master content and wait for my layout approval before tailoring. Compile and check the PDF. Return the edited source, the PDF if available, a short change log and anything I should review. Leave submission to me.

<a id="install"></a>
## Install

Choose one method. Use the latest release for LaTeX tailoring.

Install Python 3.10+ and PyMuPDF **where your agent runs commands**. For a cloud agent, check that its workspace can read your files and run Python.

<details>
<summary>Codex marketplace</summary>

~~~bash
codex plugin marketplace add arthur422tp/resume_helper
codex plugin marketplace list
python -m pip install "PyMuPDF>=1.24,<2"
~~~

In a supported ChatGPT desktop client, open the Plugins Directory, select Resume Helper Marketplace and install Resume Helper. Start a new session in your private resume workspace and select the skill. To refresh the marketplace, use:

~~~bash
codex plugin marketplace upgrade resume-helper-marketplace
~~~

See [Codex plugin documentation](https://developers.openai.com/plugins/build/plugins).

</details>

<details>
<summary>Claude Code marketplace</summary>

~~~bash
claude plugin marketplace add arthur422tp/resume_helper
claude plugin install resume-helper@resume-helper-marketplace
python -m pip install "PyMuPDF>=1.24,<2"
~~~

Use `/resume-helper:resume-audit` or select the installed skill in a new session. See [Claude Code marketplace documentation](https://code.claude.com/docs/en/plugins/marketplaces).

</details>

<details>
<summary>Manual Skill installation (including other agents)</summary>

~~~bash
git clone https://github.com/arthur422tp/resume_helper.git
cd resume_helper
python -m pip install -r requirements.txt
~~~

Install the **entire** `skills/resume-audit/` directory using your host's supported Skill mechanism. Do not copy just SKILL.md; scripts, templates and references are required.

~~~bash
# Codex (user-level)
mkdir -p "$HOME/.agents/skills"
cp -R skills/resume-audit "$HOME/.agents/skills/"

# Claude Code (user-level; alternative)
mkdir -p "$HOME/.claude/skills"
cp -R skills/resume-audit "$HOME/.claude/skills/"
~~~

For a project-only installation, use the equivalent skill directory in your private workspace. For other personal agents, follow their own Skill import process and ensure the complete directory is accessible in their execution environment. To update, pull the latest source and replace the installed Skill; restart or refresh the host as needed. Do not assume cloud agents share local files or installed tools.

</details>

<a id="pdf"></a>
## PDF questions

**Can the agent keep my bold text?** Yes. Include your LaTeX source to preserve existing highlights. During tailoring, the agent can emphasize a short phrase relevant to the role using your existing style. For example, the same bullet might highlight **FastAPI** for a backend role or **regression tests** for a quality role. To keep every highlight fixed, say “Keep my original emphasis exactly.” [See the LaTeX examples](skills/resume-audit/references/inline-emphasis.md)

**Can I keep my layout if I only have a PDF?** A PDF is enough for review, matching and reuse. To keep your layout when editing, include the complete LaTeX project, fonts and images, and name the entry file and compiler. With only a PDF, a new version uses the [bundled A4 template](skills/resume-audit/assets/latex/default.tex), which changes the layout.

**Why did I only get a .tex file?** The compiler, packages or fonts may be missing. The agent checks the environment, attempts authorized setup and tests compilation. If setup is blocked, keep the edited source and use the reported reason to resolve the issue before compiling again. Reviews work without TeX.

**Does PASS mean I can submit?** Check the rendered pages, links and claims yourself. The PDF checks can flag missing text, lost links and overlapping text. Commercial applicant tracking systems (ATS) use their own criteria. Review any `WARN` details. `FAIL` signals a failed check and `NOT RUN` identifies an outstanding check.

**Where should I keep my files?** Store personal information and job materials in a private workspace outside this public repository. The Python scripts process PDFs in the execution environment. Check your agent provider’s settings for cloud processing. [Privacy](PRIVACY.md)

<details>
<summary>PDF tools and fonts</summary>

| Task | Requirements |
| --- | --- |
| Scripted PDF audit | Python 3.10+ and PyMuPDF |
| Independent PDF extraction | Poppler (`pdftotext`), optional for audit; required for a full preflight PASS |
| Default LaTeX PDF generation | XeLaTeX, required packages, Liberation Serif and Noto Sans CJK TC |
| Custom source generation | Original compiler, packages, fonts and assets |

The Skill does not install dependencies automatically at plugin installation time. For authorized PDF generation, the agent must inspect its actual environment and attempt installation of missing dependencies with existing permission or request approval, then verify compilation. Audit-only and reuse tasks do not require TeX.

For example, on Debian/Ubuntu, an authorized administrator can install the typical default toolchain:

~~~bash
sudo apt-get update
sudo apt-get install -y texlive-xetex texlive-latex-recommended texlive-lang-chinese fonts-liberation fonts-noto-cjk poppler-utils
~~~

Install only what is missing. Package availability varies; macOS and Windows use their supported TeX distribution and font setup. See [TeX environment setup](skills/resume-audit/references/tex-environment.md) for checks and smoke compilation. If installation is blocked, return the edited .tex with the actual blocker; do not replace LaTeX with Markdown or another renderer.

</details>

<a id="tools"></a>
## Developer tools

[All review modes](skills/resume-audit/SKILL.md) · [Validation rules](docs/invariants.md)

<details>
<summary>Run PDF checks, compilation and tests directly</summary>

[Cross-version fact review](skills/resume-audit/references/fact-review.md) compares approved wording across resume versions, checks protected dates and measurements, and flags changes for semantic review. It runs locally and is optional.

For authorized tailoring, the [structured build guide](skills/resume-audit/references/structured-build.md) shows how to edit individual bullets in an approved default template, derive the full reference text and links, and run compilation and checks from one private manifest. Custom LaTeX projects can use the runner with a separately prepared reference.

From the repository root:

~~~bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-term "AI Engineer" --target-term Kubernetes
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-link-pair "example.com/profile" "https://example.com/profile"
python skills/resume-audit/scripts/audit_pdf.py diff old.pdf new.pdf --term Python
~~~

`--expected-term` is a verified visible phrase; `--target-term` is a JD keyword. Use `--include-text` or `--include-links` only when necessary because output can contain personal data. With `--include-text`, the audit includes the raw extraction and adds sorted or Poppler text when its comparison produces a warning. Use `--include-all-text` to request every available extraction. Link checks run offline.

For `--expected-link-pair`, pass the exact text visible on the page first and the destination URL second. `validate_generated_pdf.py` automatically checks label and URL pairs from the baseline PDF, so you can omit those pairs.

For a trusted, candidate-populated copy of the bundled LaTeX template in an isolated workspace:

~~~bash
python skills/resume-audit/scripts/check_template_lock.py skills/resume-audit/assets/latex/default.tex ./jobs/example/resume.tex
python skills/resume-audit/scripts/render_latex_resume.py ./jobs/example/resume.tex ./jobs/example/resume.pdf --engine xelatex --trusted-source
python skills/resume-audit/scripts/validate_generated_pdf.py ./jobs/example/resume.pdf --baseline ./jobs/example/baseline.pdf --expected-text ./jobs/example/intended-text.txt
python skills/resume-audit/scripts/audit_pdf.py check ./jobs/example/resume.pdf
~~~

Even if all automated checks pass, inspect every rendered page and compare fonts, spacing and layout with the baseline.

Build the baseline from the unchanged master content in the bundled template. Compare content and links with the master PDF and obtain layout approval before using the baseline for tailoring. If the gate's `pdf_geometry` check warns, run `visual_qa.py` on the generated PDF to inspect the individual issues. The expected-text file must contain the intended complete visible text, independently prepared from candidate content, not extracted from the generated PDF. For custom LaTeX, compare the two main `.tex` files with `check_template_lock.py` and review the full project diff. Pass `--check-baseline-numbers` to report additional numeric tokens without changing the gate result. TeX is executable input; `--trusted-source` is not a sandbox. See [PDF quality gate](skills/resume-audit/references/pdf-quality-gate.md) and [layout preservation](skills/resume-audit/references/layout-preservation.md). The quality gate exits 0 on PASS, 1 on WARN/FAIL, 2 on execution failure; audit diagnostics may return 0 with warnings.

The benchmark times Python text matching and PDF checks. Model generation and LaTeX compilation are outside its scope.

~~~bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python benchmarks/pdf.py
~~~

CI tests Python 3.10 and 3.12 with synthetic fixtures. The full suite requires the [complete template toolchain](skills/resume-audit/references/tex-environment.md), including xeCJK, Liberation Serif, Noto Sans CJK TC and Poppler. For contributions and distribution, see [Publishing](docs/PUBLISHING.md), [Product direction](docs/PRODUCT_DIRECTION.md), [Privacy](PRIVACY.md) and [Releases](https://github.com/arthur422tp/resume_helper/releases).

</details>

Resume Helper is licensed under **AGPL-3.0-only**. See [LICENSE](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md) for PyMuPDF licensing and the adapted MIT LaTeX template. Dependencies and fonts are installed separately.
