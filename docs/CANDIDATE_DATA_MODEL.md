# Candidate data model

**Status:** Proposed private-workspace convention. The templates in this repository are blank examples; they are not a hosted database or an enforced schema.

## 1. Design goals

Candidate data should be reusable across job applications without copying the entire conversation history into every resume revision.

Keep three concepts separate:

1. **Candidate profile:** relatively stable career direction, preferences and constraints.
2. **Evidence ledger:** traceable facts about experience, skills, projects and outcomes, including provenance and limitations.
3. **Resume artifacts:** candidate-approved presentation documents (master PDF, optional authoring source and job-specific PDFs).

The profile describes what the candidate is looking for. The evidence ledger describes what can truthfully be claimed. A resume selects and presents relevant evidence; it does not become the source of truth for the candidate's entire history.

## 2. Suggested private workspace

The following is a convention, not a required repository layout:

~~~text
private-resume-workspace/
├── candidate/
│   ├── candidate-profile.md
│   ├── evidence-ledger.md
│   ├── master-resume.pdf
│   └── source/
│       └── resume.tex              # optional editable source
├── jobs/
│   └── example-company-inference/
│       ├── job-description.md
│       ├── job-analysis.md
│       ├── resume.pdf
│       └── audit-report.md
└── archive/
    └── previous-resume-versions/
~~~

Keep this workspace private and outside the public Resume Helper repository. A user may choose another layout; the host agent must pass the actual paths rather than assume these names.

## 3. Candidate profile

The profile should contain durable preferences, not every detail of the candidate's employment history.

Recommended fields:

| Field | Description |
| --- | --- |
| Career summary | Candidate-approved short professional summary |
| Target role families | Primary roles and acceptable adjacent families |
| Role preferences | Preferred engineering focus, responsibilities and work style |
| Exclusions | Explicitly excluded industries, job types or responsibilities |
| Location and work model | Geographic and remote/hybrid/on-site constraints |
| Seniority | Target level and acceptable range |
| Language preferences | Resume language and communication preferences |
| Current baseline | Path and date of the master resume |
| Last reviewed | Date the profile was last confirmed by the candidate |

Do not infer preferences from a single job application. Ask the candidate when a preference materially affects job selection.

See [candidate-profile.template.md](../templates/candidate-profile.template.md).

## 4. Evidence ledger

The evidence ledger is the foundation for truthful tailoring. Store claims as individually traceable records.

Recommended record fields:

| Field | Description |
| --- | --- |
| Evidence ID | Stable identifier such as EXP-001 or PRJ-002 |
| Claim | Concise fact that may be represented in a resume |
| Category | Employment, project, skill, responsibility, outcome, education or certification |
| Source | File, project record, public link or candidate statement |
| Provenance | Candidate-provided, document-supported or independently verified |
| Confidence | Supported, partial, unverified or contradicted |
| Scope | Candidate's actual role, ownership and contribution |
| Constraints | Dates, scale, caveats, confidentiality or wording limits |
| Safe wording | Approved phrasing or wording that must not be exceeded |
| Last confirmed | Date the candidate last confirmed the record |

### Evidence rules

- A candidate statement is valid candidate-provided evidence, but it is not independent verification.
- A project name or technology list alone does not prove depth, ownership or production impact.
- Deployment does not automatically prove business impact.
- Do not manufacture metrics when usage or outcome data are unavailable.
- Separate individual contribution from team outcome.
- Record uncertainty and conflicting versions rather than silently resolving them.
- Ask the candidate to confirm a claim when the distinction could materially change the resume.

See [evidence-ledger.template.md](../templates/evidence-ledger.template.md).

## 5. Resume artifact lifecycle

- Keep one candidate-approved master PDF as the baseline.
- Preserve the authoring source separately when the candidate has one.
- Create a job-specific output directory for every tailored application.
- Record which evidence IDs support material claims in a tailored resume or its audit report.
- Never replace the master PDF with a tailored version.
- Keep prior submitted versions immutable so the candidate can reproduce what was sent.

## 6. Data minimization and privacy

- Store only information needed for career guidance and resume preparation.
- Do not place passwords, identity numbers, home addresses, or unrelated sensitive information in the profile or evidence ledger.
- Keep personal contact details in the resume artifact or a separately controlled contact record; avoid duplicating them in general-purpose agent context.
- Do not commit real candidate data, job descriptions containing confidential information, or generated resumes to this public repository.
- Before using a cloud agent or external rendering service, confirm where files are processed and whether the user has authorized that data flow.
- Remove temporary extracted text and rendered page images when no longer needed, subject to the user's retention preferences.

## 7. Templates

- [Candidate profile template](../templates/candidate-profile.template.md)
- [Evidence ledger template](../templates/evidence-ledger.template.md)
