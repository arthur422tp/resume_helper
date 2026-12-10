import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pymupdf

SCRIPT = Path(__file__).resolve().parents[1] / "skills/resume-audit/scripts/audit_pdf.py"
spec = importlib.util.spec_from_file_location("audit_pdf", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def pdf(self, name, text=None):
        path = self.root / name
        with pymupdf.open() as doc:
            page = doc.new_page()
            if text:
                page.insert_text((72, 72), text)
            doc.save(path)
        return path

    def test_terms(self):
        self.assertTrue(audit.has_term("AI/ML\nEngineer", "ai/ml engineer"))
        self.assertFalse(audit.has_term("AI/MLEngineer", "AI/ML Engineer"))
        self.assertFalse(audit.has_term("Pythonista", "Python"))
        self.assertTrue(audit.has_term("C++ and RAG", "C++"))
        with self.assertRaises(ValueError):
            audit.has_term("text", " ")

    def test_unicode(self):
        codes = {i["code"] for i in audit.inspect_text("正常\ufffd\ue001\x01")}
        self.assertEqual(codes, {"replacement_character", "private_use_character",
                                 "unexpected_control_character"})
        self.assertEqual(audit.inspect_text("正常 FastAPI\n"), [])

    def test_pdf_and_privacy(self):
        path = self.pdf("resume.pdf", "Python LangGraph")
        with patch.object(audit, "poppler", return_value={"status": "NOT RUN"}):
            report = audit.check(path, ["Python", "RAG"])
            self.assertEqual(report["status"], "WARN")
            self.assertTrue(report["term_coverage"][0]["found"]["pymupdf_raw"])
            self.assertFalse(report["term_coverage"][1]["found"]["pymupdf_raw"])
            self.assertNotIn("extracted_pages", report)
            self.assertIn("extracted_pages", audit.check(path, [], True))

    def test_empty_page(self):
        with patch.object(audit, "poppler", return_value={"status": "NOT RUN"}):
            report = audit.check(self.pdf("empty.pdf"), [])
        self.assertIn("no_extractable_text", {x["code"] for x in report["issues"]})

    def test_diff(self):
        report = audit.compare(self.pdf("old.pdf", "Python RAG"),
                               self.pdf("new.pdf", "Python LangGraph"), ["RAG"])
        self.assertEqual(report["term_changes"], [{"term": "RAG", "old": True, "new": False}])
        self.assertIn("-Python RAG", report["diff"])
        self.assertIn("+Python LangGraph", report["diff"])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            audit.extract(self.root / "missing.pdf")

    def test_poppler_unavailable(self):
        with patch.object(audit.shutil, "which", return_value=None):
            self.assertEqual(audit.poppler("unused.pdf")["status"], "NOT RUN")


if __name__ == "__main__":
    unittest.main()
