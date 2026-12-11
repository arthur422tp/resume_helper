"""Deterministic PDF geometry checks; this is not a rendered-page inspection.

The report's status describes only pdf_geometry. visual_inspection is always
NOT RUN because this script does not render and visually inspect page images.
"""
import argparse
import json
from pathlib import Path
import sys


def _spans(page):
    """Return text span bboxes as (x0, y0, x1, y1, text)."""
    out = []
    for block in page.get_text("dict").get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = str(span.get("text", "")).strip()
                if not text:
                    continue
                x0, y0, x1, y1 = span["bbox"]
                out.append((float(x0), float(y0), float(x1), float(y1), text))
    return out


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

            if not spans:
                issues.append({
                    "page": page_no,
                    "code": "no_extractable_text",
                    "severity": "WARN",
                    "has_images": bool(images),
                })
                continue

            for index, box in enumerate(spans, 1):
                if _overflows(page.rect, box):
                    issues.append({
                        "page": page_no,
                        "span": index,
                        "code": "page_overflow",
                        "severity": "WARN",
                    })

            for i, left in enumerate(spans):
                for j in range(i + 1, len(spans)):
                    right = spans[j]
                    if _intersects(left, right):
                        issues.append({
                            "page": page_no,
                            "spans": [i + 1, j + 1],
                            "code": "text_span_overlap",
                            "severity": "WARN",
                        })

    status = "WARN" if any(i["severity"] == "WARN" for i in issues) else "PASS"
    if any(i["severity"] == "FAIL" for i in issues):
        status = "FAIL"

    return {
        "schema_version": "0.2.0-geometry",
        "dimension": "pdf_geometry",
        "status": status,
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
        print(
            json.dumps({
                "status": "NOT RUN",
                "dimension": "pdf_geometry",
                "visual_inspection": "NOT RUN",
                "error": str(exc),
            }, ensure_ascii=True),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())