"""Checks for the Next/Later workflow contract and package consistency."""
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
        self.assertNotIn("mcpservers", text.lower())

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

    def test_synthetic_examples_cover_all_three_decisions(self):
        examples = ROOT / "examples" / "synthetic"
        reuse = examples / "reuse-existing"
        tailor = examples / "tailor-recommended"
        needs_input = examples / "needs-candidate-input"
        for case in (reuse, tailor, needs_input):
            self.assertTrue((case / "job-description.md").is_file())
            self.assertTrue((case / "expected-decision.md").is_file())

        decisions = {
            "REUSE_EXISTING": (reuse / "expected-decision.md").read_text(encoding="utf-8"),
            "TAILOR_RECOMMENDED": (tailor / "expected-decision.md").read_text(encoding="utf-8"),
            "NEEDS_CANDIDATE_INPUT": (
                needs_input / "expected-decision.md"
            ).read_text(encoding="utf-8"),
        }
        for action, decision in decisions.items():
            self.assertIn(action, decision)

        resume_excerpt = (examples / "candidate-resume-excerpt.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Example Candidate", resume_excerpt)
        self.assertNotIn("@gmail.com", resume_excerpt)

    def test_later_phase_scripts_and_authoring_reference_exist(self):
        skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/authoring-and-pdf.md", skill_text)
        self.assertIn("visual_qa.py", skill_text)
        self.assertIn("legacy/render_markdown_resume.py", skill_text)
        self.assertFalse((SKILL / "scripts/render_markdown_resume.py").exists())
        for rel in (
            "references/authoring-and-pdf.md",
            "scripts/visual_qa.py",
        ):
            self.assertTrue((SKILL / rel).is_file(), rel)
        self.assertTrue((ROOT / "legacy/render_markdown_resume.py").is_file())
        self.assertTrue((ROOT / "legacy/markdown-resume.template.md").is_file())
        authoring = (SKILL / "references" / "authoring-and-pdf.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "prepare_authoring_copy",
            "NOT RUN",
            "pdf_geometry",
            "visual_inspection",
            "REUSE_EXISTING",
            "--force",
        ):
            self.assertIn(token, authoring)

    def test_mandatory_latex_route_contract(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for token in ("Mandatory authoring route", "DEFAULT_LATEX", "CUSTOM_LATEX",
                      "assets/latex/default.tex", "references/tex-environment.md",
                      "legacy/render_markdown_resume.py", "compiler command"):
            self.assertIn(token, skill)
        authoring = (SKILL / "references/authoring-and-pdf.md").read_text(encoding="utf-8")
        self.assertIn("(tex-environment.md)", authoring)
        self.assertIn("never a final resume", authoring)
        self.assertTrue((SKILL / "assets/latex/default.tex").is_file())

    def test_tex_setup_before_source_only_handoff(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = skill.split("---", 2)[1]
        self.assertIn("install missing TeX compiler", frontmatter)
        self.assertIn("references/tex-environment.md", skill)
        setup = (SKILL / "references/tex-environment.md").read_text(encoding="utf-8")
        for token in ("attempt authorized installation", "smoke", "BLOCKED",
                      "Never fall back", "Audit-only", "Prepare the edited .tex even if",
                      "Never stop merely because the first PATH check fails"):
            self.assertIn(token, setup)

    def test_product_direction_does_not_call_geometry_qa_visual_inspection(self):
        direction = (ROOT / "docs" / "PRODUCT_DIRECTION.md").read_text(encoding="utf-8")
        self.assertIn("pdf_geometry", direction)
        self.assertIn("visual inspection", direction.lower())
        self.assertIn("partially implemented", direction.lower())


if __name__ == "__main__":
    unittest.main()