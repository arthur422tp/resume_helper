import importlib.util
from pathlib import Path
import tempfile
import unittest
import os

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

    def test_cjk_and_mixed_term_boundaries(self):
        self.assertFalse(audit.has_term("Engineer", "Engine"))
        self.assertTrue(audit.has_term("軟體工程師", "工程師"))
        self.assertTrue(audit.has_term("中文Python", "中文"))
        self.assertTrue(audit.has_term("中文Python", "Python"))
        self.assertTrue(audit.has_term("經驗 AI Engineer 實作", "AI Engineer"))

    def test_unicode(self):
        codes = {i["code"] for i in audit.inspect_text("正常\ufffd\ue001\x01")}
        self.assertEqual(codes, {"replacement_character", "private_use_character",
                                 "unexpected_control_character"})
        self.assertEqual(audit.inspect_text("正常 FastAPI\n"), [])

    def test_pdf_and_privacy(self):
        path = self.pdf("resume.pdf", "Python LangGraph")
        report = audit.check(path, ["Python", "RAG"])
        self.assertEqual(report["status"], "WARN")
        self.assertTrue(report["term_coverage"][0]["found"]["pymupdf_raw"])
        self.assertFalse(report["term_coverage"][1]["found"]["pymupdf_raw"])
        self.assertNotIn("extracted_pages", report)
        self.assertIn("extracted_pages", audit.check(path, [], True))

    def test_empty_page(self):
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
        path = self.pdf("resume.pdf", "Python")
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = str(self.root)
        self.assertEqual(audit.poppler(path), {"status": "NOT RUN", "reason": "pdftotext unavailable"})


    def test_reorder_classification(self):
        self.assertIsNone(audit.compare_text("A B", "a  b"))
        self.assertEqual(audit.compare_text("Name 中文 Python", "中文 Name Python")["severity"], "INFO")
        a = " ".join(str(i) for i in range(12))
        b = " ".join(str(i) for i in reversed(range(12)))
        self.assertEqual(audit.compare_text(a, b)["code"], "broad_token_reorder")
        self.assertEqual(audit.compare_text("Python RAG", "Python")["missing_token_count"], 1)
        self.assertEqual(audit.compare_text("AI Engineer", "AIEngineer")["severity"], "WARN")

    def test_target_terms_do_not_warn(self):
        path = self.pdf("resume.pdf", "Python LangGraph")
        report = audit.check(path, ["Python"], target_terms=["RAG", "Python"])
        self.assertEqual(report["status"], "PASS")
        self.assertEqual([t["status"] for t in report["target_term_coverage"]], ["ABSENT", "PRESENT"])
        self.assertEqual(report["issues"], [])

    def test_expected_term_missing(self):
        report = audit.check(self.pdf("merged.pdf", "AIEngineer"), ["AI Engineer"])
        self.assertEqual(report["status"], "WARN")
        self.assertIn("expected_visible_term_missing", {i["code"] for i in report["issues"]})

    def test_link_inspection_and_privacy(self):
        path = self.root / "links.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((72, 72), "Profile")
            page.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(70, 55, 150, 76),
                              "uri": "https://example.com/old"})
            doc.save(path)
        result = audit.inspect_links(path, [("Profile", "https://example.com/new")])
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["issues"][0]["code"], "expected_link_target_mismatch")
        self.assertNotIn("records", result)
        self.assertEqual(result["reachability"], "NOT RUN")
        self.assertEqual(audit.inspect_links(path, include_links=True)["records"][0]["label"], "Profile")
        self.assertEqual(audit.inspect_links(path, [("Profile", "https://example.com/old")])["issues"], [])
        self.assertEqual(audit.inspect_links(path, [("Other", "https://example.com")])["issues"][0]["code"],
                         "expected_link_label_missing")

    def test_uri_syntax(self):
        self.assertIsNone(audit.inspect_uri("https://example.com/path"))
        self.assertIsNone(audit.inspect_uri("mailto:test@example.com"))
        self.assertEqual(audit.inspect_uri("https:///path"), "malformed_link_target")
        self.assertEqual(audit.inspect_uri("https://example.com:bad"), "malformed_link_target")
        self.assertEqual(audit.inspect_uri("file:///tmp/example"), "unsupported_link_scheme")


if __name__ == "__main__":
    unittest.main()
