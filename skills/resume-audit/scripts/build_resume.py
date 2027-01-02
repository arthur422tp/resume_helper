"""Review a decision or build one authorized resume in a fresh private directory."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import audit_pdf
import check_template_lock as lock
import render_latex_resume as compiler
from resume_edits import TEMPLATE, PlanError, apply, parse, require
import validate_generated_pdf as gate
import visual_qa


def decision(data):
    fit = data["suggested_fit"]
    require(fit in ("WEAK", "UNKNOWN", "PARTIAL", "STRONG"), "invalid fit")
    statuses = data["minimums"]
    require(isinstance(statuses, list) and all(s in (
        "SUPPORTED", "PARTIAL", "UNVERIFIED", "NOT SATISFIED", "NOT APPLICABLE"
    ) for s in statuses), "invalid minimum")
    if "NOT SATISFIED" in statuses:
        fit = "WEAK"
    elif "UNVERIFIED" in statuses:
        fit = "UNKNOWN"
    for flag in ("needs_input", "material_edits", "blocked"):
        require(type(data[flag]) is bool, "invalid decision flag")
    action = ("NEEDS_CANDIDATE_INPUT" if data["needs_input"] else
              "TAILOR_RECOMMENDED" if data["material_edits"] else "REUSE_EXISTING")
    status = "BLOCKED" if data["blocked"] else "NEEDS_INPUT" if data["needs_input"] else "COMPLETED"
    return {"role_fit": fit, "resume_action": action, "workflow_status": status}


def read_json(path):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate JSON keys")
        return dict(pairs)
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def prepare(data, root, out, report):
    common = {"decision", "source", "baseline", "expected_terms", "output", "route"}
    custom = {"original", "engine", "expected_text"}
    allowed = custom if data["route"] == "CUSTOM_LATEX" else {"plan", "ledger"}
    require(set(data) <= common | allowed, "unexpected build field")
    source = root / data["source"]
    if data["route"] == "CUSTOM_LATEX":
        original = root / data["original"]
        require("plan" not in data and not source.samefile(original), "use an edited copy")
        report["template_lock"] = lock.check(original, source)
        expected = (root / data["expected_text"]).read_text(encoding="utf-8")
        require(expected.strip() and "\f" not in expected, "invalid reference")
        report["project_diff"] = "REVIEW REQUIRED"
        return source, data["engine"], expected, []

    require(data["route"] == "DEFAULT_LATEX",
            "use bundled template")
    report["template_lock"] = lock.check(TEMPLATE, source)
    require(report["template_lock"]["status"] == "PASS", "modified template")
    plan = data["plan"]
    evidence = read_json(root / data["ledger"]) if "ledger" in data else {}
    revised, expected, links, changes = apply(source.read_bytes(), plan, evidence)
    report["changes"] = changes
    edited = out / "resume.tex"
    edited.write_bytes(revised.encode("utf-8"))
    (out / "expected.txt").write_text(expected, encoding="utf-8")
    report["template_lock"] = lock.check(TEMPLATE, edited)
    return edited, "xelatex", expected, links


def run(data, root, report, *, authorized=False, trusted=False, decide_only=False):
    report.update(decision(data["decision"]))
    if report["workflow_status"] != "COMPLETED":
        report["status"] = report["workflow_status"]
        return None
    report["status"] = "PASS"
    if decide_only or report["resume_action"] == "REUSE_EXISTING":
        return None
    report.update(status="BLOCKED", workflow_status="BLOCKED")
    if not authorized or not trusted:
        report["reason"] = "authorization_or_trust_required"
        return None
    baseline = root / data["baseline"]
    require(baseline.is_file(), "missing baseline")
    terms = data.get("expected_terms", [])
    require(isinstance(terms, list) and all(isinstance(t, str) and t.strip() for t in terms),
            "invalid terms")
    out = root / data["output"]
    out.mkdir(mode=0o700)
    report.update(status="FAIL", workflow_status="FAILED", stage="prepare")
    source, engine, expected, links = prepare(data, root, out, report)
    require(report["template_lock"]["status"] == "PASS", "template mismatch")
    report["route"] = data["route"]
    pdf = out / "resume.pdf"
    report["stage"] = "compile"
    report["build"] = "FAIL"
    report["build"] = compiler.render_latex_resume(source, pdf, engine=engine, trusted_source=trusted)
    report["build"].pop("quality_gate")
    report["stage"] = "validate"
    quality = gate.validate(pdf, baseline, expected, expected_links=links,
                            expected_terms=terms, check_baseline_numbers=True)
    report["quality_gate"] = quality
    geometry = quality["checks"]["pdf_geometry"]["status"]
    report["pdf_geometry"] = geometry
    if geometry != "PASS":
        report["geometry_issues"] = visual_qa.inspect(pdf)["issues"]
    report["stage"] = "audit"
    audit = audit_pdf.check(pdf, terms=terms)
    issues = audit["issues"] + audit["links"]["issues"]
    report["audit"] = {"status": audit["status"], "issues": Counter(i["code"] for i in issues)}
    statuses = [quality["status"], audit["status"]]
    verdict = "FAIL" if "FAIL" in statuses else "PASS" if all(s == "PASS" for s in statuses) else "WARN"
    report.update(status=verdict, workflow_status="FAILED" if verdict == "FAIL" else "COMPLETED",
                  stage="complete", next_action="VISUAL_AND_EVIDENCE_REVIEW" if verdict == "PASS"
                  else "REVIEW_DIAGNOSTICS")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--manifest", type=Path)
    group.add_argument("--inspect", type=Path, help="print private bullet IDs and text locally")
    parser.add_argument("--decision-only", action="store_true")
    parser.add_argument("--authorized", action="store_true")
    parser.add_argument("--trusted-source", action="store_true")
    args = parser.parse_args(argv)
    report = dict.fromkeys(("build", "template_lock", "pdf_geometry", "quality_gate",
                            "audit", "visual_inspection", "evidence_validation"), "NOT RUN")
    report.update(submission_ready=False, stage="input")
    try:
        if args.inspect:
            require(args.inspect.stat().st_size <= 250_000, "oversized template")
            raw = args.inspect.read_bytes()
            require(lock.check(TEMPLATE, args.inspect)["status"] == "PASS", "modified template")
            bullets = parse(raw.decode("utf-8"))[2]
            print(json.dumps({"sha256": sha256(raw).hexdigest(),
                              "bullets": {k: vars(v) for k, v in bullets.items()}}, ensure_ascii=False))
            return 0
        out = run(read_json(args.manifest), args.manifest.parent, report,
                  authorized=args.authorized, trusted=args.trusted_source, decide_only=args.decision_only)
        if out:
            with (out / "report.json").open("x", encoding="utf-8") as handle:
                json.dump(report, handle, indent=2)
        code = 0 if report["status"] == "PASS" else 1
    except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError,
            RuntimeError, subprocess.SubprocessError) as exc:
        report.update(status="ERROR", error=type(exc).__name__,
                      workflow_status="BLOCKED" if isinstance(exc, FileNotFoundError) else "FAILED")
        if isinstance(exc, PlanError):
            report["reason"] = str(exc)
        report.pop("next_action", None)
        code = 2
    # Keep source paths, IDs and candidate content out of routine stdout.
    print(json.dumps({k: v for k, v in report.items() if isinstance(v, (str, bool))}
                     | {k: v["status"] for k, v in report.items()
                        if isinstance(v, dict) and "status" in v}))
    return code


if __name__ == "__main__":
    sys.exit(main())
