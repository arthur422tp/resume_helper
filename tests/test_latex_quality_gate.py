"""Synthetic regression cases; no private resumes."""
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import shutil

import pymupdf

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/resume-audit/scripts"
sys.path.insert(0, str(SCRIPTS))
import render_latex_resume as latex
import validate_generated_pdf as gate


class QualityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def pdf(self, name, text="AI Engineer workflow", link=True, pages=1):
        path = self.root / name
        with pymupdf.open() as doc:
            for _ in range(pages):
                p = doc.new_page()
                p.insert_text((72, 72), text)
                if link:
                    p.insert_link({"kind": pymupdf.LINK_URI,
                                   "from": pymupdf.Rect(72, 55, 160, 75),
                                   "uri": "https://example.com/profile"})
            doc.save(path)
        return path

    def test_parser_loss_blocks(self):
        original = self.pdf("original.pdf")
        with patch.object(gate, "independent", return_value=("AI", "WARN", "diagnostics")):
            result = gate.validate(original, original, "AI Engineer workflow")
        self.assertEqual(result["checks"]["poppler_fidelity"]["status"], "FAIL")
        self.assertEqual(result["status"], "FAIL")
        self.assertFalse(result["submission_ready"])

    def test_missing_links_and_extra_pages(self):
        original = self.pdf("original.pdf")
        generated = self.pdf("generated.pdf", link=False, pages=3)
        with patch.object(gate, "independent", return_value=("AI Engineer workflow", "PASS", "")):
            result = gate.validate(generated, original, "AI Engineer workflow")
        self.assertEqual(result["checks"]["hyperlink_regression"]["status"], "FAIL")
        self.assertEqual(result["checks"]["page_layout"]["status"], "WARN")

    def test_missing_poppler_not_pass(self):
        original = self.pdf("original.pdf")
        with patch.object(gate, "independent", return_value=(None, "NOT RUN", "missing")):
            result = gate.validate(original, original, "AI Engineer workflow")
        self.assertEqual(result["checks"]["poppler_fidelity"]["status"], "NOT RUN")
        self.assertNotEqual(result["status"], "PASS")

    def test_required_phrase_and_unicode(self):
        self.assertEqual(gate.fidelity("workflow 中文", "workﬂow 中 文")["status"], "PASS")
        original = self.pdf("original.pdf")
        with patch.object(gate, "independent", return_value=("AI Engineer workflow", "PASS", "")):
            result = gate.validate(original, original, "AI Engineer workflow",
                                   expected_terms=["AIEngineer"])
        self.assertEqual(result["checks"]["expected_terms"]["status"], "FAIL")

    def test_untrusted_and_existing_output(self):
        source = self.root / "resume.tex"
        source.write_text("synthetic", encoding="utf-8")
        output = self.pdf("existing.pdf")
        before = output.read_bytes()
        with self.assertRaises(ValueError):
            latex.render_latex_resume(source, output, engine="xelatex")
        with self.assertRaises(FileExistsError):
            latex.render_latex_resume(source, output, engine="xelatex", trusted_source=True)
        self.assertEqual(output.read_bytes(), before)

    def test_missing_engine_reports_unavailable(self):
        source = self.root / "resume.tex"
        source.write_text("synthetic", encoding="utf-8")
        output = self.root / "output.pdf"
        with patch.object(latex.shutil, "which", return_value=None):
            with self.assertRaises(FileNotFoundError):
                latex.render_latex_resume(source, output, engine="xelatex", trusted_source=True)
        self.assertFalse(output.exists())

    @unittest.skipUnless(shutil.which("xelatex"), "optional XeLaTeX not installed")
    def test_real_xelatex(self):
        source = self.root / "resume.tex"
        source.write_text(r"\documentclass{article}\usepackage{hyperref}"
                          r"\pagestyle{empty}\begin{document}"
                          r"AI Engineer \href{https://example.com/profile}{Profile}"
                          r"\end{document}", encoding="utf-8")
        before = source.read_bytes()
        output = self.root / "output.pdf"
        result = latex.render_latex_resume(source, output, engine="xelatex", trusted_source=True)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(source.read_bytes(), before)
        text, links, *_ = gate.snapshot(output)
        self.assertIn("AI Engineer", text)
        self.assertIn("https://example.com/profile", links)
        if shutil.which("pdftotext"):
            report = gate.validate(output, output, "AI Engineer Profile")
            self.assertEqual(report["checks"]["poppler_fidelity"]["status"], "PASS")
            self.assertFalse(report["submission_ready"])


if __name__ == "__main__":
    unittest.main()
