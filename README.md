# Resume Helper

**English** | [繁體中文](README.zh-TW.md)

**One master resume. Small, evidence-based revisions for the jobs your AI agent finds.**

Resume Helper is an [Agent Skill](https://agentskills.io/specification) for personal AI agents, Codex, Claude Code and other compatible hosts. It helps your agent review your resume, match actual job requirements to your experience, decide whether tailoring is worthwhile, and produce a validated job-specific resume without overwriting your master.

No separate application server, database, MCP server or LLM API key is required. Your existing agent provides the reasoning and job-search capabilities; Resume Helper provides resume-specific instructions, templates and deterministic PDF diagnostics.

> **Version note:** This README describes the current development source on main. The published v0.3.0 archive predates the LaTeX tailoring workflow. Use the latest main for the features below; native host installation and execution depend on the host's capabilities.

## 1. Use with your personal job-search agent

Already using an agent to search or monitor openings? This is the primary workflow. You do not need to manually copy each job description into a new conversation.

Give your agent access to the complete Skill, your master resume PDF and your job preferences in a private workspace. Optionally provide your original LaTeX project, career profile and evidence ledger. The host agent retrieves jobs using its own tools; it passes each relevant job's actual description and candidate context to Resume Helper.

~~~mermaid
flowchart TD
    A[Personal agent discovers a relevant job] --> B[Resume Helper: prepare-resume-for-job]
    C[Master resume and verified career context] --> B
    B --> D{Resume action}
    D -->|REUSE_EXISTING| E[Keep original PDF]
    D -->|TAILOR_RECOMMENDED| F[Authorized light revision of a copy]
    D -->|NEEDS_CANDIDATE_INPUT| G[Ask about material gaps]
    F --> H[Original LaTeX or bundled template]
    H --> I[Compile and validate]
    I --> J[Return source PDF and changes]
    E --> K[Present original for review]
    J --> L[Human approval before submission]
    K --> L
~~~

### Example instruction for your agent

~~~text
Whenever you find a job matching my preferences, use Resume Helper
to compare its actual job description with my master resume.
If the original is suitable, keep it unchanged.
If a small, truthful revision would materially improve relevance,
you may prepare a separate tailored copy using my own LaTeX source
if provided, or the bundled template otherwise.
Use only verified experience. Ask me about material evidence gaps.
Check and install missing TeX dependencies if authorized, compile,
validate, and show the job link, fit assessment, changes and resume files.
Never overwrite my master resume or submit without my approval.
~~~

Use this instruction in an existing job-search routine or scheduled workflow if your host supports it. Resume Helper does **not** independently discover jobs, run a scheduler, maintain long-term personal memory, or submit applications. The host must provide the retrieved job description, workspace access, context and permissions.

### What tailoring means

Make the smallest useful change: emphasize relevant experience, adjust the headline, reorder bullets, refine wording or select supported skills. Do not invent qualifications, metrics, responsibilities or outcomes. A well-matched resume is reused, not rewritten for every opening. Every tailored version starts from the approved master rather than accumulating changes from previous applications.

| Decision | Result |
| --- | --- |
| REUSE_EXISTING | Keep the original PDF unchanged |
| TAILOR_RECOMMENDED | Explain useful changes; produce a separate version when authorized |
| NEEDS_CANDIDATE_INPUT | Ask for material missing evidence or preferences |

See [Agent integration](docs/AGENT_INTEGRATION.md) and [synthetic decision examples](examples/synthetic/README.md).

## 2. Install

Choose marketplace installation or manual Skill installation, not both. These are community marketplace configurations, not a claim of official directory approval.

### Codex marketplace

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

### Claude Code marketplace

~~~bash
claude plugin marketplace add arthur422tp/resume_helper
claude plugin install resume-helper@resume-helper-marketplace
python -m pip install "PyMuPDF>=1.24,<2"
~~~

Use `/resume-helper:resume-audit` or select the installed skill in a new session. See [Claude Code marketplace documentation](https://code.claude.com/docs/en/plugins/marketplaces).

### Manual Skill installation (including other agents)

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

### Runtime requirements

| Task | Requirements |
| --- | --- |
| Scripted PDF audit | Python 3.10+ and PyMuPDF |
| Independent PDF extraction | Poppler (`pdftotext`), optional for audit; recommended for final PDF preflight |
| Default LaTeX PDF generation | XeLaTeX, required packages, Liberation Serif and Noto Sans CJK TC |
| Custom source generation | Original compiler, packages, fonts and assets |

The Skill does not install dependencies automatically at plugin installation time. For authorized PDF generation, the agent must inspect its actual environment and attempt installation of missing dependencies with existing permission or request approval, then verify compilation. Audit-only and reuse tasks do not require TeX.

For example, on Debian/Ubuntu, an authorized administrator can install the typical default toolchain:

~~~bash
sudo apt-get update
sudo apt-get install -y texlive-xetex texlive-latex-recommended texlive-lang-chinese fonts-liberation fonts-noto-cjk poppler-utils
~~~

Install only what is missing. Package availability varies; macOS and Windows use their supported TeX distribution and font setup. See [TeX environment setup](skills/resume-audit/references/tex-environment.md) for checks and smoke compilation. If installation is blocked, return the edited .tex with the actual blocker; do not replace LaTeX with Markdown or another renderer.

## 3. Use directly, without job monitoring

| Goal | Provide | Output |
| --- | --- | --- |
| Audit a resume | PDF | Prioritized findings and fixes |
| Match one job | PDF + JD | Requirement/evidence map and recommendation |
| Generate a tailored resume | PDF + JD | Edited source and PDF if compilation and validation succeed |
| Preserve your own layout | PDF + JD + original source project | Content-only changes to a copy using original tools |
| Compare versions | Old PDF + new PDF | Parser/content regression findings |

**Audit only**

~~~text
Use Resume Helper to audit resume.pdf for AI Engineer roles.
Run the PDF diagnostics and flag only material issues.
Do not edit or regenerate the resume.
~~~

**Tailor to one job**

~~~text
Use Resume Helper to compare resume.pdf with job-description.md.
If tailoring is worthwhile, prepare a separate tailored resume.
Use the default LaTeX template, compile and validate the result.
Return the source, PDF if generated, and change log.
Do not overwrite the original or submit an application.
~~~

**Use your own LaTeX**

~~~text
My original LaTeX project is in ./resume-source/ (entrypoint: resume.tex).
Tailor the resume to job-description.md. Preserve fonts, macros,
geometry and the original compiler. Edit a copy and validate the PDF.
~~~

Other supported modes: `quick-review`, `full-audit`, `ats-check`, `regression-check`, `jd-match`, `market-review`, `targeted-revision`, `prepare-resume-for-job`. See [SKILL.md](skills/resume-audit/SKILL.md) for details. Natural-language requests are sufficient when the host supports Skill discovery.

## 4. Resume source and layout

You do not need to know LaTeX. For authorized generation without a custom source, the Skill uses the bundled single-file [default.tex](skills/resume-audit/assets/latex/default.tex) (A4, XeLaTeX, English/Chinese fonts). It copies the file, replaces fictional content with your verified facts, and checks that the protected style region is unchanged.

If you supply your own LaTeX project, it takes priority. The agent should preserve its preamble, macros, fonts, geometry and engine, and review the source diff. Other original formats are allowed only when explicitly selected and their original toolchain is available. The default template is a new layout, not a faithful reconstruction of an arbitrary PDF; provide the original source if exact layout preservation matters.

When compilation cannot be completed, the agent returns the edited source and reports NOT RUN or FAIL. It must not silently substitute a different font or renderer. Markdown rendering is only for explicitly requested draft previews.

A suggested private workspace (not a required directory structure):

~~~text
private-resume-workspace/
  candidate/
    master-resume.pdf
    source/resume.tex         # optional; include all project assets
    candidate-profile.md     # optional
    evidence-ledger.md       # optional
  jobs/
    example-company-role/
      job-description.md
      resume.tex
      resume.pdf
      audit-report.md
~~~

Optional blank templates: [candidate profile](templates/candidate-profile.template.md), [evidence ledger](templates/evidence-ledger.template.md). Keep real files outside this public repository.

## 5. Validation and deliverables

The agent combines evidence-based review with local deterministic checks:

| Check | Scope |
| --- | --- |
| PDF text and parser fidelity | PyMuPDF raw/sorted extraction, optional Poppler, Unicode and token-order warnings |
| Keyword coverage | Expected visible phrases vs. target JD terms; missing JD terms are not parser failures |
| Links and content regression | Offline URI checks and comparison with the master |
| Template lock | Protected bytes of the bundled LaTeX template; source diff review for custom projects |
| PDF quality gate | Expected text, independent extraction, URI retention, font inventory and embedding, page count/dimensions, geometry |
| Visual and evidence review | Agent/human checks of actual rendered pages and supported claims |

Expect a decision, supporting evidence and unresolved gaps, actual source and compiler result, validation statuses, change log and artifact paths where available. PASS / WARN / FAIL / NOT RUN describe checked scopes only; a parser or geometry PASS is not proof of visual quality or ATS acceptance. Full automated visual/layout equivalence is not implemented. The agent must obtain human approval before submission.

## 6. Run scripts directly (optional)

From the repository root:

~~~bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-term "AI Engineer" --target-term Kubernetes
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-link "Portfolio=https://example.com/profile"
python skills/resume-audit/scripts/audit_pdf.py diff old.pdf new.pdf --term Python
~~~

`--expected-term` is a verified visible phrase; `--target-term` is a JD keyword. Use `--include-text` or `--include-links` only when necessary because output can contain personal data. Link checks are offline, not reachability tests.

For a trusted, candidate-populated copy of the bundled LaTeX template in an isolated workspace:

~~~bash
python skills/resume-audit/scripts/check_template_lock.py skills/resume-audit/assets/latex/default.tex ./jobs/example/resume.tex
python skills/resume-audit/scripts/render_latex_resume.py ./jobs/example/resume.tex ./jobs/example/resume.pdf --engine xelatex --trusted-source
python skills/resume-audit/scripts/validate_generated_pdf.py ./jobs/example/resume.pdf --baseline ./master.pdf --expected-text ./jobs/example/intended-text.txt
python skills/resume-audit/scripts/visual_qa.py ./jobs/example/resume.pdf
~~~

The expected-text file must contain the intended complete visible text, independently prepared from candidate content, not extracted from the generated PDF. For custom source, review its source diff instead of the default template lock. TeX is executable input; `--trusted-source` is not a sandbox. See [PDF quality gate](skills/resume-audit/references/pdf-quality-gate.md) and [layout preservation](skills/resume-audit/references/layout-preservation.md). The quality gate exits 0 on PASS, 1 on WARN/FAIL, 2 on execution failure; audit diagnostics may return 0 with warnings.

## 7. Privacy, limitations and development

- The bundled Python diagnostics do not upload resumes. Your host may process data in a cloud environment; review its data settings and permissions.
- Never commit personal resumes, confidential JDs, evidence ledgers or private outputs to this public repository.
- No commercial ATS scoring, guaranteed hiring outcome, arbitrary PDF reconstruction or automatic application submission.
- Skill compliance depends on the host; CI is not proof of native client or end-to-end agent behavior.

~~~bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python benchmarks/pdf.py
~~~

CI tests Python 3.10 and 3.12 with synthetic fixtures; the full suite requires XeLaTeX and Poppler pdftotext. For contributions and distribution, see [Publishing](docs/PUBLISHING.md), [Product direction](docs/PRODUCT_DIRECTION.md), [Privacy](PRIVACY.md) and [Releases](https://github.com/arthur422tp/resume_helper/releases).

Resume Helper is licensed under **AGPL-3.0-only**. See [LICENSE](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md) for PyMuPDF licensing and the adapted MIT LaTeX template. Dependencies and fonts are installed separately.
