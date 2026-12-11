# Third-party dependencies and licensing

Resume Helper original code, skill instructions and assets are distributed under the GNU Affero General Public License, version 3 only (SPDX: AGPL-3.0-only). See [LICENSE](LICENSE). Copyright 2026 Resume Helper contributors.

This repository and the submission archive do not bundle third-party library binaries, wheels, or the Poppler executable. Dependencies are installed separately by users. Their respective license terms remain applicable.

| Dependency | Use | License / upstream |
| --- | --- | --- |
| PyMuPDF / MuPDF | PDF text extraction and link inspection | GNU AGPL v3 or commercial license from Artifex; [PyMuPDF licensing information](https://pymupdf.readthedocs.io/en/latest/about.html), [source](https://github.com/pymupdf/PyMuPDF) |
| Poppler (`pdftotext`) | Optional independent extraction via a subprocess | GNU GPL family; consult the copyright/license files for the installed version; [upstream](https://poppler.freedesktop.org/) |
| Python | Runtime, standard library | [Python Software Foundation License](https://docs.python.org/3/license.html) |

Development CI uses [actions/checkout](https://github.com/actions/checkout) and [actions/setup-python](https://github.com/actions/setup-python), both under MIT at their referenced versions. They are not shipped in the submission ZIP.

If you distribute a modified or combined covered work or provide a modified covered program over a network, comply with applicable AGPL source, notice, and license obligations. A commercial license for PyMuPDF does not by itself change the license of Resume Helper. Do not remove upstream notices or redistribute separately installed dependencies without checking their terms. This notice is not legal advice.

User-provided resumes, job descriptions and audit results are not licensed under AGPL merely because the tool processes them.

## Default resume template

The default LaTeX asset is adapted from [Jake's Resume](https://www.overleaf.com/latex/templates/jakes-resume/syzfjbzwjncs) (Jake Gutierrez, MIT), based on [sb2nov/resume](https://github.com/sb2nov/resume) (Sourabh Bajaj, MIT). Upstream attribution and MIT permission terms are retained in [the template notice](skills/resume-audit/assets/latex/LICENSE-MIT.txt). The upstream format, not personal resume content, is reused. XeLaTeX packages and fonts are installed separately and not bundled.
