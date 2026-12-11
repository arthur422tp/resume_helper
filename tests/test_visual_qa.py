"""Later-phase deterministic visual QA (PRODUCT_DIRECTION §6)."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import pymupdf

SCRIPT = Path(__file__).resolve().parents[1] / "skills/resume-audit/scripts/visual_qa.py"
spec = importlib.util.spec_from_file_location("visual_qa", SCRIPT)
visual = importlib.util.module_from_spec(spec)


class VisualQaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        # Load after fixtures helpers exist; import fails until script is created.
        if SCRIPT.is_file():
            spec.loader.exec_module(visual)
            self.visual = visual
        else:
            self.visual = None

    def test_overflow_outside_page_is_warn(self):
        if self.visual is None:
            self.fail("skills/resume-audit/scripts/visual_qa.py is missing")
        path = self.root / "overflow.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=200, height=200)
            # Place text so its bbox extends past the right edge.
            page.insert_text((-20, 100), "OVERFLOW_TEXT_BLOCK", fontsize=20)
            doc.save(path)
        report = self.visual.inspect(path)
        self.assertEqual(report["dimension"], "visual_rendering")
        self.assertIn(report["status"], {"WARN", "FAIL"})
        self.assertIn("page_overflow", {i["code"] for i in report["issues"]})

    def test_overlapping_text_blocks_are_warn(self):
        if self.visual is None:
            self.fail("skills/resume-audit/scripts/visual_qa.py is missing")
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
        report = self.visual.inspect(path)
        self.assertIn(report["status"], {"WARN", "FAIL"})
        self.assertIn("text_block_overlap", {i["code"] for i in report["issues"]})

    def test_clean_page_passes(self):
        if self.visual is None:
            self.fail("skills/resume-audit/scripts/visual_qa.py is missing")
        path = self.root / "clean.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((72, 72), "Clean resume line", fontsize=12)
            page.insert_text((72, 100), "Another spaced line", fontsize=12)
            doc.save(path)
        report = self.visual.inspect(path)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["issues"], [])


if __name__ == "__main__":
    unittest.main()
