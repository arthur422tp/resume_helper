"""Regression tests for the optional single-file template."""
from pathlib import Path
import json
from collections import Counter
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/resume-audit"
sys.path.insert(0, str(SKILL / "scripts"))
import check_template_lock as lock
import pymupdf
from render_latex_resume import latex_env, render_latex_resume
from validate_generated_pdf import independent, validate, link_counts, normalize
import audit_pdf
import visual_qa

TEMPLATE = SKILL / "assets/latex/default.tex"


class TemplateTests(unittest.TestCase):
    def test_edit_content_preserve_style(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "resume.tex"
            copy.write_bytes(TEMPLATE.read_bytes().replace(
                b"Example Candidate", b"Synthetic Candidate"))
            self.assertEqual(lock.check(TEMPLATE, copy)["status"], "PASS")
            copy.write_bytes(copy.read_bytes().replace(b"left=1.46cm", b"left=2cm"))
            self.assertEqual(lock.check(TEMPLATE, copy)["status"], "FAIL")

    def test_begin_document_outside_editable_region(self):
        prefix, suffix = lock.protected_parts(TEMPLATE)
        self.assertIn(rb"\begin{document}", prefix)
        self.assertNotIn(rb"\begin{document}", lock.editable_bytes(TEMPLATE))
        self.assertIn(rb"\end{document}", suffix)

    def test_editable_blacklist_rejects_file_io(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "resume.tex"
            text = TEMPLATE.read_text(encoding="utf-8")
            poisoned = text.replace(
                r"\resumeBullet{Developed \textbf{backend services}",
                r"\openin\myfile=/etc/hostname \read\myfile to\x "
                r"\resumeBullet{Developed \textbf{backend services}",
                1,
            )
            copy.write_text(poisoned, encoding="utf-8")
            report = lock.check(TEMPLATE, copy)
            self.assertEqual(report["status"], "FAIL")
            self.assertIn("forbidden_editable_command", report.get("issues", []))

    def test_missing_or_duplicate_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "resume.tex"
            for replacement in (b"", lock.BEGIN + b"\n" + lock.BEGIN):
                copy.write_bytes(TEMPLATE.read_bytes().replace(lock.BEGIN, replacement))
                with self.assertRaises(ValueError):
                    lock.check(TEMPLATE, copy)

    def test_custom_preamble_ignores_comment_and_accepts_spaced_boundary(self):
        source = (r"\documentclass{article}" "\n"
                  r"% \begin{document} comes later." "\n"
                  r"\usepackage[margin=2cm]{geometry}" "\n"
                  r"\begin {document}" "\n"
                  r"Experience" "\n" r"\end{document}" "\n")
        with tempfile.TemporaryDirectory() as tmp:
            original = Path(tmp) / "master.tex"
            edited = Path(tmp) / "copy.tex"
            original.write_text(source, encoding="utf-8")
            edited.write_text(source.replace("Experience", "Projects"), encoding="utf-8")
            report = lock.check(original, edited)
            self.assertEqual((report["mode"], report["status"]), ("custom_preamble", "PASS"))
            edited.write_text(source.replace("2cm", "1cm"), encoding="utf-8")
            self.assertEqual(lock.check(original, edited)["issues"], ["preamble_changed"])
            edited.write_text(source.replace(r"\begin {document}", ""), encoding="utf-8")
            with self.assertRaises(ValueError):
                lock.check(original, edited)

    def test_broken_marker_contract_does_not_downgrade_to_preamble(self):
        with tempfile.TemporaryDirectory() as tmp:
            damaged = Path(tmp) / "master.tex"
            damaged.write_bytes(TEMPLATE.read_bytes().replace(lock.BEGIN, b""))
            with self.assertRaises(ValueError):
                lock.check(damaged, damaged)

    def test_inline_emphasis_examples(self):
        ref = "references/inline-emphasis.md"
        self.assertIn(ref, (SKILL / "SKILL.md").read_text(encoding="utf8"))
        guide = (SKILL / ref).read_text(encoding="utf8")
        bullets = guide.split("~~~tex\n")[1].split("~~~")[0]
        template = TEMPLATE.read_text(encoding="utf8")
        start = template.index(r"\newcommand{\resumeBullet}")
        macro = template[start:template.index(r"\newcommand", start + 1)]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "examples.tex"
            pdf = src.with_suffix(".pdf")
            src.write_text(r"\documentclass{article}\pagestyle{empty}" + "\n" + macro
                           + r"\begin{document}" + "\n" + bullets + r"\end{document}",
                           encoding="utf8")
            render_latex_resume(src, pdf, engine="xelatex", trusted_source=True)
            with pymupdf.open(pdf) as doc:
                # PyMuPDF may split a bold phrase into word and whitespace spans.
                # Check the highlighted words on each bullet independently.
                bold_by_line = []
                for block in doc[0].get_text("dict")["blocks"]:
                    for line in block["lines"]:
                        bold = "".join(span["text"] for span in line["spans"]
                                       if span["flags"] & pymupdf.TEXT_FONT_BOLD)
                        bold_by_line.append(" ".join(bold.split()))
                self.assertEqual(bold_by_line, ["FastAPI", "regression tests"])
                pop, status, _ = independent(pdf)
                self.assertEqual(status, "PASS")
                for text in (doc[0].get_text(), pop):
                    self.assertEqual(" ".join(text.split()).count(
                        "Built regression tests for a FastAPI service."), 2)

    def test_template_contract(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        for token in (r"\setmainfont{Liberation Serif}",
                      r"\setCJKmainfont{Noto Sans CJK TC}",
                      r"\resumeBullet", r"\resumeHeader", "Example Candidate",
                      "candidate@example.com", "Jake Gutierrez"):
            self.assertIn(token, text)
        self.assertTrue((TEMPLATE.parent / "LICENSE-MIT.txt").is_file())
        self.assertIn("assets/latex/default.tex", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(lock.check(TEMPLATE, TEMPLATE)["status"], "PASS")

    def test_compiler_sets_paranoid_openin(self):
        env = latex_env({})
        self.assertEqual(env.get("openin_any"), "p")
        self.assertEqual(env.get("openout_any"), "p")

    def test_default_template_smoke_compile(self):
        fixtures = Path(__file__).parent / "fixtures"
        expected = (fixtures / "default_expected.txt").read_text(encoding="utf8")
        links = json.loads((fixtures / "default_expected_links.json").read_text(encoding="utf8"))
        original = TEMPLATE.read_text(encoding="utf8")

        with tempfile.TemporaryDirectory() as tmp:
            def compile_copy(name, contents):
                src = Path(tmp) / (name + ".tex")
                src.write_text(contents, encoding="utf8")
                pdf = src.with_suffix(".pdf")
                self.assertEqual(lock.check(TEMPLATE, src)["status"], "PASS")
                render_latex_resume(src, pdf, engine="xelatex", trusted_source=True)
                return pdf

            pdf = compile_copy("default", original)
            pop, status, _ = independent(pdf)
            self.assertEqual(status, "PASS")
            with pymupdf.open(pdf) as doc:
                self.assertEqual(len(doc), 1)
                self.assertAlmostEqual(doc[0].rect.width, 595.28, delta=1)
                self.assertAlmostEqual(doc[0].rect.height, 841.89, delta=1)
                raw = doc[0].get_text()
            for engine, text in (("PyMuPDF", raw), ("Poppler", pop)):
                # The math separator may map to U+2223 or ASCII vertical bar.
                with self.subTest(engine=engine):
                    self.assertEqual(normalize(text).replace("∣", "|"), normalize(expected))
            self.assertEqual(link_counts(pdf), Counter(
                (audit_pdf.normalize(label), uri) for label, uri in links))
            geo = visual_qa.inspect(pdf)
            self.assertEqual(geo["status"], "PASS", geo["issues"])
            self.assertEqual(geo["visual_inspection"], "NOT RUN")

            start = original.index(r"\resumeJob{Example Studio}")
            end = original.index(r"\resumeSection{Projects}")
            damaged = compile_copy("missing-job", original[:start] + original[end:])
            gate = validate(damaged, pdf, expected, expected_terms=["Example Studio"],
                            expected_links=links)
            self.assertEqual(gate["status"], "FAIL")
            for key in ("pymupdf_fidelity", "poppler_fidelity", "expected_terms"):
                self.assertEqual(gate["checks"][key]["status"], "FAIL", key)
            self.assertFalse(gate["submission_ready"])


if __name__ == "__main__":
    unittest.main()
