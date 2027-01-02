"""Compare private, line-oriented references against candidate-approved facts."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import unicodedata

from resume_edits import PlanError, require


def read_json(path):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate JSON keys")
        return dict(pairs)
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def clean(text):
    require(isinstance(text, str), "expected a string")
    return " ".join(unicodedata.normalize("NFC", text).split())


def lines(text):
    return [clean(line.strip().removeprefix("•")) for line in text.splitlines()
            if line.strip().removeprefix("•").strip()]


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


NUMBER = re.compile(
    r"[+−-]?\d+(?:[.,:/-]\d+)*(?:\s*(?:%|×|(?:ms|s|kg|GB|MB|x|years?)\b|年|月|日))?"
)


def quantities(text):
    # Diagnostics only. Exact approved wording governs acceptance.
    return NUMBER.findall(text)


class Registry:
    """Index each complete approved wording by one stable fact ID."""
    def __init__(self, data):
        require(isinstance(data, dict) and set(data) == {"facts", "evidence"}, "invalid registry")
        facts, evidence = data["facts"], data["evidence"]
        require(isinstance(facts, dict) and facts and isinstance(evidence, dict), "empty registry")
        self.data = data
        self.index = {}
        for key, fact in facts.items():
            require(clean(key) and isinstance(fact, dict)
                    and set(fact) == {"evidence_id", "wordings", "protected"}, "invalid fact")
            ref = fact["evidence_id"]
            require(clean(ref) and ref in evidence, "unknown evidence")
            record = evidence[ref]
            require(record["status"] == "SUPPORTED" and clean(record["source"]),
                    "unsupported evidence")
            variants, anchors = fact["wordings"], fact["protected"]
            require(isinstance(variants, list) and variants and isinstance(anchors, list),
                    "invalid wording or protected phrases")
            reference = None
            for variant in variants:
                text = clean(variant)
                require(text and len(variant.splitlines()) == 1 and text not in self.index,
                        "empty or ambiguous wording")
                require(all(clean(a) and clean(a) in text for a in anchors),
                        "missing protected phrase")
                require(not quantities(text) or any(re.search(r"[^\W\d_]", clean(a)) for a in anchors),
                        "numeric fact needs protected context")
                # Every number must be inside a protected span, including its sign and unit.
                covered = [False] * len(text)
                for anchor in anchors:
                    for match in re.finditer(re.escape(clean(anchor)), text):
                        covered[match.start():match.end()] = [True] * len(match.group())
                require(all(all(covered[m.start():m.end()]) for m in NUMBER.finditer(text)),
                        "unprotected numeric value or unit")
                tokens = Counter(quantities(text))
                require(reference is None or reference == tokens, "inconsistent quantities")
                reference = tokens
                self.index[text] = key

    def approvals(self, bullets, plan):
        """Bind edits to the original bullet even when multiple bullets move."""
        approved = {}
        for op in plan["operations"]:
            if op["op"] != "edit":
                continue
            old = bullets[op["target"]].text
            new = op.get("text", old)
            if new == old and "fact_id" not in op:
                continue
            key = self.index.get(clean(old))
            require(key and key == self.index.get(clean(new)) and op.get("fact_id", key) == key,
                    "edit must keep the same approved fact")
            op["fact_id"] = key
            approved[key] = {"original": old, "target": op["target"], "approved_text": new,
                             "evidence_id": self.data["facts"][key]["evidence_id"]}
        return approved

    def compare(self, before, after):
        old, new = lines(before), lines(after)
        require(old and new, "empty reference")
        records = []
        issues = []
        terms = []
        versions = []
        contexts = []
        for name, rows in (("previous", old), ("current", new)):
            found = {}
            context = {}
            preceding = []
            for row in rows:
                key = self.index.get(row)
                if key:
                    if key in found:
                        issues.append({"code": "duplicate_fact", "version": name, "fact_id": key})
                    found[key] = row
                    context[key] = tuple(preceding[-3:])
                else:
                    # Unregistered headings can change attribution even for identical text.
                    preceding.append(row)
            contexts.append(context)
            versions.append(found)
        prior, current = versions
        for key in sorted(prior.keys() | current.keys()):
            fact = self.data["facts"][key]
            a, b = prior.get(key), current.get(key)
            change = ("added" if not a else "removed" if not b else
                      "unchanged" if a == b else "reworded")
            moved = bool(a and b and contexts[0][key] != contexts[1][key])
            if moved and change == "unchanged":
                change = "context_changed"
            if b:
                terms.extend(fact["protected"])
            if not b:
                issues.append({"code": "missing_fact", "fact_id": key})
            records.append({"fact_id": key, "evidence_id": fact["evidence_id"],
                            "change": change, "before": a, "after": b,
                            "context_changed": moved,
                            "quantities_before": quantities(a or ""),
                            "quantities_after": quantities(b or "")})
        if not current:
            issues.append({"code": "no_current_facts"})
        # Unchanged unregistered text carries no claim of evidence coverage.
        left, right = [Counter(x for x in rows if x not in self.index) for rows in (old, new)]
        for code, delta in (("unmapped_removed", left - right), ("unmapped_added", right - left)):
            for row in delta.elements():
                issues.append({"code": code, "text": row, "quantities": quantities(row)})
        queue = [r["fact_id"] for r in records if r["change"] != "unchanged"]
        verdict = "FAIL" if issues else "PASS"
        return {"status": verdict, "fact_consistency": verdict, "issues": issues, "facts": records,
                "untracked_lines": sum(right.values()), "review_ids": queue,
                "review_digest": digest([self.data, old, new]),
                "semantic_review": "PENDING" if queue else "NOT RUN"}, terms


def review(report, decisions):
    """Validate a separate reviewer's decisions without inferring semantic support."""
    require(decisions["review_digest"] == report["review_digest"], "stale review")
    results = decisions["results"]
    require(isinstance(results, dict) and set(results) == set(report["review_ids"])
            and results, "missing or unexpected review IDs")
    for result in results.values():
        require(result["status"] in ("SUPPORTED", "PARTIAL", "UNVERIFIED", "CONTRADICTED")
                and clean(result["reason"]), "invalid semantic review")
    passed = all(x["status"] == "SUPPORTED" for x in results.values())
    report["semantic_review"] = "PASS" if passed else "FAIL"
    report["results"] = results
    if not passed:
        report["status"] = "FAIL"


def save(report, path):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                   "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("facts", "before", "after", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--review", type=Path)
    args = parser.parse_args(argv)
    try:
        registry = Registry(read_json(args.facts))
        report, _ = registry.compare(args.before.read_text(encoding="utf-8"),
                                     args.after.read_text(encoding="utf-8"))
        if args.review:
            review(report, read_json(args.review))
        save(report, args.output)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({"status": "ERROR", "reason": str(exc) if isinstance(exc, PlanError)
                          else type(exc).__name__}))
        return 2
    print(json.dumps({"status": report["status"], "semantic_review": report["semantic_review"],
                      "issues": len(report["issues"]), "review_count": len(report["review_ids"])}))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
