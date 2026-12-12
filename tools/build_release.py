"""Build a portable plugin ZIP from HEAD and verify its offline documentation."""
import argparse
import json
from pathlib import Path
import posixpath
import re
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

PACKAGE = (
    "plugin.json", "assets", "skills/resume-audit", "requirements.txt",
    "README.md", "README.zh-TW.md", "PRIVACY.md", "LICENSE", "THIRD_PARTY_NOTICES.md",
    "docs/*.md", "examples/synthetic/*.md", "templates/*.template.md",
)


def check_links(archive):
    """Check the repository's inline Markdown links and explicit HTML anchors."""
    names = set(archive.namelist())
    pages = {name: archive.read(name).decode("utf-8") for name in names if name.endswith(".md")}
    missing = []
    count = 0
    for page, body in pages.items():
        for url in re.findall(r"\]\(([^)\s]+)\)", body):
            link = urlsplit(url)
            if link.scheme or link.netloc:
                continue
            count += 1
            target = page
            if link.path:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(page), unquote(link.path)))
            if target not in names:
                missing.append(f"{page} -> {url}")
            elif link.fragment and f'id="{unquote(link.fragment)}"' not in pages.get(target, ""):
                missing.append(f"{page} -> {url}")
    if missing:
        raise ValueError("Missing ZIP targets:\n" + "\n".join(sorted(missing)))
    print(f"Checked {count} local links across {len(pages)} Markdown files")


def build(output, version):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path = Path(tmp) / "package.zip"
        subprocess.run(["git", "archive", "--format=zip", f"--output={path}",
                        "HEAD", "--", *PACKAGE], check=True)
        with ZipFile(path) as archive:
            if archive.testzip() or json.loads(archive.read("plugin.json"))["version"] != version:
                raise ValueError("Corrupt archive or mismatched plugin version")
            for name in ("LICENSE", "skills/resume-audit/SKILL.md", "README.md", "README.zh-TW.md"):
                archive.getinfo(name)
            for name in archive.namelist():
                if name.startswith("legacy/") or name.lower().endswith((".pdf", ".docx", ".env")):
                    raise ValueError(f"Unexpected release file: {name}")
            check_links(archive)
        path.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=json.loads(Path("plugin.json").read_bytes())["version"])
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        parser.error("expected a numeric X.Y.Z version")
    build(Path("dist") / f"resume-helper-{args.version}.zip", args.version)
