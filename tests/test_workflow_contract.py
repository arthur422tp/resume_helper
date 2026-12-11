"""Checks for the Next-phase agent workflow contract on main.

PRODUCT_DIRECTION.md marks the next delivery phase as: stable workflow
contract, candidate templates, and an explicit reuse-vs-tailor decision,
evidenced by documentation, synthetic examples, and invocation-oriented
skill coverage. This module asserts that the skill package reflects that
contract without introducing a hosted API or MCP server.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "resume-audit"


class WorkflowContractTests(unittest.TestCase):
    def test_skill_defines_prepare_resume_for_job_mode(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("prepare-resume-for-job", skill)
        for action in (
            "REUSE_EXISTING",
            "TAILOR_RECOMMENDED",
            "NEEDS_CANDIDATE_INPUT",
        ):
            self.assertIn(action, skill)
        self.assertIn("references/resume-action.md", skill)

    def test_resume_action_reference_defines_decision_rules(self):
        path = SKILL / "references" / "resume-action.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for token in (
            "REUSE_EXISTING",
            "TAILOR_RECOMMENDED",
            "NEEDS_CANDIDATE_INPUT",
            "UNVERIFIED",
            "NOT RUN",
            "human approval",
        ):
            self.assertIn(token, text)
        self.assertNotIn("mcpServers", text.lower())

    def test_candidate_templates_exist_and_remain_blank(self):
        profile = ROOT / "templates" / "candidate-profile.template.md"
        ledger = ROOT / "templates" / "evidence-ledger.template.md"
        self.assertTrue(profile.is_file())
        self.assertTrue(ledger.is_file())
        profile_text = profile.read_text(encoding="utf-8")
        ledger_text = ledger.read_text(encoding="utf-8")
        self.assertIn("Do not commit completed personal profiles", profile_text)
        self.assertIn("Do not commit completed personal evidence", ledger_text)
        for forbidden in ("@gmail.com", "555-", "linkedin.com/in/"):
            self.assertNotIn(forbidden, profile_text)
            self.assertNotIn(forbidden, ledger_text)

    def test_synthetic_examples_document_reuse_and_tailor_cases(self):
        examples = ROOT / "examples" / "synthetic"
        reuse = examples / "reuse-existing"
        tailor = examples / "tailor-recommended"
        self.assertTrue((reuse / "job-description.md").is_file())
        self.assertTrue((reuse / "expected-decision.md").is_file())
        self.assertTrue((tailor / "job-description.md").is_file())
        self.assertTrue((tailor / "expected-decision.md").is_file())
        reuse_decision = (reuse / "expected-decision.md").read_text(encoding="utf-8")
        tailor_decision = (tailor / "expected-decision.md").read_text(encoding="utf-8")
        self.assertIn("REUSE_EXISTING", reuse_decision)
        self.assertIn("TAILOR_RECOMMENDED", tailor_decision)
        resume_excerpt = (examples / "candidate-resume-excerpt.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Example Candidate", resume_excerpt)
        self.assertNotIn("@gmail.com", resume_excerpt)

    def test_later_phase_scripts_and_authoring_reference_exist(self):
        skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/authoring-and-pdf.md", skill_text)
        self.assertIn("visual_qa.py", skill_text)
        self.assertIn("render_markdown_resume.py", skill_text)
        for rel in (
            "references/authoring-and-pdf.md",
            "scripts/visual_qa.py",
            "scripts/render_markdown_resume.py",
            "assets/markdown-resume.template.md",
        ):
            self.assertTrue((SKILL / rel).is_file(), rel)
        authoring = (SKILL / "references" / "authoring-and-pdf.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "prepare_authoring_copy",
            "NOT RUN",
            "visual_rendering",
            "REUSE_EXISTING",
        ):
            self.assertIn(token, authoring)


if __name__ == "__main__":
    unittest.main()
