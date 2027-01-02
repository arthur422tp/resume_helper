"""Narrow reader and patcher for populated copies of the bundled template."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

import audit_pdf
import check_template_lock as lock

TEMPLATE = Path(__file__).resolve().parents[1] / "assets/latex/default.tex"
FIELDS = {"Section": 1, "Job": 3, "Bullet": 1, "ResearchTitle": 2,
          "Skill": 2, "Education": 2, "Degree": 2}
STYLES = ("textbf", "emph", "textit")
ESCAPE = {c: "\\" + c for c in "#$%&_{}"}
ESCAPE.update({"\\": r"\textbackslash{}", "~": r"\textasciitilde{}",
               "^": r"\textasciicircum{}"})
LITERALS = {v: k for k, v in ESCAPE.items()}
LITERALS.update({r"$\vert$": "|", r"\quad": " ", "---": "—", "--": "–",
                 "``": "“", "''": "”"})


class PlanError(ValueError):
    """A fixed diagnostic safe to expose without source or manifest content."""


def require(condition, reason):
    if not condition:
        raise PlanError(reason)


class Reader:
    """Consume a closed grammar. Never silently skip an unknown TeX command."""
    def __init__(self, source):
        self.rest = source
        self.links = []

    def take(self, token):
        if self.rest.startswith(token):
            self.rest = self.rest[len(token):]
            return True
        return False

    def need(self, token):
        require(self.take(token), "unsupported template syntax")

    def field(self, *, plain=False, highlights=None, uri_mode=False):
        self.need("{")
        text = ""
        while not self.take("}"):
            require(self.rest, "unterminated argument")
            if not plain and self.take(r"\href"):
                require(highlights is None, "linked bullet requires manual editing")
                uri = self.field(plain=True, uri_mode=True)
                label = self.field(plain=True)
                self.links.append(audit_pdf.expected_link_pair(label, uri))
                text += label
                continue
            style = next((s for s in STYLES if not plain and self.take("\\" + s)), None)
            if style:
                phrase = self.field(plain=True)
                if highlights is not None:
                    highlights.append((style, phrase))
                text += phrase
                continue
            literal = next((v for k, v in LITERALS.items()
                            if (not uri_mode or k.startswith("\\")) and self.take(k)), None)
            if literal is not None:
                text += literal
                continue
            require((uri_mode and self.rest[0] == "_") or self.rest[0] not in "\\{}%$#&_^~\n\r", "unsupported inline syntax")
            text += self.rest[0]
            self.rest = self.rest[1:]
        return text


@dataclass
class Bullet:
    line: int
    group: int
    text: str
    highlights: list


def parse(source):
    body = source.split(lock.BEGIN.decode(), 1)[1].split(lock.END.decode(), 1)[0]
    lines = body.splitlines(keepends=True)
    header_end = next((i for i, line in enumerate(lines) if line.strip() == r"\resumeHeader"), None)
    require(header_end is not None, "missing header")
    header = "".join(line for line in lines[:header_end] if not line.lstrip().startswith("%"))
    reader = Reader(re.sub(r"(?<!\\)%\r?\n[ \t]*", "", header).replace("\r", "").replace("\n", " "))
    visible, bullets = [], {}
    for name in ("Name", "LocalName", "Headline", "Contact"):
        reader.rest = reader.rest.lstrip()
        reader.need(r"\newcommand{\candidate" + name + "}")
        visible.append(reader.field())
    reader.rest = reader.rest.strip()
    reader.need(r"\hypersetup{pdfauthor={\candidateName},pdftitle={\candidateName\ - Resume}}")
    require(not reader.rest, "unknown header content")
    group = 0
    for i in range(header_end + 1, len(lines)):
        reader.rest = lines[i].strip()
        if not reader.rest or reader.rest.startswith("%"):
            continue
        reader.need(r"\resume")
        kind = next((k for k in FIELDS if reader.take(k)), None)
        require(kind, "unsupported block")
        if kind == "Bullet":
            highlights = []
            text = reader.field(highlights=highlights)
            bullets[f"b{len(bullets)+1}"] = Bullet(i, group, text, highlights)
            visible.append("• " + text)
        else:
            group += 1
            args = [reader.field() for _ in range(FIELDS[kind])]
            if kind == "Job":
                args[1], args[2] = args[2], args[1]
            if kind == "Skill":
                args[0] += ":"
            visible.extend(args)
        require(not reader.rest, "unexpected trailing content")
    return body, lines, bullets, "\n".join(visible), reader.links


def escape(text):
    return "".join(ESCAPE.get(c, c) for c in text)


def render(text, highlights):
    require(isinstance(text, str) and text.strip() and text.isprintable(), "invalid bullet")
    spans = []
    for style, phrase in highlights:
        require(style in STYLES and phrase.strip() and text.count(phrase) == 1,
                "missing or ambiguous emphasis")
        start = text.index(phrase)
        spans.append((start, start + len(phrase), style))
    result, pos = "", 0
    for start, end, style in sorted(spans):
        require(start >= pos, "overlapping emphasis")
        result += escape(text[pos:start]) + "\\" + style + "{" + escape(text[start:end]) + "}"
        pos = end
    return r"\resumeBullet{" + result + escape(text[pos:]) + "}"


METRIC = re.compile(r"[+−-]?\d+(?:[.,]\d+)*(?:\s*(?:%|ms|s|kg|GB|MB|x|×|years?\b))?")


def apply(source, plan, evidence):
    require(len(source) <= 250_000, "oversized template")
    require(set(plan) <= {"sha256", "operations", "fixed_emphasis"}
            and isinstance(plan["operations"], list)
            and type(plan.get("fixed_emphasis", False)) is bool, "invalid plan")
    require(sha256(source).hexdigest() == plan["sha256"], "stale source")
    original = source.decode("utf-8")
    body, lines, bullets, _, _ = parse(original)
    order = list(bullets)
    edits, moves, changes = {}, set(), []
    intended = {key: b.text for key, b in bullets.items()}
    for op in plan["operations"]:
        target = op["target"]
        require(target in bullets, "unknown target")
        item = bullets[target]
        if op["op"] == "move":
            before = op["before"]
            require(set(op) == {"op", "target", "before"} and before in bullets
                    and before != target and target not in moves
                    and bullets[before].group == item.group, "invalid move")
            order.remove(target)
            order.insert(order.index(before), target)
            moves.add(target)
            continue
        require(op["op"] == "edit" and target not in edits and
                set(op) <= {"op", "target", "text", "highlight", "style", "fact_id"},
                "invalid or duplicate edit")
        text = op.get("text", item.text)
        marks = item.highlights.copy()
        if "highlight" in op:
            require(plan.get("fixed_emphasis", False) is False, "emphasis fixed")
            marks.append((op.get("style", "textbf"), op["highlight"]))
        else:
            require("style" not in op, "style needs highlight")
        require(text != item.text or marks != item.highlights, "empty edit")
        rendered = render(text, marks)
        metrics_changed = METRIC.findall(text) != METRIC.findall(item.text)
        # A token list cannot catch a changed subject with unchanged values.
        numeric_rewrite = text != item.text and bool(METRIC.search(text) or METRIC.search(item.text))
        if numeric_rewrite or "fact_id" in op:
            require(isinstance(op.get("fact_id"), str) and op["fact_id"].strip()
                    and op["fact_id"] in evidence, "missing evidence")
            fact = evidence[op["fact_id"]]
            require(fact["target"] == target and fact["original"] == item.text
                    and fact["approved_text"] == text and fact["evidence_id"].strip(),
                    "unverified claim")
        intended[target] = text
        edits[target] = rendered
        changes.append({"target": target, "text_changed": text != item.text,
                        "metrics_changed": metrics_changed, "numeric_review": numeric_rewrite,
                        "added_emphasis": len(marks) - len(item.highlights),
                        "fact_id": op.get("fact_id")})
    require(edits or order != list(bullets), "no effective changes")
    updated = lines.copy()
    for slot, target in zip(bullets.values(), order):
        line = lines[bullets[target].line]
        if target in edits:
            line = line.replace(line.strip(), edits[target], 1)
        updated[slot.line] = line
    revised = original.replace(body, "".join(updated), 1)
    _, _, final, expected, links = parse(revised)
    require([b.text for b in final.values()] == [intended[key] for key in order],
            "text changed during TeX encoding")
    return revised, expected, links, {
        "edits": changes, "order": order, "original_order": list(bullets),
        "changed_bullets": sum(c["text_changed"] for c in changes),
        "added_emphasis": sum(c["added_emphasis"] for c in changes),
        "moved_targets": [key for i, key in enumerate(bullets)
                          if key in moves and order[i] != key],
    }
