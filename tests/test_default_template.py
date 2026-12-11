"""Regression tests for the optional single-file template."""
from pathlib import Path
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/resume-audit"
sys.path.insert(0, str(SKILL / "scripts"))
import check_template_lock as lock

TEMPLATE = SKILL / "assets/latex/default.tex"


class TemplateTests(unittest.TestCase):
    def test_edit_content_preserve_style(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "resume.tex"
            copy.write_bytes(TEMPLATE.read_bytes().replace(
                b"Example Candidate", b"Synthetic Candidate"))
            self.assertEqual(lock.check(TEMPLATE, copy)["status"], "PASS")
            copy.write_bytes(copy.read_bytes().replace(b"left=1.46cm", b"left=2cm"))
            self.assertEqual(lock.check(TEMPLATE, copy)["status"], "FAIL")

    def test_missing_or_duplicate_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "resume.tex"
            for replacement in (b"", lock.BEGIN + b"\n" + lock.BEGIN):
                copy.write_bytes(TEMPLATE.read_bytes().replace(lock.BEGIN, replacement))
                with self.assertRaises(ValueError):
                    lock.check(TEMPLATE, copy)

    def test_template_contract(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        for token in (r"\setmainfont{Liberation Serif}",
                      r"\setCJKmainfont{Noto Sans CJK TC}",
                      r"\resumeBullet", r"\resumeHeader", "Example Candidate",
                      "candidate@example.com", "Jake Gutierrez"):
            self.assertIn(token, text)
        self.assertTrue((TEMPLATE.parent / "LICENSE-MIT.txt").is_file())
        self.assertIn("assets/latex/default.tex", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(lock.check(TEMPLATE, TEMPLATE)["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
