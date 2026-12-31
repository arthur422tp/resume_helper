# Generated PDF quality gate

Use this after any rendering toolchain, not only LaTeX. It supplements the audit and cannot prove ATS acceptance.

Run from the installed skill directory:

~~~bash
python scripts/validate_generated_pdf.py tailored.pdf --baseline baseline.pdf --expected-text intended-visible-text.txt --expected-term "AI Engineer" --expected-term "2021-2024" --expected-link "Portfolio=https://example.com/profile"
~~~

Choose the baseline by route:

- CUSTOM_LATEX or CUSTOM_OTHER: use the approved master PDF. Rebuild the unchanged
  source copy first and check that it reproduces the approved content, links and layout.
- DEFAULT_LATEX from a PDF-only master: compile the template filled with the unchanged
  master content, with all fictional sample content and URLs replaced. Compare it once
  with the master for content and links. Disclose font or page-layout warnings as changes
  in layout and inspect the rendered pages. After the candidate approves the layout,
  use this candidate-populated PDF as the baseline for tailored versions. Layout approval
  never waives parser, content or link failures.

Pass repeated `--allow-removed-link URI` only for baseline links whose removal the candidate
approved. Explicitly required links still apply. The gate reports the count of approved
removals without exposing their targets.

The expected text must be the complete intended visible content in reading order, prepared independently of the generated PDF. Do not use raw LaTeX, the JD, or text extracted from the generated output as the reference. Include visible labels, bullets and page text. The gate rejects form-feed page separators
in the reference, including those emitted by default by Poppler. The reference still
needs independent preparation even if it has no form feeds.

Use `--check-baseline-numbers` to report extra numeric tokens compared with the
baseline in `advisories.numbers_vs_baseline`. The advisory does not affect the
gate verdict or exit code. It counts tokens, including formatting changes such as
`10,000` to `10000`, without exposing the values. Review the changed text against
candidate evidence, especially when a number is new or appears in a different context.

Pass repeated `--expected-term` for candidate-approved critical phrases, dates, metrics, titles, employer names and other important facts that must remain literally visible. These are verified resume facts, never missing JD keywords or unverified target vocabulary. Use `--expected-link 'Label=URI'` for a specific association or `--expected-link 'URI'` for presence alone. For URL labels or labels containing `=`, prefer two separate arguments, e.g. `--expected-link-pair "example.com/profile" "https://example.com/profile"`. The first argument is the exact text visible on the page. The second is the link target. Both the audit and the gate accept this form. Quote URLs containing query parameters. The gate checks baseline label and URI pairs automatically, including repeated occurrences, so you can omit them when listing expected links. All link checks run offline.

The gate checks normalized character recall/precision (98% heuristic), ordered matching, required phrases, exact counts of numeric tokens and percentages, fictional template text, independent Poppler extraction, baseline and expected label-to-URI hyperlink associations, page dimensions/count/rotation, font names and extractable embedded font programs, and geometry, including warnings for likely hidden text. Numeric tokens are compared as a multiset, so swapping their positions can evade the numeric check. Use required phrases for important nonnumeric content and for numbers that must appear in context. Whitespace and compatibility ligatures are normalized for character checks; exact phrases and the ordinary audit still matter. This is not a font-style, Unicode mapping, or visual equivalence proof. Reordered text and layout can create warnings; inspect manually. Missing Poppler is NOT RUN, not a pass. Parser failures, severe text loss and missing or mismatched required links block handoff; resolve all material warnings or use the original PDF. Do not waive a parser failure merely because the PDF looks correct.

After a passing preflight, render and inspect every page, verify font/spacing/layout and compare against the original, review semantic regressions and evidence, and get user approval. The script always reports submission_ready=false because it cannot perform these steps. A WARN or NOT RUN output is a draft, not a submission-ready artifact. The CLI exits 0 on PASS, 1 on WARN/FAIL, 2 on execution failure.

Do not expose personal text or URLs in shared logs. Do not upload a candidate PDF to an external converter without authorization.
