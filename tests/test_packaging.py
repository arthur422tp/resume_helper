"""Repository-level structural checks; not a substitute for host validation."""
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class PackagingTests(unittest.TestCase):
    def test_manifest_identity(self):
        portable = load("plugin.json")
        for path in (".codex-plugin/plugin.json", ".claude-plugin/plugin.json"):
            manifest = load(path)
            for key in ("name", "version", "description", "license"):
                self.assertEqual(portable[key], manifest[key])
        self.assertEqual(portable["$schema"],
                         "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
        self.assertEqual(portable["license"], "AGPL-3.0-only")
        self.assertTrue((ROOT / "LICENSE").is_file())
        self.assertTrue((ROOT / "THIRD_PARTY_NOTICES.md").is_file())
        interface = portable["extensions"]["com.openai"]["interface"]
        self.assertLessEqual(len(interface["shortDescription"]), 30)
        self.assertTrue(interface["capabilities"])
        skill = ROOT / "skills/resume-audit/SKILL.md"
        self.assertTrue(skill.is_file())
        self.assertIn(f'version: "{portable["version"]}"', skill.read_text(encoding="utf-8"))
        for path in (
            "scripts/audit_pdf.py",
            "scripts/job_application_schema.py",
            "assets/audit-report-template.md",
            "references/job-application-bundle.md",
        ):
            self.assertTrue((skill.parent / path).is_file())

    def test_icons(self):
        portable = load("plugin.json")["extensions"]["com.openai"]["interface"]
        self.assertEqual(portable, load(".codex-plugin/plugin.json")["interface"])
        for key in ("logo", "composerIcon"):
            path = portable[key]
            self.assertTrue(path.startswith("./"))
            icon = (ROOT / path).resolve()
            self.assertTrue(icon.is_relative_to(ROOT))
            self.assertTrue(icon.is_file())
            svg = ET.parse(icon).getroot()
            _, _, width, height = map(float, svg.attrib["viewBox"].split())
            self.assertEqual(width, height)
            self.assertGreaterEqual(width, 48)

    def test_marketplaces_resolve_same_plugin(self):
        codex = load(".agents/plugins/marketplace.json")
        claude = load(".claude-plugin/marketplace.json")
        self.assertEqual(codex["name"], claude["name"])
        for market in (codex, claude):
            self.assertEqual(len(market["plugins"]), 1)
            entry = market["plugins"][0]
            self.assertEqual(entry["name"], load("plugin.json")["name"])
            source = entry["source"]
            path = source["path"] if isinstance(source, dict) else source
            self.assertTrue(path.startswith("./"))
            self.assertEqual((ROOT / path).resolve(), ROOT)
        self.assertEqual(codex["plugins"][0]["policy"]["installation"], "AVAILABLE")

    def test_no_automatic_execution_components(self):
        for path in ("plugin.json", ".codex-plugin/plugin.json", ".claude-plugin/plugin.json"):
            manifest = load(path)
            for key in ("hooks", "mcpServers", "apps"):
                self.assertNotIn(key, manifest)
                self.assertNotIn(key, manifest.get("extensions", {}).get("com.openai", {}))


if __name__ == "__main__":
    unittest.main()
