"""Deterministic PDF geometry regression tests (not visual inspection)."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import pymupdf

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "resume-audit" / "scripts" / "visual_qa.py"
spec = importlib.util.spec_from_file_location("visual_qa", SCRIPT)
visual = importlib.util.module_from_spec(spec)
spec.loader.exec_module(visual)


class VisualQaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_overflow_outside_page_is_warn(self):
        path = self.root / "overflow.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=200, height=200)
            page.insert_text((-20, 100), "OVERFLOW_TEXT_BLOCK", fontsize=20)
            doc.save(path)
        report = visual.inspect(path)
        self.assertEqual(report["dimension"], "pdf_geometry")
        self.assertIn(report["status"], {"WARN", "FAIL"})
        self.assertIn("page_overflow", {issue["code"] for issue in report["issues"]})

    def test_rotated_page_bounds(self):
        for rotation in (0, 90, 180, 270):
            with self.subTest(rotation=rotation):
                path = self.root / f"rotated-{rotation}.pdf"
                with pymupdf.open() as doc:
                    for x in (100, -2):
                        page = doc.new_page(width=360, height=540)
                        page.set_cropbox(pymupdf.Rect(20, 30, 320, 510))
                        page.insert_text((x, 420), "Resume experience")
                        page.set_rotation(rotation)
                    doc.save(path)
                report = visual.inspect(path)
                self.assertEqual([(issue["page"], issue["code"]) for issue in report["issues"]],
                                 [(2, "page_overflow")])
                expected_size = (480, 300) if rotation in (90, 270) else (300, 480)
                page = report["pages"][0]
                self.assertEqual((page["width"], page["height"]), expected_size)

    def test_substantial_overlapping_text_is_warn(self):
        path = self.root / "overlap.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=400, height=400)
            page.insert_textbox(
                pymupdf.Rect(72, 100, 300, 140),
                "First block of resume text that is long",
                fontsize=14,
            )
            page.insert_textbox(
                pymupdf.Rect(90, 110, 320, 150),
                "Second block overlapping the first",
                fontsize=14,
            )
            doc.save(path)
        report = visual.inspect(path)
        self.assertIn(report["status"], {"WARN", "FAIL"})
        self.assertIn("text_span_overlap", {issue["code"] for issue in report["issues"]})

    def test_clean_page_passes_geometry_but_not_visual_inspection(self):
        path = self.root / "clean.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((72, 72), "Clean resume line", fontsize=12)
            page.insert_text((72, 100), "Another spaced line", fontsize=12)
            doc.save(path)
        report = visual.inspect(path)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["dimension"], "pdf_geometry")
        self.assertEqual(report["visual_inspection"], "NOT RUN")

    def test_page_without_text_is_not_mislabeled_as_empty(self):
        path = self.root / "image-only.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.draw_rect(pymupdf.Rect(50, 50, 150, 150), color=(0, 0, 0))
            doc.save(path)
        report = visual.inspect(path)
        issue = next(item for item in report["issues"] if item["code"] == "no_extractable_text")
        self.assertFalse(issue["has_images"])
        self.assertNotIn("empty_page", {item["code"] for item in report["issues"]})


if __name__ == "__main__":
    unittest.main()