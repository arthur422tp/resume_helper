"""Run from repository root with Python 3.10+."""
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
from time import perf_counter

sys.path.insert(0, str(Path("skills/resume-audit/scripts").resolve()))
import pymupdf
import audit_pdf
import validate_generated_pdf as gate


def measure(name, call):
    samples = []
    for _ in range(5):
        start = perf_counter()
        result = call()
        samples.append((perf_counter() - start) * 1000)
        digest = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
        if len(samples) == 1:
            first = digest
        assert digest == first
    print(name, "ms", *(round(t, 4) for t in samples), "median",
          round(median(samples), 4), "sha256", first, flush=True)


with tempfile.TemporaryDirectory() as tmp:
    pdf = Path(tmp) / "resume.pdf"
    lines = []
    with pymupdf.open() as doc:
        for n in range(2):
            page = doc.new_page()
            for i in range(55):
                line = (f"Project {55*n+i}: Built Python APIs for data processing, "
                        "automated testing and analytics.")
                lines.append(line)
                page.insert_text((34, 40+i*14), line, fontsize=10)
        doc.save(pdf)
    expected = "\n".join(lines)
    pop, status, _ = gate.independent(pdf)
    assert status == "PASS" and gate.normalize(pop) == gate.normalize(expected)
    print("python", sys.version.split()[0], "pymupdf", pymupdf.VersionBind,
          "normalized chars", len(gate.normalize(expected)), "poppler", status)
    measure("fidelity", lambda: gate.fidelity(expected, pop))
    measure("one-edit", lambda: gate.fidelity(expected, pop.replace("Python", "Jython", 1)))
    measure("many-edits", lambda: gate.fidelity(expected, pop.replace("Python", "Jython")))
    measure("same-alphabet", lambda: gate.fidelity(expected, pop.replace("Python", "Pythoo", 1)))
    measure("audit", lambda: audit_pdf.check(pdf, ["Python", "analytics"]))
    measure("validate", lambda: gate.validate(pdf, pdf, expected, expected_terms=["Python"]))
