"""Evidence checks use synthetic wording and private temporary directories."""
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/resume-audit/scripts"))
import build_resume as build
import evidence_review as ev
from resume_edits import TEMPLATE, PlanError, escape, parse

OLD = "Measured latency 30 ms and cost 10% in 2025."
NEW = "Reported latency 30 ms and cost 10% in 2025."
DATA = {"facts": {"perf": {"wordings": [OLD, NEW], "evidence_id": "bench",
                           "protected": ["latency 30 ms", "cost 10%", "in 2025"]}},
        "evidence": {"bench": {"source": "internal benchmark", "status": "SUPPORTED"}}}


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.registry = ev.Registry(DATA)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_order_and_untracked_scope(self):
        result, terms = self.registry.compare("Profile\n• " + OLD, "Profile\n" + OLD)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["review_ids"], [])
        self.assertEqual(result["untracked_lines"], 1)
        self.assertIn("cost 10%", terms)

    def test_new_employer_context_needs_review(self):
        result, _ = self.registry.compare("Org A\n" + OLD + "\nOrg B",
                                          "Org A\nOrg B\n" + OLD)
        self.assertEqual(result["facts"][0]["change"], "context_changed")
        self.assertEqual(result["review_ids"], ["perf"])

    def test_bad_evidence(self):
        for status in ("PARTIAL", "CONTRADICTED", "UNVERIFIED", ""):
            data = deepcopy(DATA)
            data["evidence"]["bench"]["status"] = status
            with self.assertRaises(PlanError):
                ev.Registry(data)
        with self.assertRaises(PlanError):
            ev.Registry(DATA | {"evidence": {}})

    def test_ambiguous_wording(self):
        data = deepcopy(DATA)
        data["facts"]["other"] = data["facts"]["perf"]
        with self.assertRaises(PlanError):
            ev.Registry(data)

    def test_date_unit_and_swapped_metric(self):
        for bad in (NEW.replace("ms", "s"), NEW.replace("2025", "2026"),
                    "Reported latency 10 ms and cost 30% in 2025.",
                    NEW.replace("30 ms", "-30 ms"), NEW + " 15 clients"):
            with self.subTest(bad=bad):
                result, _ = self.registry.compare(OLD, bad)
                self.assertEqual(result["status"], "FAIL")
                data = deepcopy(DATA)
                data["facts"]["perf"]["wordings"].append(bad)
                with self.assertRaises(PlanError):
                    ev.Registry(data)

    def test_added_removed_and_unknown(self):
        for revised in (OLD + "\n" + OLD, "Profile", OLD + "\nLed a team."):
            result, _ = self.registry.compare(OLD, revised)
            self.assertEqual(result["status"], "FAIL")
        result, _ = self.registry.compare("Profile", "Profile\n" + NEW)
        self.assertEqual(result["facts"][0]["change"], "added")
        self.assertEqual(result["semantic_review"], "PENDING")

    def test_review_not_reusable(self):
        result, _ = self.registry.compare(OLD, NEW)
        review = {"review_digest": result["review_digest"],
                  "results": {"perf": {"status": "SUPPORTED", "reason": "Verified contribution"}}}
        ev.review(result, review)
        self.assertEqual(result["semantic_review"], "PASS")
        changed = deepcopy(DATA)
        changed["evidence"]["bench"]["source"] = "different report"
        for other in (self.registry.compare(NEW, OLD)[0], ev.Registry(changed).compare(OLD, NEW)[0]):
            with self.assertRaises(PlanError):
                ev.review(other, review)
        with self.assertRaises(PlanError):
            ev.review(result, review | {"results": {}})
        review["results"]["perf"]["status"] = "PARTIAL"
        ev.review(result, review)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["fact_consistency"], "PASS")

    def test_cli_redaction_and_exclusive_output(self):
        args = []
        for key, content in (("facts", json.dumps(DATA)), ("before", OLD), ("after", NEW)):
            path = self.root / key
            path.write_text(content, encoding="utf-8")
            args.extend(["--" + key, str(path)])
        output = self.root / "result"
        args.extend(["--output", str(output)])
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.assertEqual(ev.main(args), 0)
            self.assertEqual(ev.main(args), 2)
        self.assertNotIn("latency", stream.getvalue())
        self.assertIn(NEW, output.read_text(encoding="utf-8"))

    def manifest(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        raw = text.replace(parse(text)[2]["b3"].text, escape(OLD)).encode()
        (self.root / "original.tex").write_bytes(raw)
        (self.root / "baseline.pdf").touch()
        (self.root / "facts.json").write_text(json.dumps(DATA), encoding="utf-8")
        return {"route": "DEFAULT_LATEX", "source": "original.tex", "output": "job",
                "facts": "facts.json", "baseline": "baseline.pdf",
                "decision": {"suggested_fit": "STRONG", "minimums": [], "needs_input": False,
                             "blocked": False, "material_edits": True},
                "plan": {"sha256": sha256(raw).hexdigest(),
                         "operations": [{"op": "edit", "target": "b3", "text": NEW}]}}

    def test_default_build_binds_fact_before_move(self):
        data = self.manifest()
        data["plan"]["operations"].insert(0, {"op": "move", "target": "b3", "before": "b1"})
        with patch.object(build.compiler, "render_latex_resume", side_effect=RuntimeError), \
             self.assertRaises(RuntimeError):
            build.run(data, self.root, {}, authorized=True, trusted=True)
        report = ev.read_json(self.root / "job/evidence.json")
        self.assertEqual(report["review_ids"], ["perf"])
        self.assertEqual(report["facts"][0]["evidence_id"], "bench")
        self.assertEqual(report["semantic_review"], "PENDING")

    def test_reject_unapproved_edit(self):
        data = self.manifest()
        data["plan"]["operations"][0]["text"] = NEW.replace("Reported", "Owned")
        with patch.object(build.compiler, "render_latex_resume") as compile_pdf, \
             self.assertRaises(PlanError):
            build.run(data, self.root, {}, authorized=True, trusted=True)
        compile_pdf.assert_not_called()

    def test_custom_conflict_blocks_compiler(self):
        data = self.manifest()
        data.pop("plan")
        data.update(route="CUSTOM_LATEX", source="edited.tex", original="original.tex",
                    engine="xelatex", previous_text="before", expected_text="after")
        (self.root / "edited.tex").write_bytes((self.root / "original.tex").read_bytes())
        (self.root / "before").write_text(OLD, encoding="utf-8")
        (self.root / "after").write_text(NEW.replace("30", "50"), encoding="utf-8")
        report = {}
        with patch.object(build.compiler, "render_latex_resume") as compile_pdf:
            build.run(data, self.root, report, authorized=True, trusted=True)
        compile_pdf.assert_not_called()
        self.assertEqual(report["next_action"], "RESOLVE_EVIDENCE")

    def test_real_numeric_build(self):
        from test_review_regressions import FACTS
        data = self.manifest()
        source = self.root / "original.tex"
        text = source.read_text(encoding="utf-8")
        for sample, fact in FACTS.items():
            text = text.replace(sample, fact)
        source.write_bytes(text.encode())
        data["plan"]["sha256"] = sha256(source.read_bytes()).hexdigest()
        data["baseline"] = "approved.pdf"
        build.compiler.render_latex_resume(source, self.root / "approved.pdf",
                                           engine="xelatex", trusted_source=True)
        report = {}
        build.run(data, self.root, report, authorized=True, trusted=True)
        self.assertEqual(report["quality_gate"]["checks"]["expected_terms"]["status"], "PASS")
        self.assertEqual(report["fact_consistency"], "PASS")
        self.assertEqual(report["semantic_review"], "PENDING")
        self.assertEqual(report["changes"]["edits"][0]["fact_id"], "perf")
