"""Regressions from the 2026-12-31 review; synthetic content only."""
from pathlib import Path
import sys
import tempfile
import unittest

import pymupdf

SKILL = Path(__file__).resolve().parents[1] / "skills/resume-audit"
sys.path.insert(0, str(SKILL / "scripts"))
import audit_pdf
import check_template_lock as lock
import validate_generated_pdf as gate
import visual_qa
from render_latex_resume import render_latex_resume

TEMPLATE = SKILL / "assets/latex/default.tex"
BULLET = "Collaborated on code review, integration testing, and technical documentation."
# Real-looking facts, so the placeholder check only fires when it should.
FACTS = {"Example Candidate": "Alex Demo", "範例姓名": "王小明",
         "candidate@example.com": "alex@demo.test", "Example Organization": "Demo Org",
         "Example Studio": "Demo Studio", "Example Document Index": "Demo Index",
         "Example University": "Demo University", "Example City": "Demo City"}


class ReviewRegressions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = TEMPLATE.read_text(encoding="utf-8")
        for sample, fact in FACTS.items():
            self.source = self.source.replace(sample, fact)

    def compile(self, name, contents):
        folder = self.root / name
        folder.mkdir()
        source = folder / "resume.tex"
        source.write_text(contents, encoding="utf-8")
        output = folder / "resume.pdf"
        render_latex_resume(source, output, engine="xelatex", trusted_source=True)
        return output

    def text(self, pdf):
        return audit_pdf.join_pages(audit_pdf.extract(pdf))

    def test_wrapped_chinese_term(self):
        term = "導入機器學習模型進行排序"
        pdf = self.compile("zh", self.source.replace(BULLET, (
            "負責公司內部文件搜尋平台的後端開發與維運工作，並且與產品團隊合作改善檢索品質，"
            + term + "，建立自動化測試與監控流程。")))
        self.assertNotIn(term, self.text(pdf))  # the phrase really wraps
        report = gate.validate(pdf, pdf, self.text(pdf), expected_terms=[term])
        self.assertEqual(report["checks"]["expected_terms"]["status"], "PASS")
        self.assertTrue(audit_pdf.has_term(self.text(pdf), term))
        self.assertFalse(audit_pdf.has_term("AI Engineer", "AIEngineer"))

    def test_link_that_only_wraps(self):
        link = r"\href{https://demo.test/w}{the complete evaluation report} online."
        short = self.compile("short", self.source.replace(BULLET, "See " + link))
        wrapped = self.compile("wrapped", self.source.replace(BULLET, (
            "Published a long and widely cited write-up on the offline evaluation of "
            "retrieval systems, see " + link)))
        for new, old in ((wrapped, short), (short, wrapped)):
            check = gate.validate(new, old, self.text(new))["checks"]["hyperlink_regression"]
            self.assertEqual(check["status"], "PASS")
        self.assertEqual(audit_pdf.inspect_links(wrapped, [
            ("the complete evaluation report", "https://demo.test/w")])["issues"], [])

    def test_removed_link_needs_approval(self):
        start = self.source.index(r"\resumeSection{Projects}")
        end = self.source.index(r"\resumeSection{Technical Skills}")
        old = self.compile("full", self.source)
        new = self.compile("dropped", self.source[:start] + self.source[end:])
        blocked = gate.validate(new, old, self.text(new))
        self.assertEqual(blocked["checks"]["hyperlink_regression"]["status"], "FAIL")
        approved = gate.validate(new, old, self.text(new),
                                 allowed_removed_links=["https://example.com/project"])
        self.assertEqual(approved["checks"]["hyperlink_regression"]["status"], "PASS")
        self.assertEqual(approved["status"], "PASS")
        self.assertEqual(approved["checks"]["hyperlink_regression"]["approved_removal_count"], 1)
        for required in ("https://example.com/project", ("Project", "https://example.com/project")):
            explicit = gate.validate(new, old, self.text(new), expected_links=[required],
                                     allowed_removed_links=["https://example.com/project"])
            self.assertEqual(explicit["checks"]["hyperlink_regression"]["status"], "FAIL")

    def test_changed_number_fails(self):
        pdf = self.compile("numbers", self.source)
        text = self.text(pdf)
        self.assertEqual(gate.validate(pdf, pdf, text)["checks"]["numbers"]["status"], "PASS")
        wrong = gate.validate(pdf, pdf, text.replace("2018", "2017"))
        self.assertEqual(wrong["status"], "FAIL")

    def test_leftover_sample_content_fails(self):
        pdf = self.compile("sample", TEMPLATE.read_text(encoding="utf-8"))
        check = gate.validate(pdf, pdf, self.text(pdf))["checks"]["template_placeholders"]
        self.assertEqual(check["status"], "FAIL")

    def page(self, draw):
        path = self.root / f"page{len(list(self.root.iterdir()))}.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((72, 72), "Visible text")
            draw(page)
            doc.save(path)
        return [issue["code"] for issue in visual_qa.inspect(path)["issues"]]

    def test_hidden_text(self):
        white = dict(color=(1, 1, 1))
        for draw in (lambda p: p.insert_text((72, 120), "Kubernetes", **white),
                     lambda p: p.insert_text((72, 120), "Kubernetes", fontsize=1),
                     lambda p: p.insert_text((72, 120), "Kubernetes", render_mode=3)):
            self.assertEqual(self.page(draw), ["possible_hidden_text"])

        def banner(page):
            page.draw_rect(pymupdf.Rect(60, 100, 300, 130), fill=(0.1, 0.2, 0.4))
            page.insert_text((72, 120), "White heading", **white)
        self.assertEqual(self.page(banner), [])

    def test_template_lock_commands(self):
        copy = self.root / "copy.tex"
        for command in (r"\write18", r"\openin5=x", r"\openout3=x",
                        r"\read5 to\x", r"\catcode64=11", r"\setmainfont{Arial}",
                        r"\geometry{left=0cm}", r"\renewcommand{\resumeBullet}[1]{#1}"):
            copy.write_text(self.source.replace(BULLET, command), encoding="utf-8")
            report = lock.check(TEMPLATE, copy)
            self.assertEqual(report["issues"], ["forbidden_editable_command"], command)
        copy.write_text(self.source, encoding="utf-8")
        self.assertEqual(lock.check(TEMPLATE, copy)["status"], "PASS")

    def test_escape_hints_name_the_line(self):
        for name, text, hint in (("amp", "Worked with R&D.", "unescaped &"),
                                 ("percent", "Cut cost by 40% overall.", "unescaped %"),
                                 ("hash", "Built C# services.", "unescaped #")):
            with self.assertRaises(RuntimeError) as error:
                self.compile(name, self.source.replace(BULLET, text))
            self.assertIn(hint, str(error.exception))
            self.assertNotIn(str(self.root), str(error.exception))
            if name != "percent":  # TeX notices an unclosed argument only at end of file
                self.assertRegex(str(error.exception), r"\(line \d+\)")

    def test_include_in_a_subfolder(self):
        source = self.root / "main.tex"
        (self.root / "sections").mkdir()
        (self.root / "sections/exp.tex").write_text("Hello", encoding="utf-8")
        source.write_text(r"\documentclass{article}\begin{document}\include{sections/exp}"
                          r"\end{document}", encoding="utf-8")
        report = render_latex_resume(source, self.root / "main.pdf", engine="xelatex",
                                     trusted_source=True)
        self.assertEqual(report["status"], "PASS")

    def test_visible_address_matches_target(self):
        wrong = (("github.com/alice", "https://github.com/bob"),
                 ("www.demo.test", "https://other.test"),
                 ("a@demo.test", "mailto:b@demo.test"),
                 ("https://demo.test/a", "https://demo.test/b"))
        right = (("github.com/alice", "https://www.github.com/alice/"),
                 ("https://demo.test", "https://demo.test/"),
                 ("a@demo.test", "mailto:a@demo.test?subject=Hi"),
                 ("Node.js", "https://nodejs.org"), ("CI/CD", "https://demo.test"),
                 ("Portfolio", "https://demo.test"))
        for label, uri in wrong:
            self.assertTrue(audit_pdf.label_disagrees(label, uri), label)
        for label, uri in right:
            self.assertFalse(audit_pdf.label_disagrees(label, uri), label)
        self.assertIsNone(audit_pdf.inspect_uri("tel:+886912345678"))
        self.assertEqual(audit_pdf.inspect_uri("tel:x"), "malformed_link_target")


if __name__ == "__main__":
    unittest.main()
