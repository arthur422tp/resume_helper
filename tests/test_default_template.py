"""Regression tests for the optional single-file template."""
from pathlib import Path
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/resume-audit"
sys.path.insert(0, str(SKILL / "scripts"))
import check_template_lock as lock
import pymupdf
from render_latex_resume import render_latex_resume
from validate_generated_pdf import independent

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


if __name__ == "__main__":
    unittest.main()
