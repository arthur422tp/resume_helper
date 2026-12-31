# Resume action (reuse vs tailor)

Use this reference for `prepare-resume-for-job`. Decide whether the current master PDF should be reused or tailored for one specific job. Do not invent skills, metrics, or achievements.

## Required inputs

- Job title or identifiable role, plus the job description text (or an explicit note that retrieval failed).
- Candidate resume PDF, or another explicitly selected evidence source.
- Optional: candidate profile, evidence ledger, editable authoring source, preferences.

Treat missing optional inputs as unknown. Do not invent preferences or evidence.

## Decision vocabulary

Return exactly one resume action:

| Action | When to choose it |
| --- | --- |
| REUSE_EXISTING | The current PDF already covers material requirements with truthful evidence; reordering or keyword padding would not materially improve relevance or clarity. |
| TAILOR_RECOMMENDED | Supported changes (emphasis, ordering, wording, or selected evidence) would materially improve relevance or clarity without fabricating claims. |
| NEEDS_CANDIDATE_INPUT | A material claim, preference, or missing source must be confirmed before a trustworthy recommendation. |

Also report a workflow status: COMPLETED, NEEDS_INPUT, BLOCKED, or FAILED. Use BLOCKED when a required file, dependency, permission, or tool is unavailable.

Also report role fit as STRONG, PARTIAL, WEAK, or UNKNOWN. Use WEAK when a
stated minimum is NOT SATISFIED, and name the requirement. Use UNKNOWN when a
material minimum cannot be assessed from the available evidence. Report role
fit independently of the resume action and avoid predicting hiring outcomes.

## Decision process

1. Normalize the JD into atomic responsibilities, stated minimums, preferred qualifications, and unclear requirements.
2. Map each material requirement to resume or candidate evidence. Mark SUPPORTED, PARTIAL, UNVERIFIED, NOT SATISFIED, or NOT APPLICABLE. CONTRADICTED applies only to resume claims.
3. Separate role mismatch, missing resume coverage of known skills, and missing evidence. UNVERIFIED is not proof the candidate lacks the skill.
4. Before choosing an action, list the supported edits that would help for this job: a summary or wording that points at a different role, or strong evidence that sits below weaker evidence. The list can be empty. Then use the table above. Prefer REUSE_EXISTING when changes would be cosmetic or unsupported.
5. If TAILOR_RECOMMENDED and generation is authorized, follow the mandatory authoring route in SKILL.md and [authoring-and-pdf.md](authoring-and-pdf.md): copy the candidate's LaTeX project or the exact bundled `assets/latex/default.tex` (another original source only if explicitly selected). Never overwrite the master.
6. For PDF-only input, disclose the default layout; request source or approval if a different original design must be preserved. Follow [TeX environment setup](tex-environment.md) for compilation and source-only handoff.
7. Run available PDF diagnostics on the selected artifact. For generated PDFs, follow the [geometry review in the authoring guide](authoring-and-pdf.md). Mark unavailable checks NOT RUN. Text extraction alone is not visual PASS.
8. Produce a handoff summary with the action, role fit, evidence map highlights, actual edited source and compiler result, validation statuses (including `pdf_geometry` and `visual_inspection`), change log (or empty), unresolved questions, and an explicit note that application submission requires human approval.

## Safety rules

- Preserve the master resume and prior application artifacts.
- Do not submit applications or share personal data without explicit user approval for that action.
- Do not add MCP, a hosted database, or automatic apply behavior as part of this mode.
- Keep completed candidate profiles and evidence ledgers outside this public skill; use blank templates only as private-workspace starting points.
