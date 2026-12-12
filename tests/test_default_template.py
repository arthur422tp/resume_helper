"""Regression tests for the optional single-file template."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/resume-audit"
sys.path.insert(0, str(SKILL / "scripts"))
import check_template_lock as lock
import pymupdf
from render_latex_resume import latex_env, render_latex_resume
from validate_generated_pdf import independent, validate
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
        if shutil.which("xelatex") is None:
            self.skipTest("xelatex unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "default.tex"
            pdf = Path(tmp) / "default.pdf"
            shutil.copy2(TEMPLATE, src)
            result = render_latex_resume(src, pdf, engine="xelatex", trusted_source=True)
            self.assertEqual(result["status"], "PASS")
            expected = (Path(tmp) / "expected.txt")
            with pymupdf.open(pdf) as doc:
                text = "\n".join(page.get_text() for page in doc)
            expected.write_text(text, encoding="utf-8")
            gate = validate(pdf, pdf, text, expected_terms=["Example Candidate", "範例姓名"])
            self.assertNotEqual(gate["status"], "FAIL")
            self.assertFalse(gate["submission_ready"])
            geo = visual_qa.inspect(pdf)
            self.assertIn(geo["status"], ("PASS", "WARN"))
            self.assertEqual(geo["visual_inspection"], "NOT RUN")


if __name__ == "__main__":
    unittest.main()
