"""Render basic Markdown resumes to PDF with safe output handling."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile


def prepare_authoring_copy(source, destination):
    import shutil
    source, destination = Path(source), Path(destination)
    if not source.is_file():
        raise ValueError("authoring source does not exist")
    if source.resolve() == destination.resolve():
        raise ValueError("refusing to overwrite the master authoring source")
    if destination.exists():
        raise ValueError("destination already exists; choose a new job-specific path")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return str(destination)


def _clean(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), text)
    text = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)|(?<!\w)_(.+?)_(?!\w)", lambda m: m.group(1) or m.group(2), text)
    return text.replace("`", "").strip()


def _blocks(text):
    blocks, paragraph = [], []

    def flush():
        if paragraph:
            blocks.append(("paragraph", 0, " ".join(paragraph)))
            paragraph.clear()

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
        elif (m := re.match(r"^(#{1,6})\s+(.*)$", line)):
            flush()
            blocks.append(("heading", len(m.group(1)), m.group(2)))
        elif (m := re.match(r"^[-*+]\s+(.*)$", line)):
            flush()
            blocks.append(("bullet", 0, "- " + m.group(1)))
        elif (m := re.match(r"^(\d+[.)])\s+(.*)$", line)):
            flush()
            blocks.append(("numbered", 0, m.group(1) + " " + m.group(2)))
        else:
            paragraph.append(line)
    flush()
    return [(kind, level, _clean(text)) for kind, level, text in blocks]


def render_markdown_resume(source, output_pdf, *, margin=54, fontsize=10.5,
                           leading=1.25, font_file=None, overwrite=False):
    import pymupdf

    source, output_pdf = Path(source), Path(output_pdf)
    if not source.is_file() or source.suffix.lower() not in {".md", ".markdown"}:
        raise ValueError("expected an existing .md authoring source")
    if source.resolve() == output_pdf.resolve():
        raise ValueError("output PDF must differ from the authoring source")
    if output_pdf.exists() and not overwrite:
        raise FileExistsError(f"output already exists; pass overwrite=True to replace: {output_pdf}")
    if margin <= 0 or fontsize <= 0 or leading < 1:
        raise ValueError("margin/fontsize must be positive and leading must be >= 1")

    text = source.read_text(encoding="utf-8")
    if font_file:
        font_path = Path(font_file)
        if not font_path.is_file():
            raise ValueError(f"font file does not exist: {font_path}")
        fontname, fontfile, font_label = "resume-font", str(font_path), str(font_path)
    elif any(ord(c) > 127 for c in text):
        fontname, fontfile, font_label = "china-t", None, "china-t"
    else:
        fontname, fontfile, font_label = "helv", None, "helv"

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    page_count = 0
    try:
        with pymupdf.open() as doc:
            page = doc.new_page(width=595.276, height=841.89)
            page.insert_font(fontname=fontname, fontfile=fontfile)
            page_count = 1
            width, bottom = page.rect.width, page.rect.height - margin
            y = margin

            def new_page():
                nonlocal page, y, page_count
                page = doc.new_page(width=595.276, height=841.89)
                page.insert_font(fontname=fontname, fontfile=fontfile)
                page_count += 1
                y = margin

            for kind, level, content in _blocks(text):
                if kind == "heading":
                    if level == 1:
                        size, before, after = 19, 6, 5
                    elif level == 2:
                        size, before, after = 14.5, 5, 4
                    elif level == 3:
                        size, before, after = 12, 4, 3
                    else:
                        size, before, after = 11, 3, 3
                else:
                    size, before, after = fontsize, 0, (fontsize * .25 if kind in {"bullet", "numbered"} else fontsize * .4)
                y += before
                if y + size * 1.5 >= bottom:
                    new_page()
                rect = pymupdf.Rect(margin, y, width - margin, bottom)
                spare = page.insert_textbox(
                    rect, content, fontsize=size, fontname=fontname,
                    fontfile=fontfile, lineheight=leading,
                    align=pymupdf.TEXT_ALIGN_LEFT,
                )
                if spare < 0:
                    new_page()
                    rect = pymupdf.Rect(margin, y, width - margin, bottom)
                    spare = page.insert_textbox(
                        rect, content, fontsize=size, fontname=fontname,
                        fontfile=fontfile, lineheight=leading,
                        align=pymupdf.TEXT_ALIGN_LEFT,
                    )
                    if spare < 0:
                        raise ValueError("a single Markdown block exceeds one page; split it into shorter paragraphs or bullets")
                y += rect.height - spare + after + 7

            with tempfile.NamedTemporaryFile(
                suffix=".pdf", prefix=".resume-helper-", dir=output_pdf.parent,
                delete=False
            ) as handle:
                temp_path = Path(handle.name)
            doc.save(temp_path, garbage=4, deflate=True)

        if overwrite:
            os.replace(temp_path, output_pdf)
        else:
            os.link(temp_path, output_pdf)
            temp_path.unlink()
        temp_path = None
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()

    return {
        "schema_version": "0.2.0-render-md",
        "status": "PASS",
        "toolchain": "pymupdf-markdown",
        "source": str(source),
        "output_pdf": str(output_pdf),
        "page_count": page_count,
        "font": font_label,
        "note": "source unchanged; existing output protected by default",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output_pdf")
    parser.add_argument("--font-file", help="Unicode TTF/OTF font to embed")
    parser.add_argument("--force", action="store_true", help="allow replacing output_pdf")
    args = parser.parse_args(argv)
    try:
        report = render_markdown_resume(
            args.source, args.output_pdf, font_file=args.font_file, overwrite=args.force
        )
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "NOT RUN", "error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())