"""Synthetic regression cases; no private resumes."""
import sys
from pathlib import Path
import tempfile
import unittest
import os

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

    def pdf(self, name, text="AI Engineer workflow", link=True, pages=1, diagnostics=False):
        path = self.root / name
        with pymupdf.open() as doc:
            for _ in range(pages):
                p = doc.new_page()
                p.insert_text((72, 72), text)
                if diagnostics:
                    ref = p.get_contents()[0]
                    doc.update_stream(ref, doc.xref_stream(ref) + b"\nunknownop\n")
                if link:
                    p.insert_link({"kind": pymupdf.LINK_URI,
                                   "from": pymupdf.Rect(72, 55, 160, 75),
                                   "uri": "https://example.com/profile"})
            doc.save(path)
        return path

    def test_parser_loss_blocks(self):
        original = self.pdf("original.pdf", text="AI", diagnostics=True)
        self.assertEqual(gate.independent(original)[1], "WARN")
        result = gate.validate(original, original, "AI Engineer workflow")
        self.assertEqual(result["checks"]["poppler_fidelity"]["status"], "FAIL")
        self.assertEqual(result["status"], "FAIL")
        self.assertFalse(result["submission_ready"])

    def test_missing_links_and_extra_pages(self):
        original = self.pdf("original.pdf")
        generated = self.pdf("generated.pdf", link=False, pages=3)
        result = gate.validate(generated, original, "AI Engineer workflow")
        self.assertEqual(result["checks"]["hyperlink_regression"]["status"], "FAIL")
        self.assertEqual(result["checks"]["page_layout"]["status"], "WARN")

    def test_swapped_link_targets_fail(self):
        original = self.root / "links-original.pdf"
        generated = self.root / "links-swapped.pdf"
        for path, mapping in (
            (original, (("Profile", "https://example.com/a"),
                        ("Blog", "https://example.com/b"))),
            (generated, (("Profile", "https://example.com/b"),
                         ("Blog", "https://example.com/a"))),
        ):
            with pymupdf.open() as doc:
                page = doc.new_page()
                y = 72
                for label, uri in mapping:
                    page.insert_text((72, y), label)
                    page.insert_link({"kind": pymupdf.LINK_URI,
                                     "from": pymupdf.Rect(70, y - 14, 160, y + 2),
                                     "uri": uri})
                    y += 36
                doc.save(path)
        result = gate.validate(generated, original, "Profile Blog")
        self.assertEqual(result["checks"]["hyperlink_regression"]["status"], "FAIL")
        self.assertGreater(result["checks"]["hyperlink_regression"]["missing_count"], 0)
        labeled = gate.validate(generated, generated, "Profile Blog",
                                expected_links=[("Profile", "https://example.com/a")])
        self.assertEqual(labeled["checks"]["hyperlink_regression"]["status"], "FAIL")

    def test_missing_poppler_not_pass(self):
        original = self.pdf("original.pdf")
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = str(self.root)
        result = gate.validate(original, original, "AI Engineer workflow")
        self.assertEqual(result["checks"]["poppler_fidelity"]["status"], "NOT RUN")
        self.assertNotEqual(result["status"], "PASS")

    def test_required_phrase_and_unicode(self):
        self.assertEqual(gate.fidelity("workflow 中文", "workﬂow 中 文")["status"], "PASS")
        original = self.pdf("original.pdf")
        result = gate.validate(original, original, "AI Engineer workflow",
                               expected_terms=["AIEngineer"])
        self.assertEqual(result["checks"]["expected_terms"]["status"], "FAIL")

    def test_cjk_and_mixed_expected_terms(self):
        self.assertTrue(gate.has_phrase("軟體工程師", "工程師"))
        self.assertTrue(gate.has_phrase("中文Python", "中文"))
        self.assertTrue(gate.has_phrase("中文Python", "Python"))
        self.assertFalse(gate.has_phrase("AI Engineer", "Engine"))
        english = self.pdf("english.pdf", text="AI Engineer")
        blocked = gate.validate(english, english, "AI Engineer",
                                expected_terms=["Engine"])
        self.assertEqual(blocked["checks"]["expected_terms"]["status"], "FAIL")
        present = gate.validate(english, english, "AI Engineer",
                                expected_terms=["AI Engineer"])
        self.assertEqual(present["checks"]["expected_terms"]["status"], "PASS")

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
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = str(self.root)
        with self.assertRaises(FileNotFoundError):
            latex.render_latex_resume(source, output, engine="xelatex", trusted_source=True)
        self.assertFalse(output.exists())

    def test_compile_failure_includes_concise_hint(self):
        hint = latex.compile_error_hint(
            "/home/user/private/resume.tex:1: Undefined control sequence.\n"
            "! Undefined control sequence.\n"
            "l.1 \\undefinedCommand secret@example.com more private text\n"
        )
        self.assertIn("Undefined control sequence", hint)
        self.assertNotIn("secret@example.com", hint)
        self.assertNotIn("/home/user", hint)
        self.assertNotIn("private text", hint)

        source = self.root / "broken.tex"
        source.write_text("synthetic", encoding="utf-8")
        output = self.root / "broken.pdf"
        fake = self.root / "xelatex"
        fake.write_text(
            "#!/bin/sh\n"
            "echo '/tmp/private/job.tex:1: Undefined control sequence.'\n"
            "echo '! Undefined control sequence.'\n"
            "echo 'l.1 \\undefinedCommand secret@example.com'\n"
            "exit 1\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = str(self.root) + os.pathsep + os.environ["PATH"]
        with self.assertRaises(RuntimeError) as ctx:
            latex.render_latex_resume(source, output, engine="xelatex", trusted_source=True)
        message = str(ctx.exception)
        self.assertIn("compilation failed", message)
        self.assertIn("Undefined control sequence", message)
        self.assertNotIn("secret@example.com", message)
        self.assertNotIn("/tmp/private", message)
        self.assertFalse(output.exists())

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
        report = gate.validate(output, output, "AI Engineer Profile")
        self.assertEqual(report["checks"]["poppler_fidelity"]["status"], "PASS")
        self.assertFalse(report["submission_ready"])


if __name__ == "__main__":
    unittest.main()
