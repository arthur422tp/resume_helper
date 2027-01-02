# Product direction: PDF-first, agent-native resume management

**Status:** Current functionality and future design direction. v0.6.0 supports resume audit, job matching, structured bullet edits for the populated default template, authorized LaTeX builds and cross-version evidence review.

## 1. Product goal

Resume Helper should evolve from a resume-audit skill into a reusable resume-management capability that a user's existing personal agent can invoke during a job-search workflow.

The personal agent remains the user's primary assistant. It discovers jobs, understands preferences, maintains broader context, and coordinates the application process. Resume Helper provides the focused capability to evaluate a job against candidate evidence, decide whether tailoring is worthwhile, prepare a truthful resume when appropriate, and validate the resulting PDF.

The product is **agent-native and skill-first**. It does not require a dedicated application server, hosted database, SaaS account, or MCP server. An MCP/API integration may be considered later only if real usage demonstrates a need for shared state or capabilities that a local skill cannot provide.

## 2. Core principles

1. **PDF-first delivery:** PDF is the default resume interchange and submission artifact.
2. **Evidence before persuasion:** Every material claim must be supported by candidate-provided or verified evidence.
3. **Tailor only when beneficial:** Reuse the existing resume when changes would not materially improve relevance, clarity, or evidence visibility.
4. **Preserve the source:** Never overwrite the user's master resume or previous tailored versions.
5. **Separate facts from presentation:** Candidate facts are maintained independently from role-specific resume wording.
6. **Report uncertainty:** Missing evidence is UNVERIFIED, not proof that the candidate lacks the skill.
7. **Human approval before consequential actions:** The agent may prepare an application package, but must not submit an application or disclose personal data without explicit user approval.
8. **Honest validation:** A check that could not be run is NOT RUN; a heuristic warning is not represented as a deterministic failure.

## 3. PDF-first does not mean PDF-only editing

PDF is the preferred input and the default final output. It is the portable artifact that the candidate reviews and submits.

However, PDF is a presentation format, not a reliable authoring format. Resume Helper must not attempt to patch PDF text in place as its normal editing strategy.

| Layer | Preferred representation | Purpose |
| --- | --- | --- |
| Candidate facts | Private Markdown / structured data | Stable profile, preferences, evidence and provenance |
| Master resume | PDF, optionally accompanied by an editable source | Candidate-approved baseline and visual reference |
| Authoring source | Existing LaTeX, DOCX, Markdown or another supported template | Controlled content and layout changes |
| Final resume | PDF | Review, archival and job application submission |
| Audit output | Markdown plus structured JSON where useful | Explain decisions, evidence and validation results |

### Input and authoring rules

- A user may provide only a PDF. Resume Helper must still be able to audit it and match it to a job description.
- If tailoring is not materially beneficial, reuse the original PDF unchanged.
- If tailoring is beneficial and an editable source is available, modify a copy of that source and render a new PDF.
- For authorized new resume generation, prefer candidate-provided LaTeX; otherwise use the bundled default template. Disclose layout choice; require original source or approval when preserving another design is requested. Missing compiler means deliver edited source, not a substitute PDF.
- Support for a particular authoring format depends on available tools and templates. Do not imply that every format can be losslessly converted.

## 4. End-to-end responsibility boundary

| Responsibility | Personal agent | Resume Helper |
| --- | --- | --- |
| Discover jobs and monitor job boards | Owner | Not responsible |
| Understand career goals and job-search preferences | Owner; asks user when needed | Consumes relevant preferences |
| Normalize and analyze a specific job description | Coordinates | Performs requirement-to-evidence analysis |
| Maintain candidate facts and evidence | Owns private context; obtains user corrections | Uses and helps structure the evidence |
| Decide whether resume tailoring is worthwhile | Coordinates with user | Provides evidence-based recommendation |
| Tailor resume content | Invokes capability | Proposes or prepares truthful changes |
| Render and validate final PDF | Provides execution environment | Defines and performs available checks |
| Submit application and communicate with employer | Owner, with explicit user approval | Does not submit by default |

This boundary allows Muse, GPT dot, Claude, Codex, or another compatible agent to use the same resume workflow without requiring Resume Helper to own job discovery or user memory.

## 5. Proposed workflow

1. **Job intake:** Capture employer, role, location, source URL, date observed, and the full job description.
2. **Candidate context:** Load the selected master PDF, candidate profile, evidence ledger, and optional authoring source from the user's private workspace.
3. **Requirement decomposition:** Separate responsibilities, stated minimum qualifications, preferred qualifications, and unclear requirements.
4. **Evidence mapping:** Map each material requirement to resume evidence and other candidate evidence. Mark unknowns explicitly.
5. **Tailoring decision:** Return one of REUSE_EXISTING, TAILOR_RECOMMENDED, or NEEDS_CANDIDATE_INPUT.
6. **Tailoring (conditional):** Change ordering, emphasis, wording, or selected evidence only where supported and useful. Do not add unsupported keywords or achievements.
7. **PDF production:** Render from an editable source when available and preserve the original artifact.
8. **Validation:** Run text-layer/parser checks, compare against the rendered pages, inspect layout, and run a semantic regression review against the master resume.
9. **Handoff:** Provide the PDF, a concise change log, the audit report, unresolved questions, and an explicit request for approval before application submission.

The workflow must support a valid no-change outcome. A good master resume is a successful result when it already fits the role.

## 6. Validation model

Validation should distinguish implemented deterministic checks from agent judgment and checks that are unavailable.

| Dimension | Validation approach | Status semantics |
| --- | --- | --- |
| PDF text extraction | Existing local diagnostics and optional independent parser | PASS / WARN / FAIL / NOT RUN |
| Expected visible text | Compare visually confirmed phrases with extracted text | Missing phrase is a warning pending inspection |
| JD keyword coverage | Compare job vocabulary with resume content and evidence | Coverage observation; not a parser failure |
| Evidence grounding | Trace each material claim to the evidence ledger or candidate confirmation | SUPPORTED / PARTIAL / UNVERIFIED / CONTRADICTED |
| Content regression | Compare new resume against master and prior versions | Flag lost or weakened material evidence |
| PDF geometry (`pdf_geometry`) | Deterministic text-span bounds and substantial-overlap checks (`visual_qa.py`) | PASS / WARN / FAIL; geometry only |
| Visual inspection | Render every page and inspect clipping, missing glyphs, spacing, hierarchy and visual layout | PASS only after actual page-image inspection; otherwise NOT RUN |
| Hyperlinks | Inspect PDF annotations and expected destinations | Offline validation does not prove reachability |
| Final suitability | Agent summarizes role relevance and remaining risks | Recommendation, not an ATS score |

The current geometry checker does not render or visually inspect page images. Text extraction or geometry PASS alone must never be presented as proof that the PDF looks correct.

## 7. Candidate data and privacy

Candidate profile, evidence ledger, master resumes, job descriptions and generated application packages belong in a user-controlled private workspace. They must not be committed to this public repository.

The reusable Skill contains workflow instructions, generic templates and deterministic tooling. It must not contain a real candidate's personal history.

See [Candidate data model](CANDIDATE_DATA_MODEL.md) and [Agent integration contract](AGENT_INTEGRATION.md).

## 8. Delivery phases

| Phase | Scope | Completion evidence |
| --- | --- | --- |
| Current: v0.6.0 | PDF diagnostics, evidence-based audit, JD matching, prepare-resume-for-job, decision checks, structured edits, build reports and evidence review | Existing skill and tested PDF/LaTeX scripts |
| Released in v0.4.x | Agent workflow contract, candidate profile/evidence templates, and explicit reuse-vs-tailor decision | Documentation, synthetic examples and unit/contract tests; native-host invocation checks remain deferred |
| Later (partially implemented) | Extend source toolchains and layout regression checks | LaTeX rendering and PDF geometry checks are available. Visual inspection is performed by the agent |
| Future | Optional application-package handoff and deeper integrations | User-approved workflow tests; MCP/API only if justified by a concrete limitation |

Do not bump the product version or describe a phase as implemented until its behavior exists, is tested, and is reflected in the Skill instructions and release notes.

## 9. Non-goals

- Replacing the user's personal agent or job-search system.
- Operating a job board crawler or centralized candidate database.
- Maximizing keyword density or manufacturing a different professional identity for each job.
- Predicting ATS ranking, interview probability or hiring outcomes.
- Automatically applying to jobs or sending candidate information without approval.
- Requiring MCP, a hosted service, or a proprietary resume editor.
