"""Later-phase Markdown authoring → PDF render (PRODUCT_DIRECTION §3/§8)."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/resume-audit/scripts/render_markdown_resume.py"
)
VISUAL = (
    Path(__file__).resolve().parents[1]
    / "skills/resume-audit/scripts/visual_qa.py"
)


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

    def test_render_writes_new_pdf_without_touching_source(self):
        if self.render is None:
            self.fail("skills/resume-audit/scripts/render_markdown_resume.py is missing")
        source = self.root / "resume.md"
        source.write_text(
            "# Example Candidate\n\n"
            "## Experience\n\n"
            "- Built a Python API for document search.\n"
            "- Owned release regression checks.\n",
            encoding="utf-8",
        )
        before = source.read_bytes()
        out = self.root / "out" / "resume.pdf"
        result = self.render.render_markdown_resume(source, out)
        self.assertTrue(out.is_file())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(source.read_bytes(), before)
        self.assertTrue(result["output_pdf"].endswith("resume.pdf"))

    def test_rendered_pdf_passes_visual_qa(self):
        if self.render is None or self.visual is None:
            self.fail("render or visual_qa script missing")
        source = self.root / "resume.md"
        source.write_text(
            "# Example Candidate\n\nSoftware engineer.\n\n"
            "## Skills\n\nPython, FastAPI, RAG prototypes.\n",
            encoding="utf-8",
        )
        out = self.root / "resume.pdf"
        self.render.render_markdown_resume(source, out)
        report = self.visual.inspect(out)
        self.assertEqual(report["status"], "PASS")

    def test_prepare_authoring_copy_preserves_master(self):
        if self.render is None:
            self.fail("render script missing")
        master = self.root / "master" / "resume.md"
        master.parent.mkdir(parents=True)
        master.write_text("# Master\n", encoding="utf-8")
        dest = self.root / "jobs" / "example" / "resume.md"
        copied = self.render.prepare_authoring_copy(master, dest)
        self.assertEqual(Path(copied), dest)
        self.assertEqual(dest.read_text(encoding="utf-8"), "# Master\n")
        self.assertEqual(master.read_text(encoding="utf-8"), "# Master\n")
        with self.assertRaises(ValueError):
            self.render.prepare_authoring_copy(master, master)


if __name__ == "__main__":
    unittest.main()
