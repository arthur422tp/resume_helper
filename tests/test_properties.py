"""Finite exhaustive domains and generated real PDF regressions."""
from collections import Counter
from difflib import SequenceMatcher
from itertools import product, permutations
from pathlib import Path
import sys
import tempfile
import unittest
import unicodedata

import pymupdf

SKILL = Path(__file__).resolve().parents[1] / "skills/resume-audit"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "legacy"))
import audit_pdf as audit
import check_template_lock as lock
import render_latex_resume as latex
import render_markdown_resume as md
import validate_generated_pdf as gate
import visual_qa as geo


class Properties(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_reference_equivalence(self):
        words = ["".join(w) for n in range(6) for w in product("ab", repeat=n)]
        for a, b in product(words[1:], words + [w.replace("a", "aX") for w in words]):
            score = gate.fidelity(a, b)
            self.assertEqual(gate._Matcher(a, b).get_matching_blocks(),
                             SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
            ordered = sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
            common = sum((Counter(a) & Counter(b)).values())
            self.assertEqual(score["ordered_match"], round(ordered / len(a), 4), (a, b))
            self.assertEqual(score["character_recall"], round(common / len(a), 4))
            self.assertEqual(score["character_precision"], round(common / max(1, len(b)), 4))
        for n in (49, 50, 51, 101):
            for k in range(n):
                a = "a" * n
                b = a[:k] + "b" + a[k+1:]
                order = sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
                expected = "FAIL" if n < 50 else ("WARN" if order / n < .98 else "PASS")
                self.assertEqual(gate.fidelity(a, b)["status"], expected, (n, k))
        for n in (0, 30001):
            with self.assertRaises(ValueError):
                gate.fidelity("a"*n, "a"*n)

    def test_normalization(self):
        for chars in product("中ﬂＦ\u00ad \t\n\x1c\u0301", repeat=3):
            text = "".join(chars)
            ref = "".join(c for c in unicodedata.normalize("NFKC", text)
                          if not c.isspace() and c != "\u00ad")
            self.assertEqual(gate.normalize(text), ref)

    def test_token_permutations_and_loss(self):
        for tokens in permutations("abcd"):
            text = " ".join(tokens)
            diff = audit.compare_text("a b c d", text)
            self.assertEqual(diff and diff["severity"], None if text == "a b c d" else "INFO")
            for n in range(1, 5):
                diff = audit.compare_text(text, " ".join(tokens[n:]))
                self.assertEqual(diff["missing_token_count"], n)
        for n in range(2, 15):
            diff = audit.compare_text(" ".join(map(str, range(n))),
                                      " ".join(map(str, reversed(range(n)))))
            self.assertEqual(diff["severity"], "WARN" if n > 8 else "INFO")

    def test_all_heading_levels_and_pagination(self):
        for level, count in product(range(1, 7), [1, 40]):
            source = self.root / "author.md"
            pdf = self.root / "draft.pdf"
            text = "#"*level + " 仁寶\n" + "".join(f"- Item {i:03d} 中文\n" for i in range(count))
            source.write_text(text, encoding="utf8")
            report = md.render_markdown_resume(source, pdf, overwrite=True)
            self.assertEqual(source.read_text(encoding="utf8"), text)
            with pymupdf.open(pdf) as doc:
                self.assertEqual(len(doc), report["page_count"])
                self.assertEqual(len(doc) > 1, count == 40)
                raw = "".join(p.get_text() for p in doc)
                self.assertIn("仁寶", raw)
                self.assertNotIn("#", raw)
                for i in range(count):
                    self.assertEqual(raw.count(f"Item {i:03d}"), 1)
            result = geo.inspect(pdf)
            self.assertEqual(result["visual_inspection"], "NOT RUN")
            self.assertEqual(result["status"], "PASS")
            before = pdf.read_bytes()
            with self.assertRaises(FileExistsError):
                md.render_markdown_resume(source, pdf)
            self.assertEqual(pdf.read_bytes(), before)

    def test_intersection_laws(self):
        boxes = list(product(range(3), repeat=4))
        for a, b in product(boxes, repeat=2):
            self.assertEqual(geo._intersects(a, b), geo._intersects(b, a))
            if geo._intersects(a, b):
                self.assertTrue(all(min(a[i+2], b[i+2]) > max(a[i], b[i]) for i in (0, 1)))

    def test_authoring_copy_never_follows_destination(self):
        src = self.root / "master.md"
        src.write_bytes(b"master")
        for state in ("dangling", "existing", "alias"):
            dest = self.root / state
            missing = self.root / "missing"
            if state == "existing":
                dest.write_bytes(b"old")
            else:
                dest.symlink_to(src if state == "alias" else missing)
            with self.assertRaises(ValueError):
                md.prepare_authoring_copy(src, dest)
            self.assertFalse(missing.exists())
            self.assertEqual(src.read_bytes(), b"master")
            if state == "existing":
                self.assertEqual(dest.read_bytes(), b"old")

    def test_terms_links_and_privacy(self):
        src = self.root / "base.pdf"
        uri = "https://example.com/private"
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((72, 72), "AI Engineer")
            page.insert_link({"kind": pymupdf.LINK_URI, "uri": uri, "from": pymupdf.Rect(70, 55, 150, 75)})
            doc.save(src)
        for term in ("AI", "Engineer", "Engine", "AI Engineer", "AIEngineer", "AI  Engineer", "ineer"):
            ok = term in ("AI", "Engineer", "AI Engineer", "AI  Engineer")
            report = gate.validate(src, src, "AI Engineer", expected_terms=[term])
            self.assertEqual(report["checks"]["expected_terms"]["missing_count"], int(not ok))
            self.assertFalse(report["submission_ready"])
            self.assertEqual(report["visual_inspection"], "NOT RUN")
            self.assertNotIn(uri, str(report))
            audit_report = audit.check(src, target_terms=[term])
            self.assertEqual(audit_report["issues"], [])
            self.assertNotIn(uri, str(audit_report))
            self.assertEqual(audit_report["links"]["reachability"], "NOT RUN")
        for label, target, errors in [("AI Engineer", uri, 0), ("AI Engineer", uri+"2", 1), ("other", uri, 1)]:
            self.assertEqual(len(audit.inspect_links(src, [(label, target)])["issues"]), errors)

    def test_template_boundary(self):
        src = SKILL / "assets/latex/default.tex"
        prefix, suffix = lock.protected_parts(src)
        dst = self.root / "copy.tex"
        for body in (b"", b"hi\n", b"% test\r\n"):
            dst.write_bytes(prefix + body + suffix)
            self.assertEqual(lock.check(src, dst)["status"], "PASS")
            for data in (b"X"+dst.read_bytes(), dst.read_bytes()+b"X"):
                dst.write_bytes(data)
                self.assertEqual(lock.check(src, dst)["status"], "FAIL")
        for markers in product((lock.BEGIN, lock.END), repeat=3):
            dst.write_bytes(b"\n".join(markers))
            with self.assertRaises(ValueError):
                lock.protected_parts(dst)

    def test_latex_approval_and_availability(self):
        src, dst = self.root / "job.tex", self.root / "out.pdf"
        src.write_bytes(b"content")
        import os
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = str(self.root)
        for engine, approved in product(latex.ENGINES, (True, False)):
            with self.assertRaises(FileNotFoundError if approved else ValueError):
                latex.render_latex_resume(src, dst, engine=engine, trusted_source=approved)
            self.assertFalse(dst.exists())
            self.assertEqual(src.read_bytes(), b"content")

    def test_latex_failure_preserves_source(self):
        for i, invalid in enumerate((b"\\undefinedCommand", b"\\end{document}")):
            src, dst = self.root / f"bad{i}.tex", self.root / "out.pdf"
            src.write_bytes(invalid)
            with self.assertRaises(RuntimeError):
                latex.render_latex_resume(src, dst, engine="xelatex", trusted_source=True)
            self.assertEqual(src.read_bytes(), invalid)
            self.assertFalse(dst.exists())

    def test_route_contract(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf8")
        section = skill.split("## Mandatory authoring route", 1)[1].split("\n## ", 1)[0]
        for route, requirements in {
            "CUSTOM_LATEX": ("copy", "original engine"),
            "DEFAULT_LATEX": ("default.tex", "check_template_lock.py", "XeLaTeX"),
            "REUSE_EXISTING": ("unchanged", "do not render"),
        }.items():
            line, = [line for line in section.splitlines() if ". " + route in line]
            for requirement in requirements:
                self.assertIn(requirement, line)
        self.assertIn("references/tex-environment.md", section)
        setup = (SKILL / "references/tex-environment.md").read_text(encoding="utf8")
        steps = ["attempt authorized installation", "smoke document",
                 "Prepare the edited .tex", "BLOCKED", "FAILED"]
        for first, second in zip(steps, steps[1:]):
            self.assertLess(setup.index(first), setup.index(second))
