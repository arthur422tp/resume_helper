# Job application bundle contract

Phase 0 schema for resident agents that prepare an application package from a **job posting** plus a **base resume**. Apply/submit stays human-gated and is out of scope here.

`schema_version`: **`0.1.0-jobapp`**

Python helpers: `scripts/job_application_schema.py` (`validate_request`, `validate_bundle`, `example_bundle`). The Phase 1 orchestrator (`prepare_application`) is not implemented yet.

ATS in this skill means **Applicant Tracking System compatibility checks** (PDF text/links), not ATS portal automation.

## JobApplicationRequest (input)

| Field | Type | Notes |
| --- | --- | --- |
| `job.id` | string | Agent-stable id (posting id or URL hash) |
| `job.title` | string | Required |
| `job.employer` | string \| null | Optional |
| `job.source` | string \| null | e.g. agent name + channel |
| `job.posted_at` | string \| null | ISO-8601 if known |
| `job.description_path` | path string | Authorized local JD text/markdown (preferred over inline text) |
| `base_resume_path` | path string | PDF preferred for scripted checks |
| `output_dir` | path string | Writable workspace for artifacts |
| `policy.allow_tailor` | bool | Default true when callers omit in later orchestrator |
| `policy.force_skip_tailor` | bool | Deliberate untailored application |
| `policy.language` | string \| null | Optional |
| `policy.max_pages` | int \| null | Optional |

## JobApplicationBundle (output)

| Field | Type | Notes |
| --- | --- | --- |
| `schema_version` | string | Must be `0.1.0-jobapp` |
| `job_id` | string | Echo of `job.id` |
| `skip_tailor` | bool | True when application resume is not tailored |
| `skip_reason` | string \| null | Required when `skip_tailor` is true |
| `resume_path` | path string | Application-ready PDF (new file or copy of base; never silently overwrite base) |
| `base_resume_path` | path string | Original base |
| `check_report_path` | path string | Human/agent markdown report |
| `check_status` | enum | `PASS` \| `WARN` \| `FAIL` \| `NOT RUN` |
| `scripted_check_json_path` | path string \| null | Sidecar from `audit_pdf.py check` |
| `diff_json_path` | path string \| null | Sidecar from `diff` when tailored vs base |
| `limitations` | list[string] | Explicit gaps (tools not run, Phase boundaries, etc.) |

### `skip_reason` vocabulary

| Value | Meaning |
| --- | --- |
| `force_skip` | Caller set `force_skip_tailor` |
| `policy_disallow` | `allow_tailor` is false |
| `base_already_aligned` | No material justified edits |
| `insufficient_evidence_to_edit` | Unsafe to tailor without inventing claims |

## Decision rules (for Phase 1+)

1. `force_skip_tailor` → `skip_tailor=true`, reason `force_skip`, resume = copy of base under `output_dir`.
2. `allow_tailor=false` → same with reason `policy_disallow`.
3. Otherwise JD match + material-issue gate may choose `base_already_aligned`, `insufficient_evidence_to_edit`, or produce a tailored artifact (`skip_tailor=false`). Tailored PDF may be **agent-supplied**; this package does not assume an in-repo PDF renderer.
4. Never invent achievements. Never auto-apply.

## Example Bundle JSON

```json
{
  "schema_version": "0.1.0-jobapp",
  "job_id": "job-synth-001",
  "skip_tailor": true,
  "skip_reason": "force_skip",
  "resume_path": "/tmp/out/application_resume.pdf",
  "base_resume_path": "/tmp/in/base_resume.pdf",
  "check_report_path": "/tmp/out/check_report.md",
  "check_status": "NOT RUN",
  "scripted_check_json_path": null,
  "diff_json_path": null,
  "limitations": [
    "Phase 0 contract only; prepare_application orchestrator not implemented"
  ]
}
```
