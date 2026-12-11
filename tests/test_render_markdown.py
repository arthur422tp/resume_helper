"""Regression tests for the Markdown authoring → PDF renderer."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "resume-audit" / "scripts" / "render_markdown_resume.py"
VISUAL = ROOT / "skills" / "resume-audit" / "scripts" / "visual_qa.py"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    if not path.is_file():
        return None
    spec.loader.exec_module(module)
    return module


class RenderMarkdownTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.render = load(SCRIPT, "render_markdown_resume")
        self.visual = load(VISUAL, "visual_qa")

    def test_render_writes_pdf_without_touching_source(self):
        source = self.root / "resume.md"
        source.write_text(
            "# Example Candidate\n\n"
            "## Experience\n\n"
            "### AI Engineer — 仁寶\n\n"
            "- Built a Python API for document search.\n"
            "- Owned release regression checks.\n",
            encoding="utf-8",
        )
        before = source.read_bytes()
        output = self.root / "out" / "resume.pdf"
        result = self.render.render_markdown_resume(source, output)

        self.assertTrue(output.is_file())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual(result["page_count"], 1)
        with pymupdf.open(output) as doc:
            extracted = "\n".join(page.get_text() for page in doc)
        self.assertIn("AI Engineer", extracted)
        self.assertIn("仁寶", extracted)
        self.assertNotIn("###", extracted)

    def test_long_bullets_wrap_across_pages_and_support_cjk(self):
        source = self.root / "resume.md"
        bullets = "".join(
            f"- Project {index}: Built a production Python API with FastAPI, "
            "LangGraph and PostgreSQL; 負責服務維運與品質驗證。\n\n"
            for index in range(35)
        )
        source.write_text(
            "# Candidate\n\n## Experience\n\n### AI Engineer — 仁寶\n\n" + bullets,
            encoding="utf-8",
        )
        output = self.root / "long.pdf"
        result = self.render.render_markdown_resume(source, output)

        with pymupdf.open(output) as doc:
            extracted = "\n".join(page.get_text() for page in doc)
            self.assertGreater(len(doc), 1)
        self.assertGreater(result["page_count"], 1)
        self.assertIn("仁寶", extracted)
        self.assertIn("品質驗證", extracted)
        self.assertIn("Project 34", extracted)

        report = self.visual.inspect(output)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["dimension"], "pdf_geometry")
        self.assertEqual(report["visual_inspection"], "NOT RUN")

    def test_existing_output_is_protected_unless_force_is_explicit(self):
        source = self.root / "resume.md"
        output = self.root / "resume.pdf"
        source.write_text("# Original\n", encoding="utf-8")
        self.render.render_markdown_resume(source, output)
        with self.assertRaises(FileExistsError):
            self.render.render_markdown_resume(source, output)

        source.write_text("# Updated\n", encoding="utf-8")
        self.render.render_markdown_resume(source, output, overwrite=True)
        with pymupdf.open(output) as doc:
            self.assertIn("Updated", doc[0].get_text())

    def test_prepare_authoring_copy_preserves_master(self):
        master = self.root / "master" / "resume.md"
        master.parent.mkdir(parents=True)
        master.write_text("# Master\n", encoding="utf-8")
        destination = self.root / "jobs" / "example" / "resume.md"
        copied = self.render.prepare_authoring_copy(master, destination)
        self.assertEqual(Path(copied), destination)
        self.assertEqual(destination.read_text(encoding="utf-8"), "# Master\n")
        self.assertEqual(master.read_text(encoding="utf-8"), "# Master\n")
        with self.assertRaises(ValueError):
            self.render.prepare_authoring_copy(master, master)


if __name__ == "__main__":
    unittest.main()
