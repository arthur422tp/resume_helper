"""Synthetic regression cases; no private resumes."""
import json
import subprocess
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
import audit_pdf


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

    def test_reference_form_feed_fails_in_api_and_cli(self):
        pdf = self.pdf("output.pdf", link=False)
        extracted = subprocess.check_output(["pdftotext", str(pdf), "-"], text=True)
        self.assertIn("\f", extracted)
        report = gate.validate(pdf, pdf, extracted)
        self.assertEqual((report["status"], report["error"]),
                         ("FAIL", "expected_text_contains_form_feed"))
        expected = self.root / "expected.txt"
        expected.write_text(extracted, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_generated_pdf.py"), str(pdf),
             "--baseline", str(pdf), "--expected-text", str(expected)],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), report)
        written = gate.validate(pdf, pdf, "AI Engineer workflow")
        self.assertEqual(written["checks"]["numbers"]["status"], "PASS")

    def test_baseline_numbers_are_opt_in_and_nonblocking(self):
        font_buffer = pymupdf.Font("tiro").buffer
        original = self.root / "original.pdf"
        revised = self.root / "revised.pdf"
        new_text = "Served 10000 requests across 40 teams"
        for path, text in ((original, "Served 10,000 requests across 14 teams"), (revised, new_text)):
            with pymupdf.open() as doc:
                page = doc.new_page()
                page.insert_font(fontname="TestFont", fontbuffer=font_buffer)
                page.insert_text((72, 72), text, fontname="TestFont")
                doc.save(path)
        plain = gate.validate(revised, original, new_text)
        self.assertNotIn("advisories", plain)
        reviewed = gate.validate(revised, original, new_text, check_baseline_numbers=True)
        self.assertEqual(plain["status"], "PASS")
        self.assertEqual(reviewed["status"], "PASS")
        self.assertEqual(reviewed["advisories"]["numbers_vs_baseline"],
                         {"status": "WARN", "new_count": 2})
        bad_reference = gate.validate(revised, original, new_text.replace("40", "99"),
                                      check_baseline_numbers=True)
        self.assertEqual(bad_reference["checks"]["numbers"]["status"], "FAIL")
        self.assertEqual(bad_reference["status"], "FAIL")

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
        output = self.root / "broken.pdf"
        for command, expected in [
            (r"\undefinedCommand", "Undefined control sequence"),
            (r"\PackageError{cv}{Demo Name 0912345678 secret@example.com}{help}",
             "inspect locally using the approved toolchain"),
        ]:
            source.write_text(r"\documentclass{article}\begin{document}" + command
                              + r"\end{document}", encoding="utf-8")
            with self.assertRaises(RuntimeError) as ctx:
                latex.render_latex_resume(source, output, engine="xelatex", trusted_source=True)
            message = str(ctx.exception)
            self.assertIn(expected, message)
            for private in ("Demo Name", "0912345678", "secret@example.com", str(self.root)):
                self.assertNotIn(private, message)
            self.assertFalse(output.exists())

    def test_repeated_link_counts(self):
        for label in ("GitHub", ""):
            paths = []
            for n in range(4):
                path = self.root / f"{label}-{n}.pdf"
                with pymupdf.open() as doc:
                    page = doc.new_page()
                    page.insert_text((72, 40), "Portfolio")
                    for i in range(3):
                        y = 72 + 32 * i
                        if label:
                            page.insert_text((72, y), label)
                        if i < n:
                            page.insert_link({"kind": pymupdf.LINK_URI,
                                              "from": pymupdf.Rect(70, y-14, 150, y+2),
                                              "uri": "https://example.com/project"})
                    doc.save(path)
                paths.append(path)
            for before, original in enumerate(paths):
                for after, revised in enumerate(paths):
                    report = gate.validate(revised, original, "Portfolio" + (" " + label)*3)
                    check = report["checks"]["hyperlink_regression"]
                    self.assertEqual(check["missing_count"], max(0, before-after))
                    self.assertEqual(check["status"], "FAIL" if after < before else "PASS")

    def test_unicode_word_edges(self):
        for match in (gate.has_phrase, audit_pdf.has_term):
            for word in ("Café", "Ελλάδα", "Москва", "Python", "C++"):
                for prefix, suffix in [("中文", ""), ("", "工程師"), ("(", ")")]:
                    self.assertTrue(match(prefix + word + suffix, word))
                self.assertFalse(match(word + "17", word))
                self.assertFalse(match("é" + word, word))
            self.assertFalse(match("Café", "Caf"))

    def test_c_family_term_boundaries(self):
        for match in (gate.has_phrase, audit_pdf.has_term):
            for listed in ("C", "C++", "C#"):
                for requested in ("C", "C++", "C#"):
                    with self.subTest(matcher=match, listed=listed, requested=requested):
                        self.assertEqual(match("熟悉" + listed + "開發", requested),
                                         listed == requested)
            self.assertTrue(match("C/C++", "C"))
            self.assertFalse(match("using C++", "using C"))
        pdf = self.pdf("skills.pdf", text="Python and C++")
        report = audit_pdf.check(pdf, target_terms=["C", "C++", "C#"])
        self.assertEqual([item["status"] for item in report["target_term_coverage"]],
                         ["ABSENT", "PRESENT", "ABSENT"])

    def test_url_link_labels_cli(self):
        path = self.root / "links.pdf"
        uri = "https://example.com/profile"
        query = uri + "?next=https://example.org/a=b"
        literal = uri + "=https://example.org/path"
        with pymupdf.open() as doc:
            page = doc.new_page()
            for y, target in [(72, uri), (108, query), (144, literal)]:
                page.insert_text((72, y), target)
                page.insert_link({"kind": pymupdf.LINK_URI, "uri": target,
                                  "from": page.search_for(target)[-1]})
            doc.save(path)
        text = self.root / "intended.txt"
        text.write_text("\n".join((uri, query, literal)), encoding="utf8")
        for args, status in [
            (["--expected-link", uri + "=" + uri], "PASS"),
            (["--expected-link", query], "PASS"),
            (["--expected-link", literal], "PASS"),
            (["--expected-link-pair", query, query], "PASS"),
            (["--expected-link-pair", query, uri], "FAIL"),
            (["--expected-link", uri + "=https://example.org/wrong"], "FAIL"),
        ]:
            with self.subTest(args=args):
                proc = subprocess.run([sys.executable, str(SCRIPTS / "validate_generated_pdf.py"),
                                       str(path), "--baseline", str(path), "--expected-text",
                                       str(text), *args], capture_output=True, text=True)
                self.assertTrue(proc.stdout, proc.stderr)
                check = json.loads(proc.stdout)["checks"]["hyperlink_regression"]
                self.assertEqual(check["status"], status)

        audit = subprocess.run([sys.executable, str(SCRIPTS / "audit_pdf.py"), "check",
                                str(path), "--expected-link-pair", query, query],
                               capture_output=True, text=True, check=True)
        self.assertFalse(any(issue["code"].startswith("expected_link_")
                             for issue in json.loads(audit.stdout)["links"]["issues"]))

    def test_expected_link_cli(self):
        pdf = self.pdf("profile.pdf", text="Profile")
        text = self.root / "intended.txt"
        text.write_text("Profile", encoding="utf8")
        uri = "https://example.com/profile"
        self.assertEqual(gate.parse_expected_link(uri + "?a=b"), uri + "?a=b")
        for value, status in [(uri, "PASS"), ("Profile=" + uri, "PASS"),
                              (uri + "?a=b", "FAIL"), ("Other=" + uri, "FAIL")]:
            run = subprocess.run([sys.executable, str(SCRIPTS / "validate_generated_pdf.py"),
                                  str(pdf), "--baseline", str(pdf), "--expected-text", str(text),
                                  "--expected-link", value], capture_output=True, text=True)
            report = json.loads(run.stdout)
            self.assertEqual(report["checks"]["hyperlink_regression"]["status"], status)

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
