"""False warnings, repeated output and label reading in audit_pdf; synthetic content."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pymupdf

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/resume-audit/scripts"
sys.path.insert(0, str(SCRIPTS))
import audit_pdf


class AuditEfficiencyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "links.pdf"

    def save(self, *links):
        with pymupdf.open() as doc:
            page = doc.new_page()
            for row, (label, uri) in enumerate(links):
                y = 72 + 30 * row
                page.insert_text((72, y), label)
                page.insert_link({"kind": pymupdf.LINK_URI, "uri": uri,
                                  "from": pymupdf.Rect(70, y - 14, 300, y + 4)})
            doc.save(self.path)

    def codes(self):
        return [issue["code"] for issue in audit_pdf.inspect_links(self.path)["issues"]]

    def test_spaces_between_cjk_and_latin(self):
        self.assertIsNone(audit_pdf.compare_text("使用Python 開發3 個系統", "使用 Python 開發 3個系統"))
        for changed in ("使用 Python 系統", "使用 Pythons 開發 3 個系統"):
            self.assertEqual(audit_pdf.compare_text("使用 Python 開發 3 個系統", changed)["severity"],
                             "WARN")

    def test_wrapped_visible_address(self):
        uri = "https://github.com/alex/long-report"
        self.save(("github.com/", uri), ("alex/", uri), ("long-report", uri))
        self.assertEqual(self.codes(), [])
        for first in ("github.com/alex/", "https://github.com/alex/"):
            self.save((first, uri), ("long-report", uri))
            self.assertEqual(self.codes(), [])
        self.save(("github.com/alex/", uri), ("other-report", uri))
        self.assertEqual(self.codes(), ["literal_link_label_mismatch"])
        self.save(("github.com/alex/", uri), ("long-report", "https://demo.test"))
        self.assertEqual(self.codes(), ["literal_link_label_mismatch"])

    def test_label_reader_matches_get_textbox(self):
        self.save(("Profile", "https://demo.test/a"), ("Blog and notes", "https://demo.test/b"))
        with pymupdf.open(self.path) as doc:
            page = doc[0]
            read = audit_pdf._label_reader(page)
            for link in page.get_links():
                for grow in ((0, 0, 0, 0), (-20, -30, 20, 30), (6, 3, -190, -3)):
                    rect = link["from"] + grow
                    self.assertEqual(read(rect), page.get_textbox(rect).strip())

    def test_include_text_is_not_repeated_or_escaped(self):
        with pymupdf.open() as doc:
            doc.new_page().insert_text((72, 72), "Built APIs 後端工程師", fontname="china-t")
            doc.save(self.path)
        run = subprocess.run([sys.executable, str(SCRIPTS / "audit_pdf.py"), "check",
                              str(self.path), "--include-text"], capture_output=True, check=True)
        output = run.stdout.decode("utf-8")
        self.assertEqual(output.count("後端工程師"), 1)
        compact = json.loads(output)
        self.assertNotIn("sorted", compact["extracted_pages"][0])
        self.assertNotIn("poppler_layout_text", compact)
        full = audit_pdf.check(self.path, include_all_text=True)
        self.assertIn("sorted", full["extracted_pages"][0])
        if full["independent_extractor"]["status"] == "RUN":
            self.assertIn("poppler_layout_text", full)


if __name__ == "__main__":
    unittest.main()
