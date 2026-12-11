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

## Decision process

1. Normalize the JD into atomic responsibilities, stated minimums, preferred qualifications, and unclear requirements.
2. Map each material requirement to resume or candidate evidence. Mark SUPPORTED, PARTIAL, UNVERIFIED, CONTRADICTED, or NOT APPLICABLE.
3. Separate role mismatch, missing resume coverage of known skills, and missing evidence. UNVERIFIED is not proof the candidate lacks the skill.
4. Choose one resume action using the table above. Prefer REUSE_EXISTING when changes would be cosmetic or unsupported.
5. If TAILOR_RECOMMENDED and generation is authorized, follow the mandatory authoring route in SKILL.md and [authoring-and-pdf.md](authoring-and-pdf.md): copy the candidate's LaTeX project or the exact bundled `assets/latex/default.tex` (another original source only if explicitly selected). Never overwrite the master.
6. For PDF-only input, disclose the default layout; request source or approval if a different original design must be preserved. Prepare the edited .tex even without a compiler; follow [TeX environment setup](tex-environment.md) and attempt authorized installation before declaring PDF production blocked. Report BLOCKED / NOT RUN or FAILED / FAIL; never switch to a substitute renderer.
7. Run available PDF diagnostics (`audit_pdf.py`) and geometry checks (`visual_qa.py`) on the selected final artifact. Mark unavailable checks NOT RUN. Text extraction alone is not visual PASS.
8. Produce a handoff summary with the action, evidence map highlights, actual edited source and compiler result, validation statuses (including `pdf_geometry` and `visual_inspection`), change log (or empty), unresolved questions, and an explicit note that application submission requires human approval.

## Safety rules

- Preserve the master resume and prior application artifacts.
- Do not submit applications or share personal data without explicit user approval for that action.
- Do not add MCP, a hosted database, or automatic apply behavior as part of this mode.
- Keep completed candidate profiles and evidence ledgers outside this public skill; use blank templates only as private-workspace starting points.
