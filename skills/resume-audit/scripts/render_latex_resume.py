"""Compile an approved, job-specific LaTeX project copy with its original engine.

Not a sandbox. Only compile trusted source inside a host-isolated workspace.
No network/install actions, shell escape, or output replacement are requested.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ENGINES = ("xelatex", "lualatex", "pdflatex")


def latex_env(base=None):
    """Host isolation helpers. Not a sandbox; TeX remains executable."""
    env = dict(os.environ if base is None else base)
    env["openin_any"] = "p"
    env["openout_any"] = "p"
    return env


def compile_error_hint(output):
    """Only return fixed diagnostics. TeX messages can include resume text."""
    hints = (
        ("Undefined control sequence", "Undefined control sequence"),
        ("Missing $ inserted", "Missing $ inserted; check for an unescaped _ or ^"),
        ("Misplaced alignment tab", "Misplaced alignment tab; check for an unescaped &"),
        ("Extra alignment tab", "Extra alignment tab; check for an unescaped &"),
        ("You can't use `macro parameter", "Unexpected macro parameter; check for an unescaped #"),
        ("Illegal parameter number", "Unexpected macro parameter; check for an unescaped #"),
        ("File ended while scanning", "Unclosed argument; check for an unescaped % or a missing }"),
        ("Paragraph ended before", "Unclosed argument; check for an unescaped % or a missing }"),
        ("I can't write on file", "Cannot write an auxiliary file; check \\include paths"),
        ("Package fontspec Error", "Font configuration error"),
        ("Emergency stop", "Emergency stop"),
    )
    for line in output.splitlines():
        error = re.match(r"^(?:!|.+?:(\d+):)\s*(.*)", line.strip())
        if not error:
            continue
        number, message = error.groups()
        where = f" (line {number})" if number else ""
        for known, hint in hints:
            if message.startswith(known):
                return hint + where
        if message.startswith("LaTeX Error: File") and "not found" in message:
            return "Missing LaTeX file or package" + where
    return "inspect locally using the approved toolchain"


def render_latex_resume(source, output_pdf, *, engine, trusted_source=False,
                        timeout=90):
    import pymupdf

    if not trusted_source:
        raise ValueError("trusted source approval required; TeX is executable")
    if engine not in ENGINES:
        raise ValueError("select the original supported LaTeX engine")
    source, output_pdf = Path(source).resolve(), Path(output_pdf).absolute()
    if not source.is_file() or source.suffix.lower() != ".tex":
        raise ValueError("expected a .tex entrypoint in a job-specific project copy")
    if output_pdf.suffix.lower() != ".pdf":
        raise ValueError("output must be a PDF path")
    if os.path.lexists(output_pdf):
        raise FileExistsError("output exists; choose a new path")
    executable = shutil.which(engine)
    if not executable:
        raise FileNotFoundError(f"{engine} unavailable; use the original host toolchain")
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    # Temporary build directory on the destination filesystem for atomic publication.
    # CWD remains the copied project directory so relative assets resolve.
    with tempfile.TemporaryDirectory(prefix=".latex-build-", dir=output_pdf.parent) as work:
        # \include writes sub/name.aux, so mirror source folders in the build directory.
        for part in source.parent.rglob("*.tex"):
            (Path(work) / part.parent.relative_to(source.parent)).mkdir(
                parents=True, exist_ok=True)
        cmd = [executable, "-no-shell-escape", "-interaction=nonstopmode",
               "-halt-on-error", "-file-line-error", "-output-directory=" + work,
               "./" + source.name]
        for _ in range(2):
            run = subprocess.run(cmd, cwd=source.parent, capture_output=True,
                                 timeout=timeout, check=False, env=latex_env())
            if run.returncode != 0:
                combined = b"".join(filter(None, (run.stdout, run.stderr)))
                hint = compile_error_hint(combined.decode("utf-8", "replace"))
                raise RuntimeError(f"{engine} compilation failed (exit {run.returncode}); {hint}")
        built = Path(work) / (source.stem + ".pdf")
        with pymupdf.open(built) as doc:
            if not doc.is_pdf or doc.needs_pass or not len(doc):
                raise ValueError("compiler did not produce a readable PDF")
            page_count = len(doc)
        os.link(built, output_pdf)
    return {"status": "PASS", "toolchain": engine, "page_count": page_count,
            "output_pdf": str(output_pdf), "quality_gate": "NOT RUN",
            "submission_ready": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output_pdf")
    parser.add_argument("--engine", choices=ENGINES, required=True)
    parser.add_argument("--trusted-source", action="store_true",
                        help="confirm reviewed source and host isolation; not a sandbox")
    args = parser.parse_args(argv)
    try:
        report = render_latex_resume(args.source, args.output_pdf, engine=args.engine,
                                    trusted_source=args.trusted_source)
    except Exception as exc:
        print(json.dumps({"status": "NOT RUN" if isinstance(exc, FileNotFoundError)
                          else "FAIL", "error": str(exc), "submission_ready": False}))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
