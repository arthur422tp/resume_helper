"""Check unchanged bytes outside the bundled template's editable region.

A source-diff guard, not a TeX security sandbox or visual equivalence check.
"""
import argparse
import hashlib
import json
from pathlib import Path

BEGIN = b"% BEGIN RESUME HELPER EDITABLE CONTENT"
END = b"% END RESUME HELPER EDITABLE CONTENT"


def protected_parts(path):
    lines = Path(path).read_bytes().splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == BEGIN]
    ends = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == END]
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError("expected exactly one ordered pair of editable markers")
    return b"".join(lines[:starts[0] + 1]), b"".join(lines[ends[0]:])


def check(original, revised):
    before = protected_parts(original)
    after = protected_parts(revised)
    return {"status": "PASS" if before == after else "FAIL",
            "protected_sha256": [hashlib.sha256(p).hexdigest() for p in before],
            "note": "Protected source bytes only; inspect editable commands and rendered pages."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original")
    parser.add_argument("revised")
    args = parser.parse_args()
    try:
        report = check(args.original, args.revised)
    except (OSError, ValueError):
        print(json.dumps({"status": "FAIL", "error": "invalid source or markers"}))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
