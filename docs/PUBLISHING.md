# Packaging and publication

The package has one implementation under `skills/resume-audit/`. Root `plugin.json` is the portable Agent Plugins manifest; `.codex-plugin/plugin.json` is a compatibility manifest. Claude Code uses `.claude-plugin/plugin.json`. Each marketplace points to the same repository root. No hooks, MCP server, automatic dependency installation, or private candidate files are included.

## Validate before distribution

Run from a clean checkout with Python 3.10+, Git, Poppler, and the [complete XeLaTeX environment](../skills/resume-audit/references/tex-environment.md) including xeCJK and both template fonts. The suite compiles the bundled template and a copy missing a job. Review any edits to the independent text and link fixtures in tests/fixtures against the approved content.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
claude plugin validate .
codex plugin marketplace add .
codex plugin marketplace list
```

The last three commands require installed host CLIs. In the ChatGPT desktop app, select the Resume Helper Marketplace and install Resume Helper. In Claude Code, use `claude plugin marketplace add .` followed by `claude plugin install resume-helper@resume-helper-marketplace`. Start a new session, inspect the loaded skill, and run a synthetic PDF audit plus a JD-match and a version comparison. Confirm the agent uses the packaged script (not an improvised replacement), reports missing dependencies honestly, and leaves original files unchanged. Verify both clients after any change to the package layout.

## Create an OpenAI submission ZIP

The parameterized release workflow reads the version from `plugin.json` (or a workflow input), runs tests, and creates the allowlisted ZIP as a release asset when `releases/vX.Y.Z.md` is present. You can also build it manually from the tagged commit.

The following command intentionally archives only tracked, explicitly selected package files from the current commit. It omits .git, marketplace catalogs, the Claude and compatibility manifests, tests, and untracked local resumes.

```bash
python tools/build_release.py
```

The builder checks the manifest version, ZIP integrity, local inline Markdown links and explicit HTML anchors before writing the archive to dist/. The ZIP includes both READMEs, documentation, blank templates and synthetic examples. Inspect the archive before uploading; it must contain one plugin root with plugin.json, its referenced assets, and skills/resume-audit/SKILL.md. Never ship resumes or credentials. Do not bundle third-party binaries or dependencies without reviewing their licenses.

## Public directory checklist

1. Confirm repository visibility, publisher identity, support/privacy links, licensing, and any required publisher verification. Public visibility alone does not grant redistribution rights.
2. Test actual installation on both agent clients. Python 3.10+ and PyMuPDF are needed for the scripted checks; Poppler is optional. Dependency installation is user-controlled.
3. Use the official [OpenAI submission portal](https://platform.openai.com/plugins) and select the skills-only submission path. Review listing metadata and icon and follow the portal's validation and review requirements.
4. Confirm whether the supported execution environment can run the Python script. This skill has a manual-review fallback; it does not declare a desktop-only requirement. If a desktop-only distribution becomes necessary, revisit that configuration before submission.
5. Submit only after reviewing publisher-facing terms and privacy disclosures. Official approval and availability are not guaranteed.

See [OpenAI packaging](https://developers.openai.com/plugins/build/plugins), [OpenAI submission](https://developers.openai.com/plugins/deploy/submission), and [Claude Code marketplace documentation](https://code.claude.com/docs/en/plugin-marketplaces).

Status: distribution configuration prepared; official submission and native-client smoke tests remain maintainer tasks until verified. The project is licensed AGPL-3.0-only; see LICENSE and THIRD_PARTY_NOTICES.md.
