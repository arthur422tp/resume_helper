"""Renderer-independent preflight for a generated resume.

The expected text is the intended final visible content, not the JD or raw TeX.
No resume text or link targets are emitted. No commercial ATS guarantee.
"""
import argparse
from collections import Counter
from difflib import Match, SequenceMatcher
import json
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata

import pymupdf
import audit_pdf
import visual_qa


def normalize(text):
    return "".join(unicodedata.normalize("NFKC", text).replace("\u00ad", "").split())


class _Matcher(SequenceMatcher):
    """Use characters absent from the reference as hard match boundaries."""

    def __init__(self, expected, actual):
        super().__init__(None, expected, actual, autojunk=False)
        absent = set(actual).difference(expected)
        self.runs = re.compile("[^" + re.escape("".join(sorted(absent))) + "]+") if absent else None

    def find_longest_match(self, alo=0, ahi=None, blo=0, bhi=None):
        if self.runs:
            ahi = len(self.a) if ahi is None else ahi
            bhi = len(self.b) if bhi is None else bhi
            runs = list(self.runs.finditer(self.b, blo, bhi))
            if not runs:
                return Match(alo, blo, 0)
            # No match can cross a separator. If the upper bound is attained,
            # break ties by earliest reference position, then actual position.
            limit = max(m.end() - m.start() for m in runs)
            best = min((Match(i, m.start(), limit) for m in runs
                        if m.end() - m.start() == limit
                        and (i := self.a.find(m.group(), alo, ahi)) >= 0), default=None)
            if best is not None:
                return best
        return super().find_longest_match(alo, ahi, blo, bhi)


def _isolated_edit(a, b):
    """Certify one substitution with a unique longest aligned block."""
    if len(a) != len(b) or a == b:
        return False
    k = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
    if a[k+1:] != b[k+1:]:
        return False
    if k > len(a) // 2:
        a, b, k = a[::-1], b[::-1], len(a) - k - 1
    end = len(a) - k - 1
    return k < end and a[k:end] not in b and b[k:end] not in a


def fidelity(expected, actual):
    a, b = normalize(expected), normalize(actual)
    if not a:
        raise ValueError("expected text must not be empty")
    if max(len(a), len(b)) > 30000:
        raise ValueError("text exceeds resume preflight limit")
    if a == b:
        common = ordered = len(a)
    elif _isolated_edit(a, b):
        common = ordered = len(a) - 1
    else:
        common = sum((Counter(a) & Counter(b)).values())
        ordered = sum(block.size for block in _Matcher(a, b).get_matching_blocks())
    recall, precision = common / len(a), common / max(1, len(b))
    order = ordered / len(a)
    # Heuristic, not ATS accuracy. Missing exact required phrases are checked separately.
    status = "FAIL" if min(recall, precision) < .98 else (
        "WARN" if order < .98 else "PASS")
    return {"status": status, "expected_chars": len(a), "actual_chars": len(b),
            "character_recall": round(recall, 4),
            "character_precision": round(precision, 4),
            "ordered_match": round(order, 4)}


def snapshot(path):
    with pymupdf.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass or not len(doc):
            raise ValueError("expected readable PDF")
        texts, uris, sizes = [], Counter(), []
        fonts, unembedded, seen = set(), set(), set()
        for page in doc:
            texts.append(page.get_text())
            uris.update(link["uri"] for link in page.get_links() if link.get("uri"))
            sizes.append((round(page.rect.width, 1), round(page.rect.height, 1), page.rotation))
            for xref, _, _, basefont, *_ in page.get_fonts():
                name = re.sub(r"^[A-Z]{6}\+", "", basefont)
                fonts.add(name)
                if xref not in seen:
                    seen.add(xref)
                    try:
                        embedded = bool(doc.extract_font(xref)[3])
                    except (ValueError, RuntimeError):
                        embedded = False
                    if not embedded:
                        unembedded.add(name)
        return "\n".join(texts), uris, sizes, fonts, unembedded


def independent(path):
    exe = shutil.which("pdftotext")
    if not exe:
        return None, "NOT RUN", "pdftotext unavailable"
    try:
        proc = subprocess.run([exe, "-enc", "UTF-8", "-layout",
                               str(Path(path).resolve()), "-"],
                              capture_output=True, timeout=30, check=False)
        if proc.returncode != 0:
            return None, "FAIL", "pdftotext returned nonzero"
        return proc.stdout.decode("utf-8"), (
            "WARN" if proc.stderr.strip() else "PASS"), (
            "pdftotext emitted diagnostics" if proc.stderr.strip() else "")
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None, "FAIL", "independent extraction failed"


def _phrase(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


def has_phrase(text, term):
    fold = audit_pdf.fold_cjk_spaces
    return bool(audit_pdf.phrase_pattern(fold(_phrase(term))).search(fold(_phrase(text))))


def number_tokens(text):
    """Dates, metrics and percentages must survive exactly, not within 98%."""
    found = re.findall(r"\d+(?:[.,]\d+)*(?:\s*%)?", unicodedata.normalize("NFKC", text))
    return Counter("".join(token.split()) for token in found)


def number_fidelity(expected, texts):
    wanted = number_tokens(expected)
    found = [number_tokens(text) for text in texts]
    missing = max(sum((wanted - f).values()) for f in found)
    added = max(sum((f - wanted).values()) for f in found)
    return {"status": "FAIL" if missing or added else "PASS",
            "missing_count": missing, "added_count": added}


# Visible text of the fictional sample in assets/latex/default.tex.
PLACEHOLDERS = ("Example Candidate", "範例姓名", "candidate@example.com",
                "Example Organization", "Example Studio", "Example Document Index",
                "Example University", "Example City")


def missing_link_count(required, actual, records):
    """Count lost label/URI pairs; accept a label that only wrapped differently."""
    joined = audit_pdf.joined_labels(records)
    missing = 0
    for (label, uri), count in (required - actual).items():
        flat = audit_pdf.flat_label(label)
        rejoined = joined.get(uri, "").count(flat) if flat else 0
        missing += max(0, min(count, required[label, uri] - rejoined))
    return missing


def link_records(path):
    return audit_pdf.inspect_links(path, include_links=True)["records"]


def link_counts(path):
    return _count(link_records(path))


def _count(records):
    return Counter((audit_pdf.normalize(r["label"]), r["target"])
                   for r in records if r["target"])


def parse_expected_link(value, actual_uris=()):
    label, sep, uri = value.partition("=")
    if audit_pdf.inspect_uri(value) is None:
        # Preserve a literal target (even with '=https://' in its path), and keep
        # query strings and fragments intact when they contain nested URLs.
        if value in actual_uris or not sep or "?" in label or "#" in label or audit_pdf.inspect_uri(uri):
            return value
    return audit_pdf.expected_link_pair(label, uri)


def validate(pdf, baseline, expected_text, *, expected_terms=(), expected_links=(),
             allowed_removed_links=(), check_baseline_numbers=False):
    if "\f" in expected_text:
        return {"status": "FAIL", "submission_ready": False,
                "error": "expected_text_contains_form_feed",
                "note": "This looks like pdftotext output. Write the complete reference "
                        "from the edited source; do not strip the separators."}
    current = snapshot(pdf)
    text, uris, sizes, fonts, unembedded = current
    old_text, old_uris, old_sizes, old_fonts, _ = current if pdf == baseline else snapshot(baseline)
    pop, parser_status, reason = independent(pdf)
    primary = fidelity(expected_text, text)
    secondary = fidelity(expected_text, pop) if pop is not None else {"status": parser_status}
    if parser_status == "WARN" and secondary["status"] == "PASS":
        secondary["status"] = "WARN"
    if reason:
        secondary["note"] = reason
    # Required terms are visible candidate-approved phrases; never JD target terms.
    texts = [text] + ([pop] if pop is not None else [])
    missing_terms = 0
    for term in expected_terms:
        missing_terms += not all(has_phrase(t, term) for t in texts)
    records = link_records(pdf)
    actual = _count(records)
    required = actual.copy() if pdf == baseline else link_counts(baseline)
    approved = Counter({pair: count for pair, count in required.items()
                        if pair[1] in allowed_removed_links})
    required -= approved
    required_uris = set()
    for expected in expected_links:
        if isinstance(expected, str):
            expected = parse_expected_link(expected, uris)
        if isinstance(expected, str):
            required_uris.add(expected)
        else:
            label, uri = audit_pdf.expected_link_pair(*expected)
            required.setdefault((audit_pdf.normalize(label), uri), 1)
    missing_links = missing_link_count(required, actual, records)
    missing_links += len(required_uris.difference(uris))
    leftovers = sum(any(has_phrase(t, sample) for t in texts) for sample in PLACEHOLDERS)
    geo = visual_qa.inspect(pdf)
    checks = {
        "pymupdf_fidelity": primary,
        "poppler_fidelity": secondary,
        "numbers": number_fidelity(expected_text, texts),
        "template_placeholders": {"status": "FAIL" if leftovers else "PASS",
                                  "count": leftovers},
        "expected_terms": {"status": "FAIL" if missing_terms else
                           ("PASS" if expected_terms else "NOT RUN"),
                           "missing_count": missing_terms},
        "hyperlink_regression": {"status": "FAIL" if missing_links else "PASS",
                                 "missing_count": missing_links,
                                 "approved_removal_count": missing_link_count(approved, actual, records),
                                 "baseline_uri_count": sum(old_uris.values()),
                                 "generated_uri_count": sum(uris.values())},
        "page_layout": {"status": "PASS" if sizes == old_sizes else "WARN",
                        "baseline_pages": len(old_sizes), "generated_pages": len(sizes)},
        "font_consistency": {"status": "PASS" if fonts == old_fonts else "WARN",
                             "baseline_font_count": len(old_fonts),
                             "generated_font_count": len(fonts)},
        "font_embedding": {"status": "WARN" if unembedded or not fonts else "PASS",
                           "unembedded_or_unverified_count": len(unembedded)},
        "pdf_geometry": {"status": geo["status"], "issue_count": len(geo["issues"])},
    }
    statuses = [v["status"] for k, v in checks.items() if k != "expected_terms"
                or expected_terms]
    status = ("FAIL" if "FAIL" in statuses else "WARN"
              if any(s != "PASS" for s in statuses) else "PASS")
    report = {"status": status, "checks": checks, "visual_inspection": "NOT RUN",
              "evidence_validation": "NOT RUN", "submission_ready": False,
              "ready_for_visual_review": status == "PASS",
              "note": "Heuristic preflight only; visual, semantic and user approval remain mandatory."}
    if check_baseline_numbers:
        added = number_tokens(text) - number_tokens(old_text)
        report["advisories"] = {
            "numbers_vs_baseline": {"status": "WARN" if added else "PASS",
                                    "new_count": sum(added.values())}
        }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf")
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--expected-text", required=True,
                        help="UTF-8 plain text of intended final visible content")
    parser.add_argument("--expected-term", action="append", default=[])
    parser.add_argument("--expected-link", action="append", default=[],
                        metavar="[LABEL=]URI",
                        help="required URI or label-to-URI association (offline)")
    parser.add_argument("--expected-link-pair", action="append", nargs=2, default=[],
                        metavar=("LABEL", "URI"), help="require this label and URI as separate arguments")
    parser.add_argument("--allow-removed-link", action="append", default=[], metavar="URI",
                        help="baseline link target whose removal the candidate approved")
    parser.add_argument("--check-baseline-numbers", action="store_true",
                        help="report additional numeric tokens as a nonblocking advisory")
    args = parser.parse_args(argv)
    try:
        result = validate(args.pdf, args.baseline,
                          Path(args.expected_text).read_text(encoding="utf-8"),
                          expected_terms=args.expected_term,
                          expected_links=args.expected_link + args.expected_link_pair,
                          allowed_removed_links=args.allow_removed_link,
                          check_baseline_numbers=args.check_baseline_numbers)
    except Exception as exc:
        print(json.dumps({"status": "NOT RUN", "error": type(exc).__name__,
                          "submission_ready": False}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
