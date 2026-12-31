"""Check protected template bytes or the preamble of a custom LaTeX entry file.

A source-diff guard plus a small editable-command denylist. Not a TeX sandbox
or visual equivalence check.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

BEGIN = b"% BEGIN RESUME HELPER EDITABLE CONTENT"
END = b"% END RESUME HELPER EDITABLE CONTENT"

# Heuristic denylist only. Agents can still bypass this; keep host isolation.
_FORBIDDEN = re.compile(
    rb"\\(?:input|include|InputIfFileExists|openin|openout|read|write|"
    rb"newread|newwrite|catcode|usepackage|RequirePackage|documentclass|"
    rb"LoadClass|def|edef|gdef|xdef|let|immediate|special|csname|directlua|"
    rb"renewcommand|geometry|newgeometry|fontsize|"
    rb"setmainfont|setsansfont|setmonofont|setCJKmainfont)(?![A-Za-z@])"
)


def _marker_indexes(path):
    lines = Path(path).read_bytes().splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == BEGIN]
    ends = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == END]
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError("expected exactly one ordered pair of editable markers")
    return lines, starts[0], ends[0]


def protected_parts(path):
    lines, start, end = _marker_indexes(path)
    return b"".join(lines[:start + 1]), b"".join(lines[end:])


def editable_bytes(path):
    lines, start, end = _marker_indexes(path)
    return b"".join(lines[start + 1:end])


def forbidden_editable_commands(path):
    return sorted({m.group(0).decode("ascii") for m in _FORBIDDEN.finditer(editable_bytes(path))})

# Consume comments and control sequences so a commented command or an escaped
# percent sign is not mistaken for the document boundary.
_TEX_TOKEN = re.compile(
    rb"(?P<document>\\begin[ \t\r\n]*\{document\})|\\(?:[A-Za-z@]+|[^\r\n])|%[^\r\n]*"
)


def _preamble(source):
    markers = [token for token in _TEX_TOKEN.finditer(source) if token["document"]]
    if len(markers) != 1:
        raise ValueError("expected one unambiguous document boundary in the main .tex file")
    return source[:markers[0].end()]


def _check_custom(original, revised):
    before, after = _preamble(original), _preamble(revised)
    changed = before != after
    return {
        "status": "FAIL" if changed else "PASS",
        "mode": "custom_preamble",
        "protected_sha256": [hashlib.sha256(before).hexdigest()],
        "issues": ["preamble_changed"] if changed else [],
        "note": "Entry-file preamble only. Review the document body and other project files.",
    }


def check(original, revised):
    original_source = Path(original).read_bytes()
    revised_source = Path(revised).read_bytes()
    if not any(marker in source for source in (original_source, revised_source)
               for marker in (BEGIN, END)):
        return _check_custom(original_source, revised_source)
    before = protected_parts(original)
    after = protected_parts(revised)
    issues = []
    if before != after:
        issues.append("protected_bytes_changed")
    forbidden = forbidden_editable_commands(revised)
    if forbidden:
        issues.append("forbidden_editable_command")
    return {"status": "PASS" if not issues else "FAIL",
            "protected_sha256": [hashlib.sha256(p).hexdigest() for p in before],
            "issues": issues,
            "forbidden_command_count": len(forbidden),
            "forbidden_commands": forbidden,
            "note": "Protected source bytes and editable denylist only; not a sandbox."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original")
    parser.add_argument("revised")
    args = parser.parse_args()
    try:
        report = check(args.original, args.revised)
    except (OSError, ValueError):
        print(json.dumps({"status": "FAIL", "error": "invalid source or markers",
                          "note": "Supply the template or an unambiguous main .tex file."}))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
