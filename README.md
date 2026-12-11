# Resume Helper

**English** | [繁體中文](README.zh-TW.md)

**Audit your resume with evidence, not an opaque ATS score.**

Resume Helper is a reusable [Agent Skill](https://agentskills.io/specification) for Codex, Claude Code, and other compatible agents. It combines deterministic PDF diagnostics with agent-guided resume review, job-description matching, and version comparison.

No application server, database, framework, or separate LLM API key is required. The agent supplies the reasoning; the bundled Python script supplies reproducible diagnostics.

## Quick start: choose your task

Install the Skill using one of the methods below. Give your agent the complete installed Skill directory and your resume in a private workspace; do not upload personal files to this public repository.

| Your goal | Files to provide | Result |
| --- | --- | --- |
| Audit a resume | PDF | Findings and actionable fixes; no TeX needed |
| Match a job | PDF + job description | Evidence-based reuse or tailor recommendation |
| Generate a tailored resume | PDF + job description | Edited .tex and compiled PDF when the toolchain and validation succeed |
| Keep your own layout | PDF + job description + your .tex project and assets | Edited copy using your original style and engine |

**1. Audit only**

~~~text
Use Resume Helper to audit resume.pdf for AI Engineer roles.
Run the PDF diagnostics and recommend only material changes.
Do not edit or regenerate the resume.
~~~

**2. Generate a tailored resume using the default template**

~~~text
Use Resume Helper to compare resume.pdf with job-description.md.
If tailoring is worthwhile, use the bundled default LaTeX template,
prepare the edited .tex, install missing compiler/packages/fonts if authorized,
compile and validate the PDF. Keep the original unchanged.
Show the source, PDF and validation report. Do not submit an application.
~~~

**3. Use your own LaTeX template**

~~~text
Use Resume Helper to tailor resume.pdf to job-description.md.
My original LaTeX project is in ./resume-source/ (entrypoint: resume.tex).
Preserve its fonts, macros, geometry and original compiler.
Edit a job-specific copy, compile and validate it, and return the source and PDF.
~~~

For PDF-only generation the default is [default.tex](skills/resume-audit/assets/latex/default.tex). You do not need to know LaTeX or supply a template. If you want to preserve a different existing design, provide its source. The agent must check TeX dependencies and attempt authorized installation before declaring compilation blocked. If installation is not possible, it must still return the edited .tex, not a PDF produced by another renderer. See [TeX setup](skills/resume-audit/references/tex-environment.md).

## What it does

| Capability | Approach |
| --- | --- |
| ATS compatibility | Extract PDF text in multiple orders; optionally cross-check Poppler |
| Parser fidelity | Check visibly present phrases, suspicious Unicode, and token-order/content differences |
| Keyword coverage | Report literal target terms as PRESENT, MIXED, or ABSENT independently of parser status |
| Hyperlink inspection | Inspect annotations and expected URL targets offline |
| Resume regression | Compare two PDF versions and identify meaningful changes |
| Evidence review | Distinguish supported experience, partial evidence, and unknowns |
| JD matching | Map individual job requirements to candidate evidence |
| Targeted revisions | Suggest accurate changes only when justified |
| Resume generation | Default or custom LaTeX source, template lock/source diff, PDF quality gate and visual review |

**What it does not do:** reproduce a commercial ATS's ranking, predict acceptance rates, fabricate achievements, or rewrite a good resume just to increase a score.

## Install as a plugin (recommended for marketplace users)

Resume Helper includes a custom GitHub-backed marketplace for Codex and Claude Code. This is not an official directory listing. The repository is public; official directory approval is separate from this community marketplace. Choose marketplace installation **or** manual skill installation to avoid duplicate skill entries.

### Codex marketplace

In your terminal:

```bash
codex plugin marketplace add arthur422tp/resume_helper
codex plugin marketplace list
python -m pip install "PyMuPDF>=1.24,<2"
```

Open or restart the ChatGPT desktop app, open Plugins Directory, select **Resume Helper Marketplace**, and install **Resume Helper**. In a new Codex session opened in your private resume workspace, select the installed skill via the skill picker or ask:

```text
Use Resume Helper to audit ./resume.pdf.
Run the bundled PDF diagnostics and show only material issues.
```

For updates, run `codex plugin marketplace upgrade resume-helper-marketplace` and refresh the installed plugin. Local development: clone this repository and run `codex plugin marketplace add .` from the repository root instead. See [OpenAI packaging documentation](https://developers.openai.com/plugins/build/plugins).

### Claude Code marketplace

In your terminal:

```bash
claude plugin marketplace add arthur422tp/resume_helper
claude plugin install resume-helper@resume-helper-marketplace
python -m pip install "PyMuPDF>=1.24,<2"
```

Start a new Claude Code session in your private resume workspace:

```text
/resume-helper:resume-audit Audit ./resume.pdf against ./job-description.txt.
Identify supported requirements and unresolved gaps.
```

Use `claude plugin list` to inspect installed plugins. Update through Claude Code's plugin manager. For local development, clone the repository and use `claude plugin marketplace add .` from its root. See [Claude Code marketplace documentation](https://code.claude.com/docs/en/plugin-marketplaces).

Marketplace installation does not automatically install Python dependencies. Install them into the interpreter available to the agent and approve only the local file and script permissions needed. If unavailable, the skill must report scripted checks as NOT RUN.

## Manual installation / quick start

Requirements: Git, Python 3.10+, and an existing Codex or Claude Code installation for agent-assisted review. For script-only use, an agent is not required.

Clone the repository and install the PDF dependency:

```bash
git clone https://github.com/arthur422tp/resume_helper.git
cd resume_helper
python -m pip install -r requirements.txt
```

Use a virtual environment if preferred; ensure the agent runs the same Python interpreter in which PyMuPDF is installed. Poppler (`pdftotext`) is optional for independent extraction:

```bash
# macOS (Homebrew)
brew install poppler

# Debian / Ubuntu
sudo apt-get install poppler-utils
```

### Option A: Codex

From the cloned repository, copy the entire skill directory to your user-level skills folder:

```bash
mkdir -p "$HOME/.agents/skills"
cp -R skills/resume-audit "$HOME/.agents/skills/"
```

For project-only installation, copy it into `.agents/skills/` inside your **resume workspace** instead. Do not copy only SKILL.md: the supporting script, references, and report template are part of the skill.

Start Codex in a directory containing your private resume files. Use `$resume-audit` explicitly (or select it via `/skills`):

```text
$resume-audit Perform a full audit of ./resume.pdf for AI Engineer roles.
Run the PDF diagnostics. Separate parser warnings from content gaps.
Do not edit the resume; tell me if the current version is sufficient.
```

Alternatively, ask in natural language: "Audit my resume using the resume-audit skill." Codex can discover relevant installed skills automatically. If it does not discover the skill, restart the session and check its directory.

Official guide: [Codex / ChatGPT skills](https://developers.openai.com/codex/skills).

### Option B: Claude Code

From the cloned repository:

```bash
mkdir -p "$HOME/.claude/skills"
cp -R skills/resume-audit "$HOME/.claude/skills/"
```

For project-only installation, copy the skill into `.claude/skills/` inside your resume workspace instead.

Start Claude Code in your private resume workspace and invoke the skill:

```text
/resume-audit Audit ./resume.pdf against ./job-description.txt.
Show each requirement, supporting evidence, and unresolved gaps.
Do not invent skills or achievements. Suggest changes only if useful.
```

Claude can also select the skill from an ordinary natural-language request. Follow the client's permission prompts for file reads and local script execution.

Official guide: [Claude Code skills](https://code.claude.com/docs/en/skills).

### Installation notes

The shell examples above target macOS/Linux/WSL. On Windows, copy the folder with File Explorer or PowerShell into the corresponding user/project directory. Restart the agent if the installed skill does not appear. To update, pull the repository and replace the installed skill folder with the new version (preserve any personal customizations separately).

These manual instructions install a standalone skill rather than the marketplace plugin. For cloud agents, the skill, input files, Python dependencies, and permission to run scripts must exist in that agent's execution environment. If scripts are unavailable, ask for manual review and explicit NOT RUN results for unavailable checks.

## How to talk to your agent

Provide the input files, target role or job description, and desired output. You do not need to specify every step in the workflow.

| Mode | Example request |
| --- | --- |
| `quick-review` | Quickly review resume.pdf and identify only substantive problems. |
| `full-audit` | Audit resume.pdf for AI Engineer roles, including parsing, evidence, and readability. |
| `ats-check` | Check resume.pdf for text-layer issues, merged words, and incorrect hyperlinks. |
| `regression-check` | Compare old.pdf and new.pdf. Flag meaningful evidence lost or unsupported claims added. |
| `jd-match` | Match resume.pdf to job-description.txt. Separate required and preferred qualifications. |
| `market-review` | Compare my resume to these dated job postings. Distinguish missing keywords from learning gaps. |
| `targeted-revision` | Suggest a truthful version tailored to this JD. Keep the original unchanged. |
| `prepare-resume-for-job` | For this job, decide REUSE_EXISTING, TAILOR_RECOMMENDED, or NEEDS_CANDIDATE_INPUT. Preserve the master resume. |

For standalone skills, prefix requests with `$resume-audit` in Codex or `/resume-audit` in Claude Code. For marketplace installations, select the installed skill in Codex or use `/resume-helper:resume-audit` in Claude Code.

Chinese prompts work as well:

```text
請完整稽核 ./resume.pdf，以 AI／LLM Engineer 為目標。
實際執行 PDF 文字層檢查，區分 ATS 解析異常與技術關鍵字缺漏。
根據履歷證據評估技術描述；如果沒有實質問題，就維持現有版本。
```

### What the agent returns

An evidence-based report identifies the scope, tools executed, findings, supporting evidence, and prioritized recommendations. It marks relevant dimensions PASS, WARN, FAIL, or NOT RUN; informational diagnostics need not raise the overall status.

Example (illustrative, not a real applicant):

| Dimension | Finding | Action |
| --- | --- | --- |
| Parser fidelity | Visible "AI Engineer" appears as "AIEngineer" in extraction | Inspect and repair the PDF text layer |
| Target vocabulary | "Kubernetes" absent | Confirm actual experience; do not add blindly |
| Hyperlinks | Expected profile target differs from embedded URI | Verify which target is correct |
| JD matching | Requirement has no supporting evidence in supplied files | Mark UNVERIFIED, not "candidate lacks the skill" |

See the [report template](skills/resume-audit/assets/audit-report-template.md) and [review rubric](skills/resume-audit/references/review-rubric.md).

## Use the deterministic script without an agent

Run from the cloned repository root:

```bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf \
  --expected-term "AI Engineer" \
  --target-term Kubernetes
```

- `--expected-term`: a phrase you have confirmed is visible in the document. Missing matches raise a parser warning pending inspection.
- `--target-term`: a role-specific or JD term. Absence is a coverage observation, not a parsing failure.
- `--term`: backward-compatible alias for `check --expected-term`.
- `--include-text`: include extracted text in JSON when needed for review.

Inspect link targets against known values:

```bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf \
  --expected-link 'LinkedIn=https://example.com/profile' \
  --include-links
```

Links are checked for basic syntax and literal equality, not reachability. The example URL is a placeholder; replace it with your verified profile URL. Actual link labels and targets are omitted by default.

Compare two versions:

```bash
python skills/resume-audit/scripts/audit_pdf.py diff old.pdf new.pdf \
  --term Python --term RAG
```

For authorized new resume production, use the candidate's own LaTeX source or the bundled `skills/resume-audit/assets/latex/default.tex`. A user-selected original non-LaTeX source is allowed only with its verified toolchain. If XeLaTeX or required fonts/packages are missing, follow [TeX setup](skills/resume-audit/references/tex-environment.md) and attempt authorized installation. If setup remains blocked, deliver the edited `.tex` and report PDF production NOT RUN; never substitute Markdown, HTML or PyMuPDF layout. See [authoring rules](skills/resume-audit/references/authoring-and-pdf.md).

### Compile a LaTeX resume directly (optional)

For a trusted default-template copy, first fill the editable region with verified candidate content and replace all examples. Run from the repository root, in an isolated environment with an installed TeX toolchain:

~~~bash
python skills/resume-audit/scripts/check_template_lock.py skills/resume-audit/assets/latex/default.tex ./jobs/example/resume.tex
python skills/resume-audit/scripts/render_latex_resume.py ./jobs/example/resume.tex ./jobs/example/resume.pdf --engine xelatex --trusted-source
python skills/resume-audit/scripts/validate_generated_pdf.py ./jobs/example/resume.pdf --baseline ./master.pdf --expected-text ./jobs/example/intended-text.txt
~~~

The intended-text file contains the complete expected visible text, independently prepared from candidate content, not extracted from the generated PDF. See the [quality gate](skills/resume-audit/references/pdf-quality-gate.md). For custom source, skip the bundled template lock, review its source diff and use the original engine. Visual inspection and user approval are still required.

Legacy Markdown preview only (explicitly requested drafts, never a final resume):

```bash
python skills/resume-audit/scripts/render_markdown_resume.py ./jobs/example/resume.md ./jobs/example/resume.pdf
python skills/resume-audit/scripts/visual_qa.py ./jobs/example/resume.pdf
```

The scripts return JSON. Exit code 0 means execution completed, even if diagnostics contain WARN; exit code 2 means execution failed. Use the JSON status to interpret findings. The diff command outputs extracted line differences and literal term changes, not a semantic verdict. Text extraction alone is not proof of correct visual layout.

## How it works

```mermaid
flowchart LR
    A[Resume PDF] --> B[Local PDF diagnostics]
    A --> C[Agent evidence review]
    D[Optional JD or previous version] --> C
    B --> E[Structured findings]
    C --> E
    E --> F[Prioritized audit report]
    F --> G{Material issue?}
    G -->|Yes| H[Targeted suggestions]
    G -->|No| I[Retain current version]
```

```text
resume_helper/
├── README.md
├── README.zh-TW.md
├── plugin.json
├── .codex-plugin/plugin.json
├── .agents/plugins/marketplace.json
├── .claude-plugin/
├── assets/
├── docs/
│   ├── PUBLISHING.md
│   ├── PRODUCT_DIRECTION.md
│   ├── PRODUCT_DIRECTION.zh-TW.md
│   ├── AGENT_INTEGRATION.md
│   ├── AGENT_INTEGRATION.zh-TW.md
│   └── CANDIDATE_DATA_MODEL.md
├── templates/
│   ├── candidate-profile.template.md
│   └── evidence-ledger.template.md
├── examples/synthetic/
├── skills/resume-audit/
│   ├── SKILL.md
│   ├── scripts/audit_pdf.py
│   ├── references/
│   └── assets/audit-report-template.md
└── tests/test_audit_pdf.py
```

The skill loads the relevant reference files as needed. The Python script owns deterministic extraction and diagnostics; the agent interprets results, evaluates evidence, and recommends changes. No commercial ATS simulation is implied.

## Product direction: PDF-first, agent-native workflow

Resume Helper is designed to be invoked by an existing personal agent. PDF is the default resume input and final delivery format; editable sources are optional authoring inputs. The agent owns job discovery and application coordination, while Resume Helper handles evidence-based matching, the reuse-vs-tailor decision, and resume validation.

The current development branch implements LaTeX source preparation rules, a compiler helper, template lock and PDF preflight. Visual inspection still requires an agent or human. The published v0.3.0 archive predates these changes; use the latest main after merge for the workflow above.

- [Product direction and PDF-first principles](docs/PRODUCT_DIRECTION.md)
- [Agent integration contract](docs/AGENT_INTEGRATION.md)
- [Candidate data model and private-workspace templates](docs/CANDIDATE_DATA_MODEL.md)

## Privacy and limitations

- The bundled Python script runs locally and does not make network requests. Agent-assisted review may send resume content to the model provider or execute in a cloud environment; follow your provider's data settings and use a local/private workspace for sensitive files.
- Do not commit real resumes, personal profiles, confidential job descriptions, or audit outputs to this repository. Use synthetic documents when filing bugs.
- Text and link output can include personally identifiable information; enable detailed output only when necessary. Version diff output includes resume text.
- PDF is the scripted audit format; LaTeX is the default generation format. DOCX/text can be reviewed manually if the agent has suitable tools. Image-only documents may need separate OCR.
- Token reorder and exact phrase checks are heuristics; CJK, punctuation, aliases, line breaks, and layout can create false positives. Inspect rendered pages before declaring a defect.
- Missing JD evidence is not proof of missing ability. No universal ATS score, guaranteed compatibility, or hiring probability is provided.

## Development

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The tests generate synthetic PDFs and cover extraction, term matching, token reordering, hyperlink inspection, and version diffs. The GitHub Actions workflow is configured for Python 3.10 and 3.12.

The current package and skill version is **0.3.0**. Contributions and issue reports should include reproducible, anonymized or synthetic examples. Keep candidate-specific knowledge outside the skill.

For packaging and official submission instructions, see [Publishing](docs/PUBLISHING.md). For privacy information, see [Privacy](PRIVACY.md).

## Releases

See [GitHub Releases](https://github.com/arthur422tp/resume_helper/releases) for versioned source and, when published, the OpenAI submission ZIP. The ZIP contains only the tracked plugin manifest, assets, skill, dependency declaration, and documentation/license files.

## License

Resume Helper is licensed under **AGPL-3.0-only**. See [LICENSE](LICENSE) and [third-party dependency notices](THIRD_PARTY_NOTICES.md). PyMuPDF is available under AGPL v3 or a separate commercial license; dependencies are installed separately and are not bundled in the plugin archive. Review applicable obligations before redistributing or offering modified versions as a network service.
