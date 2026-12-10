"""Local, deterministic PDF diagnostics; no commercial ATS simulation."""
import argparse
import difflib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unicodedata


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def has_term(text, term):
    term = normalize(term)
    if not term:
        raise ValueError("terms must not be empty")
    return bool(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", normalize(text)))


def inspect_text(text):
    issues = []
    for label, pred in [
        ("replacement_character", lambda c: c == "\ufffd"),
        ("private_use_character", lambda c: unicodedata.category(c) == "Co"),
        ("unexpected_control_character", lambda c: unicodedata.category(c) == "Cc" and c not in "\n\r\t\f"),
    ]:
        count = sum(pred(c) for c in text)
        if count:
            issues.append({"code": label, "severity": "WARN", "count": count})
    return issues


def extract(path):
    import pymupdf

    path = Path(path)
    if not path.is_file() or path.suffix.lower() != ".pdf":
        raise ValueError("expected an existing .pdf file")
    pages = []
    with pymupdf.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass or not len(doc):
            raise ValueError("not a readable, nonempty, unencrypted PDF")
        for i, page in enumerate(doc, 1):
            raw = page.get_text("text", sort=False)
            sorted_text = page.get_text("text", sort=True)
            issues = inspect_text(raw)
            if not raw.strip():
                issues.append({"code": "no_extractable_text", "severity": "WARN"})
            if normalize(raw) != normalize(sorted_text):
                issues.append({"code": "order_or_spacing_difference", "severity": "WARN"})
            pages.append({"page": i, "raw": raw, "sorted": sorted_text, "issues": issues})
    return pages


def poppler(path):
    exe = shutil.which("pdftotext")
    if not exe:
        return {"status": "NOT RUN", "reason": "pdftotext unavailable"}
    try:
        result = subprocess.run(
            [exe, "-enc", "UTF-8", "-layout", str(Path(path).resolve()), "-"],
            capture_output=True, check=True, timeout=30,
        )
        return {"status": "RUN", "text": result.stdout.decode("utf-8")}
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        return {"status": "NOT RUN", "reason": type(exc).__name__}


def join_pages(pages, key="raw"):
    return "\n".join(p[key] for p in pages)


def check(path, terms, include_text=False):
    pages = extract(path)
    raw, sorted_text = join_pages(pages), join_pages(pages, "sorted")
    independent = poppler(path)
    engines = {"pymupdf_raw": raw, "pymupdf_sorted": sorted_text}
    if independent["status"] == "RUN":
        engines["poppler_layout"] = independent["text"]
    coverage = [
        {"term": term, "found": {name: has_term(text, term) for name, text in engines.items()}}
        for term in terms
    ]
    issues = [
        dict(issue, page=page["page"])
        for page in pages for issue in page["issues"]
    ]
    for item in coverage:
        if not all(item["found"].values()):
            issues.append({"code": "requested_term_missing_in_some_or_all_extractors",
                           "severity": "WARN", **item})
    if independent["status"] == "RUN" and normalize(raw) != normalize(independent["text"]):
        issues.append({"code": "cross_extractor_text_difference", "severity": "WARN"})
    report = {
        "status": "WARN" if issues else "PASS",
        "scope": "scripted text checks only; visual and semantic review not performed",
        "page_count": len(pages),
        "pages": [{"page": p["page"], "characters": len(p["raw"])} for p in pages],
        "issues": issues,
        "term_coverage": coverage,
        "independent_extractor": {k: v for k, v in independent.items() if k != "text"},
    }
    if include_text:
        report["extracted_pages"] = pages
        if independent["status"] == "RUN":
            report["poppler_layout_text"] = independent["text"]
    return report


def compare(old, new, terms):
    before, after = extract(old), extract(new)
    a, b = join_pages(before), join_pages(after)
    return {
        "scope": "raw line diff and literal term changes; semantic regression requires review",
        "old_pages": len(before),
        "new_pages": len(after),
        "old_issues": [dict(x, page=p["page"]) for p in before for x in p["issues"]],
        "new_issues": [dict(x, page=p["page"]) for p in after for x in p["issues"]],
        "term_changes": [
            {"term": t, "old": has_term(a, t), "new": has_term(b, t)} for t in terms
        ],
        "diff": list(difflib.unified_diff(a.splitlines(), b.splitlines(),
                                         fromfile="old", tofile="new", lineterm="")),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("check")
    audit.add_argument("pdf")
    audit.add_argument("--include-text", action="store_true")
    diff = commands.add_parser("diff")
    diff.add_argument("old")
    diff.add_argument("new")
    for cmd in (audit, diff):
        cmd.add_argument("--term", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            report = check(args.pdf, args.term, args.include_text)
        else:
            report = compare(args.old, args.new, args.term)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "NOT RUN", "error": str(exc)}, ensure_ascii=True),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
