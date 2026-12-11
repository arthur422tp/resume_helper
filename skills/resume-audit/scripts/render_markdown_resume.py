"""Render a Markdown authoring source to a new PDF using PyMuPDF.

This is a controlled, dependency-light toolchain for the Later phase.
It never overwrites the authoring source. LaTeX/DOCX remain host-provided
toolchains and should be reported NOT RUN when unavailable.
"""
import argparse
import json
from pathlib import Path
import re
import sys


def prepare_authoring_copy(source, destination):
    """Copy an authoring source for job-specific edits; never overwrite master."""
    import shutil

    source = Path(source)
    destination = Path(destination)
    if not source.is_file():
        raise ValueError("authoring source does not exist")
    if source.resolve() == destination.resolve():
        raise ValueError("refusing to overwrite the master authoring source")
    if destination.exists():
        raise ValueError("destination already exists; choose a new job-specific path")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return str(destination)


def _lines_from_markdown(text):
    """Very small Markdown-to-plain-lines projection for resume drafts."""
    lines = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            lines.append("")
            continue
        if line.startswith("# "):
            lines.append(line[2:].strip())
            lines.append("")
            continue
        if line.startswith("## "):
            lines.append(line[3:].strip())
            continue
        if line.startswith("- "):
            lines.append("• " + line[2:].strip())
            continue
        lines.append(re.sub(r"[*_`]", "", line))
    return lines


def render_markdown_resume(source, output_pdf, *, margin=54, fontsize=11,
                           leading=16):
    import pymupdf

    source = Path(source)
    output_pdf = Path(output_pdf)
    if not source.is_file() or source.suffix.lower() not in {".md", ".markdown"}:
        raise ValueError("expected an existing .md authoring source")
    if source.resolve() == output_pdf.resolve():
        raise ValueError("output PDF must differ from the authoring source path")

    text = source.read_text(encoding="utf-8")
    lines = _lines_from_markdown(text)
    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    with pymupdf.open() as doc:
        page = doc.new_page()  # A4-ish default
        width, height = page.rect.width, page.rect.height
        y = margin
        for line in lines:
            if y + leading > height - margin:
                page = doc.new_page()
                y = margin
            if not line:
                y += leading * 0.6
                continue
            # Keep content inside margins so visual QA can PASS on clean drafts.
            # Box height must fit Helvetica ascender/descender for fontsize.
            max_width = width - (2 * margin)
            box_height = max(leading + 4, fontsize * 1.6)
            written = page.insert_textbox(
                pymupdf.Rect(margin, y, margin + max_width, y + box_height),
                line,
                fontsize=fontsize,
                align=pymupdf.TEXT_ALIGN_LEFT,
            )
            if written < 0:
                raise ValueError("line did not fit in page text box")
            y += leading
        doc.save(output_pdf)

    return {
        "schema_version": "0.1.0-render-md",
        "status": "PASS",
        "toolchain": "pymupdf-markdown",
        "source": str(source),
        "output_pdf": str(output_pdf),
        "note": "authoring source left unchanged",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output_pdf")
    args = parser.parse_args(argv)
    try:
        report = render_markdown_resume(args.source, args.output_pdf)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "NOT RUN", "error": str(exc)}, ensure_ascii=True),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
