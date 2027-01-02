"""Synthetic regression cases for the installed, offline skill."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills/resume-audit/scripts"))
import build_resume as build
import resume_edits as edits

RAW = edits.TEMPLATE.read_bytes()
DECISION = {"suggested_fit": "STRONG", "minimums": ["SUPPORTED"],
            "blocked": False, "needs_input": False, "material_edits": True}
MOVE = {"op": "move", "target": "b3", "before": "b1"}


def plan(*ops):
    return {"sha256": sha256(RAW).hexdigest(), "operations": list(ops)}


class StructuredTests(unittest.TestCase):
    def test_reference_matches_independent_fixture(self):
        _, _, _, expected, links = edits.parse(RAW.decode())
        fixtures = HERE / "fixtures"
        self.assertEqual(expected.split(), (fixtures / "default_expected.txt").read_text(
            encoding="utf-8").split())
        self.assertEqual(list(map(list, links)), json.loads(
            (fixtures / "default_expected_links.json").read_bytes()))

    def test_move_escape_preserve_and_record(self):
        text = "Built backend services for R&D_teams #A."
        op = {"op": "edit", "target": "b1", "text": text, "highlight": "R&D_teams"}
        tex, expected, _, log = edits.apply(RAW, plan(op, MOVE), {})
        self.assertIn(r"\textbf{backend services} for \textbf{R\&D\_teams} \#A.", tex)
        self.assertIn(text, expected)
        self.assertLess(expected.index("Built automated"), expected.index(text))
        self.assertEqual(log["order"][:3], ["b3", "b1", "b2"])
        self.assertEqual(log["edits"][0]["added_emphasis"], 1)

    def test_invalid_edits(self):
        op = {"op": "edit", "target": "b1", "highlight": "Developed"}
        for invalid in (plan(op, op), plan(op) | {"fixed_emphasis": True},
                        plan(op) | {"sha256": "stale"}, plan(op | {"style": "input"}),
                        plan(op | {"highlight": "backend"}), plan(op | {"text": "Developed."}),
                        plan(MOVE | {"before": "b4"}), plan(MOVE | {"target": "b8"}),
                        plan(op | {"text": "Developed backend services 25% faster."})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                edits.apply(RAW, invalid, {})

    def test_numeric_changes_bind_target_and_approved_wording(self):
        old, new = "Latency -30%, cost -10%", "Latency -10%, cost -30%"
        raw = RAW.replace(edits.parse(RAW.decode())[2]["b3"].text.encode(), edits.escape(old).encode())
        op = {"op": "edit", "target": "b3", "text": new, "fact_id": "f"}
        data = plan(op) | {"sha256": sha256(raw).hexdigest()}
        fact = {"target": "b3", "original": old, "approved_text": new, "evidence_id": "e"}
        for ledger in ({}, {"f": fact | {"target": "b1"}}, {"f": fact | {"approved_text": old}}):
            with self.assertRaises(ValueError):
                edits.apply(raw, data, ledger)
        tex, expected, _, log = edits.apply(raw, data, {"f": fact})
        self.assertIn(new, expected)
        self.assertIn(r"-10\%", tex)
        self.assertTrue(log["edits"][0]["metrics_changed"])

    def test_unknown_macro_fails_closed(self):
        with self.assertRaises(ValueError):
            edits.parse(RAW.decode().replace("Developed", r"\unknown{Developed}"))

    def test_decisions(self):
        for statuses, result in ((["UNVERIFIED"], "UNKNOWN"),
                                 (["UNVERIFIED", "NOT SATISFIED"], "WEAK")):
            self.assertEqual(build.decision(DECISION | {"minimums": statuses})["role_fit"], result)
        with self.assertRaises(ValueError):
            build.decision(DECISION | {"blocked": "false"})

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = {"decision": DECISION, "source": "copy.tex", "output": "job",
                     "baseline": "base.pdf", "route": "DEFAULT_LATEX", "plan": plan(MOVE)}
        (self.root / "copy.tex").write_bytes(RAW)
        (self.root / "base.pdf").touch()

    def invoke(self, *flags):
        path = self.root / "job.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = build.main(["--manifest", str(path), *flags])
        return code, json.loads(stdout.getvalue())

    def test_no_accidental_generation(self):
        for flags in ((), ("--authorized",), ("--trusted-source",), ("--decision-only",)):
            self.invoke(*flags)
        for flag, value in (("material_edits", False), ("needs_input", True), ("blocked", True)):
            self.data["decision"] = DECISION | {flag: value}
            self.invoke("--authorized", "--trusted-source")
        self.assertFalse((self.root / "job").exists())

    def test_build_warnings_and_no_overwrite(self):
        quality = {"status": "WARN", "checks": {"pdf_geometry": {"status": "WARN"}}}
        audit = {"status": "PASS", "issues": [], "links": {"issues": []}}
        with patch.object(build.compiler, "render_latex_resume", return_value={
                "status": "PASS", "quality_gate": "NOT RUN"}) as compile_pdf, \
             patch.object(build.gate, "validate", return_value=quality) as validate, \
             patch.object(build.audit_pdf, "check", return_value=audit), \
             patch.object(build.visual_qa, "inspect", return_value={"issues": []}) as inspect:
            code, summary = self.invoke("--authorized", "--trusted-source")
            self.assertEqual((code, summary["status"]), (1, "WARN"))
            self.assertFalse(summary["submission_ready"])
            self.assertNotIn("candidate@", json.dumps(summary))
            self.assertEqual(len(validate.call_args.kwargs["expected_links"]), 4)
            inspect.assert_called_once()
            self.assertTrue((self.root / "job/report.json").is_file())
            self.assertEqual(self.invoke("--authorized", "--trusted-source")[0], 2)
            compile_pdf.assert_called_once()
            self.assertEqual((self.root / "copy.tex").read_bytes(), RAW)

    def test_compile_failure_stops_downstream_checks(self):
        with patch.object(build.compiler, "render_latex_resume", side_effect=RuntimeError("private")), \
             patch.object(build.gate, "validate") as validate:
            code, summary = self.invoke("--authorized", "--trusted-source")
            self.assertEqual((code, summary["quality_gate"]), (2, "NOT RUN"))
            self.assertNotIn("private", json.dumps(summary))
            validate.assert_not_called()

    def test_custom_real_build(self):
        tex = r"\documentclass{article}\pagestyle{empty}\begin{document}Hello\end{document}"
        for name in ("master.tex", "edited.tex"):
            (self.root / name).write_text(tex, encoding="utf-8")
        (self.root / "text.txt").write_text("Hello", encoding="utf-8")
        baseline = self.root / "original.pdf"
        build.compiler.render_latex_resume(self.root / "master.tex", baseline,
                                           engine="xelatex", trusted_source=True)
        self.data.pop("plan")
        self.data.update(route="CUSTOM_LATEX", original="master.tex", source="edited.tex",
                         engine="xelatex", baseline=baseline.name, expected_text="text.txt")
        code, summary = self.invoke("--authorized", "--trusted-source")
        self.assertEqual((code, summary["status"]), (0, "PASS"), summary)
        self.assertEqual(summary["visual_inspection"], "NOT RUN")

    def test_populated_default_real_build(self):
        from test_review_regressions import FACTS
        source = self.root / "copy.tex"
        text = RAW.decode()
        for sample, fact in FACTS.items():
            text = text.replace(sample, fact)
        source.write_bytes(text.encode())
        self.data["plan"]["sha256"] = sha256(source.read_bytes()).hexdigest()
        self.data["baseline"] = "approved.pdf"
        build.compiler.render_latex_resume(source, self.root / "approved.pdf",
                                           engine="xelatex", trusted_source=True)
        code, summary = self.invoke("--authorized", "--trusted-source")
        self.assertIn(code, (0, 1), summary)
        self.assertEqual(summary["quality_gate"], "PASS", summary)
        self.assertFalse(summary["submission_ready"])
        expected = (self.root / "job/expected.txt").read_text(encoding="utf-8")
        self.assertLess(expected.index("Built automated"), expected.index("Developed"))

    def test_stale_manifest_is_actionable_and_private(self):
        self.data["plan"]["sha256"] = "private"
        code, summary = self.invoke("--authorized", "--trusted-source")
        self.assertEqual((code, summary["reason"]), (2, "stale source"))
        self.assertNotIn("private", json.dumps(summary))
        self.assertEqual(summary["build"], "NOT RUN")

    def test_audit_warning_survives_passing_gate(self):
        quality = {"status": "PASS", "checks": {"pdf_geometry": {"status": "PASS"}}}
        audit = {"status": "WARN", "issues": [{"code": "difference"}], "links": {"issues": []}}
        with patch.object(build.compiler, "render_latex_resume", return_value={
                "status": "PASS", "quality_gate": "NOT RUN"}), \
             patch.object(build.gate, "validate", return_value=quality), \
             patch.object(build.audit_pdf, "check", return_value=audit), \
             patch.object(build.visual_qa, "inspect") as inspect:
            code, summary = self.invoke("--authorized", "--trusted-source")
            self.assertEqual((code, summary["status"]), (1, "WARN"))
            inspect.assert_not_called()
