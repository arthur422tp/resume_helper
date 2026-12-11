"""JobApplicationBundle contract helpers (Phase 0). No orchestrator / apply."""

SCHEMA_VERSION = "0.1.0-jobapp"
CHECK_STATUSES = ("PASS", "WARN", "FAIL", "NOT RUN")
SKIP_REASONS = (
    "force_skip",
    "policy_disallow",
    "base_already_aligned",
    "insufficient_evidence_to_edit",
)

_REQUEST_TOP = ("job", "base_resume_path", "output_dir", "policy")
_JOB_REQUIRED = ("id", "title", "description_path")
_POLICY_REQUIRED = ("allow_tailor", "force_skip_tailor")
_BUNDLE_REQUIRED = (
    "schema_version",
    "job_id",
    "skip_tailor",
    "skip_reason",
    "resume_path",
    "base_resume_path",
    "check_report_path",
    "check_status",
    "scripted_check_json_path",
    "diff_json_path",
    "limitations",
)


def _require_mapping(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def _require_keys(obj, keys, label):
    missing = [k for k in keys if k not in obj]
    if missing:
        dotted = ", ".join(f"{label}.{k}" if label != "request" else k for k in missing)
        raise ValueError(f"missing required field(s): {dotted}")


def validate_request(request):
    """Validate JobApplicationRequest shape; return the same mapping on success."""
    req = _require_mapping(request, "request")
    _require_keys(req, _REQUEST_TOP, "request")
    job = _require_mapping(req["job"], "job")
    _require_keys(job, _JOB_REQUIRED, "job")
    for key in _JOB_REQUIRED:
        if key == "description_path":
            if not str(job[key]).strip():
                raise ValueError("job.description_path must not be empty")
        elif not str(job[key]).strip():
            raise ValueError(f"job.{key} must not be empty")
    if not str(req["base_resume_path"]).strip():
        raise ValueError("base_resume_path must not be empty")
    if not str(req["output_dir"]).strip():
        raise ValueError("output_dir must not be empty")
    policy = _require_mapping(req["policy"], "policy")
    _require_keys(policy, _POLICY_REQUIRED, "policy")
    if not isinstance(policy["allow_tailor"], bool):
        raise ValueError("policy.allow_tailor must be bool")
    if not isinstance(policy["force_skip_tailor"], bool):
        raise ValueError("policy.force_skip_tailor must be bool")
    return request


def validate_bundle(bundle):
    """Validate JobApplicationBundle shape; return the same mapping on success."""
    obj = _require_mapping(bundle, "bundle")
    _require_keys(obj, _BUNDLE_REQUIRED, "bundle")
    if obj.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"schema_version must be {SCHEMA_VERSION}")
    if not str(obj["job_id"]).strip():
        raise ValueError("job_id must not be empty")
    if not isinstance(obj["skip_tailor"], bool):
        raise ValueError("skip_tailor must be bool")
    if obj["skip_tailor"]:
        if obj["skip_reason"] not in SKIP_REASONS:
            raise ValueError("skip_reason must be a known reason when skip_tailor is true")
    elif obj["skip_reason"] is not None and obj["skip_reason"] not in SKIP_REASONS:
        raise ValueError("skip_reason must be null or a known reason")
    for path_key in ("resume_path", "base_resume_path", "check_report_path"):
        if not str(obj[path_key]).strip():
            raise ValueError(f"{path_key} must not be empty")
    if obj["check_status"] not in CHECK_STATUSES:
        raise ValueError("check_status must be PASS|WARN|FAIL|NOT RUN")
    if not isinstance(obj["limitations"], list):
        raise ValueError("limitations must be a list")
    return bundle


def example_bundle(
    *,
    job_id,
    resume_path,
    base_resume_path,
    check_report_path,
    skip_tailor,
    skip_reason=None,
    check_status="NOT RUN",
    scripted_check_json_path=None,
    diff_json_path=None,
    limitations=None,
):
    """Build a Bundle dict for docs/tests. Does not write files or run checks."""
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "job_id": job_id,
        "skip_tailor": skip_tailor,
        "skip_reason": skip_reason,
        "resume_path": resume_path,
        "base_resume_path": base_resume_path,
        "check_report_path": check_report_path,
        "check_status": check_status,
        "scripted_check_json_path": scripted_check_json_path,
        "diff_json_path": diff_json_path,
        "limitations": list(limitations or ()),
    }
    return validate_bundle(bundle)
