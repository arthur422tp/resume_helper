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
5. If TAILOR_RECOMMENDED and an editable source exists, follow [authoring-and-pdf.md](authoring-and-pdf.md): copy first (`prepare_authoring_copy`), edit the copy only, then render. Never overwrite the master resume.
6. If only a PDF is available, do not silently reconstruct an editable source. Ask for approval before reconstruction, or recommend REUSE_EXISTING.
7. Run available PDF diagnostics (`audit_pdf.py`) and geometry checks (`visual_qa.py`) on the selected final artifact. Mark unavailable checks NOT RUN. Text extraction alone is not visual PASS.
8. Produce a handoff summary with the action, evidence map highlights, validation statuses (including `visual_rendering`), change log (or empty), unresolved questions, and an explicit note that application submission requires human approval.

## Safety rules

- Preserve the master resume and prior application artifacts.
- Do not submit applications or share personal data without explicit user approval for that action.
- Do not add MCP, a hosted database, or automatic apply behavior as part of this mode.
- Keep completed candidate profiles and evidence ledgers outside this public skill; use blank templates only as private-workspace starting points.
