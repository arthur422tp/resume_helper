# Resume Helper

An Agent Skill for evidence-based resume auditing, ATS compatibility checks, version comparison, and job-description alignment.

## Usage

The portable skill is [resume-audit](skills/resume-audit/SKILL.md). Install or copy the entire `skills/resume-audit/` directory into your Agent Skills-compatible client's skill directory, following that client's instructions. In environments without native skills, provide SKILL.md and the relevant reference files and run the script when a Python environment is available. Simply uploading a file does not install a skill.

Example requests:

- Audit this resume for ATS compatibility and substantive issues.
- Compare these two resume versions and identify lost evidence.
- Match this resume against this job description; distinguish missing evidence from missing skills.
- 幫我檢查新版履歷；如果沒有實質問題，不用硬改。

## Local deterministic checks

Python 3.10+; no API key or network needed at runtime.

```bash
python -m pip install -r requirements.txt
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --include-text --term Python --term "AI/ML Engineer"
python skills/resume-audit/scripts/audit_pdf.py diff old.pdf new.pdf --term Python --term LangGraph
python -m unittest discover -s tests -v
```

Optional: install Poppler (pdftotext) for independent extraction. The check emits JSON; exit status 0 means the operation completed, 2 means input/extraction failure. WARN/FAIL findings are in JSON, not exit codes. PDF text and diff content may contain personal data: keep outputs local and avoid committing them. Do not upload real resumes, JD data, or personal profiles into this repository.

## Design

Deterministic scripts extract text in two PyMuPDF orders, optionally cross-check Poppler, identify suspicious characters, check explicitly provided terms, and show line-level changes. The agent evaluates visual layout, evidence, technical accuracy, human readability, and JD requirements using the references. A missing tool, OCR need, or missing prior version is reported, never silently passed. There is no proprietary ATS emulator, hiring probability, or generic ATS score.

V0.1.0: PDF is the only scripted input; DOCX/plain text can be reviewed manually with appropriate tools. No automated market scraping, embeddings, or rewrite loop. The skill is generic; candidate-specific facts and preferences stay outside the repository.

[Agent Skills specification](https://agentskills.io/specification)
