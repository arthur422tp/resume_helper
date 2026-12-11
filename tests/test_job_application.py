"""Phase 0: JobApplicationBundle contract / schema tests (synthetic fixtures only)."""
import importlib.util
from pathlib import Path
import unittest

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/resume-audit/scripts/job_application_schema.py"
FIXTURES = ROOT / "tests/fixtures/job_application"
CONTRACT = ROOT / "skills/resume-audit/references/job-application-bundle.md"


def load_schema():
    spec = importlib.util.spec_from_file_location("job_application_schema", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class JobApplicationContractTests(unittest.TestCase):
    def setUp(self):
        self.schema = load_schema()

    def test_schema_version_and_status_vocabulary(self):
        self.assertEqual(self.schema.SCHEMA_VERSION, "0.1.0-jobapp")
        self.assertEqual(
            set(self.schema.CHECK_STATUSES),
            {"PASS", "WARN", "FAIL", "NOT RUN"},
        )
        self.assertEqual(
            set(self.schema.SKIP_REASONS),
            {
                "force_skip",
                "policy_disallow",
                "base_already_aligned",
                "insufficient_evidence_to_edit",
            },
        )

    def test_validate_request_accepts_minimal_valid(self):
        request = {
            "job": {
                "id": "job-synth-001",
                "title": "Synthetic Software Engineer",
                "employer": None,
                "source": "fixture",
                "posted_at": None,
                "description_path": str(FIXTURES / "jd_aligned.txt"),
            },
            "base_resume_path": str(FIXTURES / "base_resume.pdf"),
            "output_dir": "/tmp/out",
            "policy": {
                "allow_tailor": True,
                "force_skip_tailor": False,
                "language": None,
                "max_pages": None,
            },
        }
        self.assertEqual(self.schema.validate_request(request), request)

    def test_validate_request_rejects_missing_job_id(self):
        request = {
            "job": {"title": "X", "description_path": "jd.txt"},
            "base_resume_path": "base.pdf",
            "output_dir": "/tmp/out",
            "policy": {"allow_tailor": True, "force_skip_tailor": False},
        }
        with self.assertRaises(ValueError) as ctx:
            self.schema.validate_request(request)
        self.assertIn("job.id", str(ctx.exception))

    def test_validate_bundle_accepts_force_skip_shape(self):
        bundle = {
            "schema_version": "0.1.0-jobapp",
            "job_id": "job-synth-001",
            "skip_tailor": True,
            "skip_reason": "force_skip",
            "resume_path": "/tmp/out/resume.pdf",
            "base_resume_path": "/tmp/in/base.pdf",
            "check_report_path": "/tmp/out/check_report.md",
            "check_status": "PASS",
            "scripted_check_json_path": "/tmp/out/check.json",
            "diff_json_path": None,
            "limitations": ["Phase 0 contract only; orchestrator not implemented"],
        }
        self.assertEqual(self.schema.validate_bundle(bundle), bundle)

    def test_validate_bundle_rejects_bad_check_status(self):
        bundle = {
            "schema_version": "0.1.0-jobapp",
            "job_id": "job-synth-001",
            "skip_tailor": True,
            "skip_reason": "force_skip",
            "resume_path": "/tmp/out/resume.pdf",
            "base_resume_path": "/tmp/in/base.pdf",
            "check_report_path": "/tmp/out/check_report.md",
            "check_status": "OK",
            "scripted_check_json_path": None,
            "diff_json_path": None,
            "limitations": [],
        }
        with self.assertRaises(ValueError) as ctx:
            self.schema.validate_bundle(bundle)
        self.assertIn("check_status", str(ctx.exception))

    def test_validate_bundle_rejects_skip_without_reason(self):
        bundle = {
            "schema_version": "0.1.0-jobapp",
            "job_id": "job-synth-001",
            "skip_tailor": True,
            "skip_reason": None,
            "resume_path": "/tmp/out/resume.pdf",
            "base_resume_path": "/tmp/in/base.pdf",
            "check_report_path": "/tmp/out/check_report.md",
            "check_status": "NOT RUN",
            "scripted_check_json_path": None,
            "diff_json_path": None,
            "limitations": [],
        }
        with self.assertRaises(ValueError) as ctx:
            self.schema.validate_bundle(bundle)
        self.assertIn("skip_reason", str(ctx.exception))

    def test_example_bundle_matches_contract_constants(self):
        example = self.schema.example_bundle(
            job_id="job-synth-001",
            resume_path="/tmp/out/application_resume.pdf",
            base_resume_path="/tmp/in/base_resume.pdf",
            check_report_path="/tmp/out/check_report.md",
            skip_tailor=True,
            skip_reason="force_skip",
            check_status="NOT RUN",
        )
        self.schema.validate_bundle(example)
        self.assertEqual(example["schema_version"], self.schema.SCHEMA_VERSION)
        self.assertIsNone(example["diff_json_path"])

    def test_contract_doc_and_fixtures_exist(self):
        self.assertTrue(CONTRACT.is_file())
        text = CONTRACT.read_text(encoding="utf-8")
        self.assertIn("0.1.0-jobapp", text)
        self.assertIn("JobApplicationRequest", text)
        self.assertIn("JobApplicationBundle", text)
        self.assertIn("skip_tailor", text)
        self.assertTrue((FIXTURES / "README.md").is_file())
        self.assertTrue((FIXTURES / "jd_aligned.txt").is_file())
        self.assertTrue((FIXTURES / "jd_gap.txt").is_file())
        self.assertTrue((FIXTURES / "base_resume.pdf").is_file())
        self.assertIn("synthetic", (FIXTURES / "README.md").read_text(encoding="utf-8").lower())

    def test_fixture_pdf_is_readable_and_nonempty(self):
        path = FIXTURES / "base_resume.pdf"
        with pymupdf.open(path) as doc:
            self.assertGreater(len(doc), 0)
            text = doc[0].get_text("text")
        self.assertIn("Python", text)
        self.assertNotRegex(text, r"(?i)\b(ssn|passport|@gmail\.com)\b")


class JobApplicationPackagingHookTests(unittest.TestCase):
    def test_skill_mentions_job_application_mode_without_apply(self):
        skill = (ROOT / "skills/resume-audit/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("job-application", skill)
        self.assertIn("job-application-bundle.md", skill)
        self.assertRegex(skill, r"(?i)do not.*apply|no auto-?apply|human-gated")


if __name__ == "__main__":
    unittest.main()
