"""Local, deterministic PDF diagnostics; no commercial ATS simulation."""
import argparse
from collections import Counter
import difflib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unicodedata
from urllib.parse import urlsplit


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


# Permit adjacency to Han, kana and Hangul while retaining Unicode word
# boundaries elsewhere, including after punctuation in skills such as C++.
_CJK = (r"\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af"
        r"\u3040-\u30ff\u31f0-\u31ff\u1100-\u11ff\uac00-\ud7af")
_WORD = rf"[^\W{_CJK}]"


# Line wraps insert whitespace that Chinese, Japanese and Korean text does not have.
_CJK_SPACE = re.compile(rf"(?<=[{_CJK}\u3000-\u303f])\s+|\s+(?=[{_CJK}\u3000-\u303f])")


def fold_cjk_spaces(text):
    """Drop whitespace beside CJK characters. Apply to both sides of a comparison."""
    return _CJK_SPACE.sub("", text)


def phrase_pattern(value):
    """Compile a literal after the caller's case and whitespace normalization."""
    if not value:
        raise ValueError("terms must not be empty")
    left = "" if re.fullmatch(f"[{_CJK}]", value[0]) else f"(?<!{_WORD})"
    right = "" if re.fullmatch(f"[{_CJK}]", value[-1]) else f"(?!{_WORD})"
    # A literal ending in the language name C must not match the start of C++ or C#.
    if re.search(rf"(?<!{_WORD})[Cc]$", value):
        right += r"(?!\+\+|#)"
    return re.compile(left + re.escape(value) + right)


def _term_pattern(term):
    return phrase_pattern(fold_cjk_spaces(normalize(term)))


def has_term(text, term):
    return bool(_term_pattern(term).search(fold_cjk_spaces(normalize(text))))


def inspect_text(text):
    categories = Counter(map(unicodedata.category, text))
    counts = {"replacement_character": text.count("\ufffd"),
              "private_use_character": categories["Co"],
              "unexpected_control_character": categories["Cc"] - sum(text.count(c) for c in "\n\r\t\f")}
    return [{"code": code, "severity": "WARN", "count": n} for code, n in counts.items() if n]


def _tokens(text):
    """Split at CJK edges: extractors disagree on spaces between CJK and Latin text."""
    return re.findall(rf"[{_CJK}]+|[^\s{_CJK}]+", normalize(text))


def compare_text(a, b):
    """Conservative token diagnostics; INFO is not proof of semantic equivalence."""
    a, b = _tokens(a), _tokens(b)
    if a == b:
        return None
    left, right = Counter(a), Counter(b)
    if left != right:
        lost, added = left - right, right - left
        return {"code": "token_content_difference", "severity": "WARN",
                "missing_token_count": sum(lost.values()),
                "added_token_count": sum(added.values())}
    changed = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    span = changed[-1] - changed[0] + 1
    return {"code": "local_token_reorder" if span <= 8 else "broad_token_reorder",
            "severity": "INFO" if span <= 8 else "WARN",
            "changed_span_tokens": span}


def inspect_uri(uri):
    """Syntax only; never resolve or visit targets."""
    if not uri or any(c.isspace() or unicodedata.category(c) == "Cc" for c in uri):
        return "malformed_link_target"
    try:
        parsed = urlsplit(uri)
        if parsed.scheme in ("http", "https"):
            if not parsed.hostname:
                return "malformed_link_target"
            _ = parsed.port
        elif parsed.scheme == "mailto":
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", parsed.path):
                return "malformed_link_target"
        elif parsed.scheme == "tel":
            number = parsed.path.partition(";")[0]
            if not re.fullmatch(r"\+?[0-9().-]+", number) or not any(c.isdigit() for c in number):
                return "malformed_link_target"
        else:
            return "unsupported_link_scheme"
    except ValueError:
        return "malformed_link_target"
    return None


def expected_link_pair(label, uri):
    if not label.strip() or inspect_uri(uri):
        raise ValueError("expected a nonempty link label and a valid http(s), mailto or tel URI")
    return label, uri


def flat_label(text):
    return "".join(normalize(text).split())


def joined_labels(records):
    """Join label fragments per target; a wrapped link is stored as one record per line."""
    joined = {}
    for record in records:
        joined[record["target"]] = joined.get(record["target"], "") + flat_label(record["label"])
    return joined


def _address(url):
    """Compare what a reader sees: ignore scheme, www, host case and a trailing slash."""
    host, slash, rest = re.sub(r"^https?://", "", url, flags=re.I).partition("/")
    return re.sub(r"^www\.", "", host.casefold()) + (slash + rest).rstrip("/")


def label_disagrees(label, uri):
    """True when a label that shows an address leads somewhere else."""
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", label):
        return uri.partition("?")[0].casefold() != "mailto:" + label.casefold()
    # A bare host such as Node.js can be a product name, so require www. or a path.
    if re.match(r"https?://", label, re.I) or re.fullmatch(
            r"(?:www\.[^\s/]+|[\w-]+(?:\.[\w-]+)*\.[a-z]{2,})/\S*|www\.\S+", label, re.I):
        return _address(label) != _address(uri)
    return False


def _label_reader(page):
    """Return a get_textbox equivalent that reads the page's characters only once."""
    lines = [(line["bbox"], [(char["bbox"], char["c"]) for span in line["spans"]
                             for char in span["chars"]])
             for block in page.get_text("rawdict", flags=0)["blocks"] if block["type"] == 0
             for line in block["lines"]]

    def touches(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    def read(rect):
        found = ("".join(c for box, c in chars if touches(box, rect))
                 for bbox, chars in lines if touches(bbox, rect))
        return "\n".join(text for text in found if text).strip()

    return read

def _wrapped_address_end(links, labels, start, uri):
    """Return the last fragment index when consecutive annotations show the exact address."""
    if not uri.startswith(("http://", "https://")):
        return start
    target = _address(uri)
    shown = labels[start]
    for index in range(start + 1, len(links)):
        if not target.startswith(_address(shown)) or links[index].get("uri") != uri:
            break
        shown += labels[index]
        if _address(shown) == target:
            return index
    return start


def inspect_links(path, expected_links=(), include_links=False):
    import pymupdf

    records, issues = [], []
    with pymupdf.open(path) as doc:
        for page_no, page in enumerate(doc, 1):
            links = page.get_links()
            if not links:
                continue
            read_label = _label_reader(page)
            labels = [read_label(link["from"]) for link in links]
            wrapped_through = -1
            for index, (link, label) in enumerate(zip(links, labels)):
                uri = link.get("uri", "")
                location = {"page": page_no, "link": index + 1}
                records.append({**location, "label": label, "target": uri,
                                "kind": link["kind"]})
                if link["kind"] != pymupdf.LINK_URI:
                    issues.append({**location, "code": "non_uri_link", "severity": "INFO"})
                    continue
                error = inspect_uri(uri)
                if error:
                    issues.append({**location, "code": error, "severity": "WARN"})
                if index > wrapped_through and label_disagrees(label, uri):
                    wrapped_through = _wrapped_address_end(links, labels, index, uri)
                    if wrapped_through == index:
                        issues.append({**location, "code": "literal_link_label_mismatch",
                                       "severity": "WARN"})
    joined = joined_labels(records) if expected_links else {}
    for label, expected in expected_links:
        candidates = [r for r in records if normalize(r["label"]) == normalize(label)]
        if not candidates:
            if flat_label(label) in joined.get(expected, ""):
                continue
            issues.append({"code": "expected_link_label_missing", "severity": "WARN"})
        elif len(candidates) != 1:
            issues.append({"code": "expected_link_label_ambiguous", "severity": "WARN",
                           "candidate_count": len(candidates)})
        elif candidates[0]["target"] != expected:
            r = candidates[0]
            issues.append({"code": "expected_link_target_mismatch", "severity": "WARN",
                           "page": r["page"], "link": r["link"]})
    result = {"count": len(records), "expected_count": len(expected_links),
              "issues": issues, "reachability": "NOT RUN"}
    if include_links:
        result["records"] = records
    return result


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
            tp = page.get_textpage(flags=pymupdf.TEXTFLAGS_TEXT)
            raw = page.get_text("text", textpage=tp)
            sorted_text = page.get_text("text", sort=True, textpage=tp)
            issues = inspect_text(raw)
            if not raw.strip():
                issues.append({"code": "no_extractable_text", "severity": "WARN"})
            difference = compare_text(raw, sorted_text)
            if difference:
                issues.append(dict(difference, comparison="pymupdf_raw_vs_sorted"))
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


def check(path, terms=(), include_text=False, *, target_terms=(),
          expected_links=(), include_links=False, include_all_text=False):
    pages = extract(path)
    raw, sorted_text = join_pages(pages), join_pages(pages, "sorted")
    independent = poppler(path)
    engines = {"pymupdf_raw": raw, "pymupdf_sorted": sorted_text}
    if independent["status"] == "RUN":
        engines["poppler_layout"] = independent["text"]

    normalized = {name: fold_cjk_spaces(normalize(text)) for name, text in engines.items()}

    def coverage(requested):
        for term in requested:
            pattern = _term_pattern(term)
            yield {"term": term, "found": {name: bool(pattern.search(text))
                                           for name, text in normalized.items()}}

    expected = list(coverage(terms))
    targets = coverage(target_terms)
    issues = [dict(issue, page=p["page"]) for p in pages for issue in p["issues"]]
    for item in expected:
        if not all(item["found"].values()):
            issues.append({"code": "expected_visible_term_missing", "severity": "WARN", **item})
    if independent["status"] == "RUN":
        difference = compare_text(raw, independent["text"])
        if difference:
            issues.append(dict(difference, comparison="pymupdf_raw_vs_poppler"))
    links = inspect_links(path, expected_links, include_links)
    report = {
        "schema_version": "0.3.0",
        "status": "WARN" if any(i["severity"] == "WARN" for i in issues + links["issues"]) else "PASS",
        "scope": "scripted PDF checks only; visual and semantic review not performed",
        "page_count": len(pages),
        "pages": [{"page": p["page"], "characters": len(p["raw"])} for p in pages],
        "issues": issues,
        "expected_term_coverage": expected,
        "term_coverage": expected,  # legacy alias
        "target_term_coverage": [
            dict(item, status="PRESENT" if all(item["found"].values())
                 else "ABSENT" if not any(item["found"].values()) else "MIXED")
            for item in targets
        ],
        "links": links,
        "independent_extractor": {k: v for k, v in independent.items() if k != "text"},
    }
    if include_text or include_all_text:
        report["extracted_pages"] = [
            page if include_all_text or any(
                issue.get("comparison") == "pymupdf_raw_vs_sorted" and issue["severity"] == "WARN"
                for issue in page["issues"])
            else {key: value for key, value in page.items() if key != "sorted"}
            for page in pages]
        poppler_warned = any(issue.get("comparison") == "pymupdf_raw_vs_poppler"
                             and issue["severity"] == "WARN" for issue in issues)
        if independent["status"] == "RUN" and (include_all_text or poppler_warned):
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
    audit.add_argument("--include-text", action="store_true",
                       help="include raw text and extractions with material differences")
    audit.add_argument("--include-all-text", action="store_true",
                       help="include all available extraction variants")
    diff = commands.add_parser("diff")
    diff.add_argument("old")
    diff.add_argument("new")
    audit.add_argument("--expected-term", "--term", dest="term", action="append", default=[])
    audit.add_argument("--target-term", action="append", default=[])
    audit.add_argument("--expected-link", action="append", default=[], metavar="LABEL=URI")
    audit.add_argument("--expected-link-pair", action="append", nargs=2, default=[],
                       metavar=("LABEL", "URI"))
    audit.add_argument("--include-links", action="store_true")
    diff.add_argument("--term", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            expected_links = [expected_link_pair(*pair) for pair in args.expected_link_pair]
            for pair in args.expected_link:
                label, _, uri = pair.partition("=")
                expected_links.append(expected_link_pair(label, uri))
            report = check(args.pdf, args.term, args.include_text,
                           target_terms=args.target_term, expected_links=expected_links,
                           include_links=args.include_links, include_all_text=args.include_all_text)
        else:
            report = compare(args.old, args.new, args.term)
        # Escaping turns each CJK character into six ASCII characters of agent context.
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "NOT RUN", "error": str(exc)}, ensure_ascii=True),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
