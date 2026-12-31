"""Deterministic PDF geometry checks; this is not a rendered-page inspection.

The report's status describes only pdf_geometry. visual_inspection is always
NOT RUN because this script does not render and visually inspect page images.
Overlap checks are pairwise O(n^2) over text spans and use a 20% smaller-span
threshold, so adjacent bold/regular fragments can warn on dense resumes.
"""
import argparse
import json
from itertools import combinations
from pathlib import Path
import sys


def _spans(page):
    """Return text span bboxes as (x0, y0, x1, y1, text)."""
    return [
        (*map(float, span["bbox"]), text)
        for block in page.get_text("dict")["blocks"] if block["type"] == 0
        for line in block["lines"]
        for span in line["spans"] if (text := span["text"].strip())
    ]


def _overflows(page_rect, box, tolerance=0.5):
    x0, y0, x1, y1 = box[:4]
    return (
        x0 < page_rect.x0 - tolerance
        or y0 < page_rect.y0 - tolerance
        or x1 > page_rect.x1 + tolerance
        or y1 > page_rect.y1 + tolerance
    )


def _intersects(a, b, min_overlap_ratio=0.2):
    """Ignore tiny bbox contacts; flag substantial overlap relative to smaller span."""
    ax0, ay0, ax1, ay1 = a[:4]
    bx0, by0, bx1, by1 = b[:4]
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    if ix1 <= ix0 or iy1 <= iy0:
        return False

    intersection = (ix1 - ix0) * (iy1 - iy0)
    area_a = max(0.0, ax1 - ax0) * max(0.0, ay1 - ay0)
    area_b = max(0.0, bx1 - bx0) * max(0.0, by1 - by0)
    smaller_area = min(area_a, area_b)
    return smaller_area > 0 and intersection / smaller_area >= min_overlap_ratio


def _hidden_text(page):
    """Count text runs a reader cannot see: invisible, transparent, tiny, or white on white."""
    fills = [d["rect"] for d in page.get_drawings()
             if d.get("fill") and min(d["fill"]) < 0.9]
    fills += [info["bbox"] for info in page.get_image_info()]
    count = 0
    for run in page.get_texttrace():
        if not any(chr(char[0]).strip() for char in run["chars"]):
            continue
        white = min(run["color"], default=0) > 0.95 and len(run["color"]) != 4
        covered = any(_intersects(run["bbox"], fill) for fill in fills)
        count += (run["type"] == 3 or run["opacity"] < 0.05 or run["size"] < 4
                  or (white and not covered))
    return count


def inspect(path):
    import pymupdf

    path = Path(path)
    if not path.is_file() or path.suffix.lower() != ".pdf":
        raise ValueError("expected an existing .pdf file")

    issues = []
    page_summaries = []
    with pymupdf.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass or not len(doc):
            raise ValueError("not a readable, nonempty, unencrypted PDF")

        for page_no, page in enumerate(doc, 1):
            spans = _spans(page)
            images = page.get_images(full=True)
            page_summaries.append({
                "page": page_no,
                "width": float(page.rect.width),
                "height": float(page.rect.height),
                "text_span_count": len(spans),
                "image_count": len(images),
            })

            def warn(code, **details):
                issues.append({"page": page_no, "code": code, "severity": "WARN", **details})

            if not spans:
                warn("no_extractable_text", has_images=bool(images))
            hidden = _hidden_text(page)
            if hidden:
                warn("possible_hidden_text", count=hidden)
            # Extracted spans use unrotated coordinates, while page.rect includes rotation.
            text_bounds = page.rect * page.derotation_matrix
            for index, box in enumerate(spans, 1):
                if _overflows(text_bounds, box):
                    warn("page_overflow", span=index)
            for (i, left), (j, right) in combinations(enumerate(spans, 1), 2):
                if left[1] < right[3] and right[1] < left[3] and _intersects(left, right):
                    warn("text_span_overlap", spans=[i, j])

    return {
        "schema_version": "0.2.0-geometry",
        "dimension": "pdf_geometry",
        "status": "WARN" if issues else "PASS",
        "visual_inspection": "NOT RUN",
        "scope": (
            "deterministic text-span geometry checks only; "
            "page images are not rendered or visually inspected; "
            "does not prove commercial ATS rendering"
        ),
        "page_count": len(page_summaries),
        "pages": page_summaries,
        "issues": issues,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf")
    args = parser.parse_args(argv)
    try:
        report = inspect(args.pdf)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"status": "NOT RUN", "dimension": "pdf_geometry",
                 "visual_inspection": "NOT RUN", "error": str(exc)}
        print(json.dumps(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())