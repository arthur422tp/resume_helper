# PDF checks, proof scope and counterexamples

Scope: public Python paths in the six scripts at a79922f and the changes in this branch.
Assume ordinary immutable input files while reading, trusted TeX, finite geometry,
and a local filesystem supporting atomic hard links. These proofs concern the
stated predicates. Tests over finite domains do not prove all program properties.

## Text matching

Let A be the nonempty normalized expected string and B the normalized extracted
string. Both lengths must be at most 30,000. Splitting with no separator and
joining with the empty string removes exactly the whitespace removed by the
old predicate. Removing soft hyphens first commutes with deleting whitespace
because both operations delete individual characters after NFKC.

* Equality implies both match counts equal len(A). An identical string is its
  own longest common block. Its multiset intersection with itself is unchanged.
* For a single substitution orient both strings so the common suffix is longer,
  reversing both if necessary. Let k be the zero-based mismatch position and
  L the suffix length. Require k < L. Any block of length at least L starting
  before the suffix must start at or before k and end at or after L. It contains
  the substring [k,L). If each such substring is absent from the other string,
  only the aligned suffix can match at length L or more. Reversal preserves
  uniqueness. The remaining common prefix then matches completely. Both the
  ordered and multiset counts equal the string length minus one. Without this
  certificate the normal matcher decides.
* Let D be the characters in B absent from A. For any pair of recursive slices,
  every common contiguous block lies within a maximal run of B outside D.
  If no such run exists the match length is zero. Otherwise let L be the longest
  run length. Every length-L match must be an entire length-L run. The algorithm
  searches all those runs in the A slice, retaining the smallest A index and
  breaking ties by first B occurrence. This is precisely the longest-match rule
  for SequenceMatcher with no junk and autojunk disabled. If the bound cannot
  be attained, the original method decides. Identical pivot blocks imply identical
  left and right subproblems, so induction on total slice length proves equality
  of the resulting block lists. A matcher is created afresh per comparison.
  No general asymptotic improvement is claimed for the fallback.
* Disjoint matched blocks use each occurrence at most once. Thus ordered count
  is bounded above by multiset intersection, itself at most the shorter length.
  All ratios lie in [0,1]. A PASS does not imply exact text. Deleting the space
  in “AI Engineer” is invisible to the score. Changing the last of 100 identical
  characters still passes. Changing the second of 50 identical characters can
  yield recall 0.98 and ordered match 0.96 because of tie breaking.
* The gate checks case-sensitive NFKC text with folded spaces. The audit also
  folds case. Both require Unicode word boundaries except at Han, kana or
  Hangul edges. Thus Python matches 中文Python, Caf misses Café and C++ misses
  C++17. A standalone C at the end of a phrase does not match C++ or C#. This rule does not perform linguistic segmentation.

## Other contracts

* Template lock: one ordered pair of markers partitions the bytes uniquely.
  PASS compares both outer byte strings directly and rejects a denylist of
  editable TeX commands, including font and layout overrides. A digit after a
  denied command still terminates its control word. No hash collision can affect this comparison. A
  change inside can still change the rendered layout. The denylist is not a
  sandbox.
* File creation: an atomic link cannot replace an existing directory entry.
  The old copy operation could follow an existing dangling destination symlink.
  The new copy is completed privately before linking. Explicit Markdown force
  uses replace. No guarantee is made for arbitrary code inside trusted TeX.
* Geometry: a positive rectangle intersection requires positive projection
  overlap on both axes. The new vertical rejection cannot discard a true hit.
  Both intersection and the smaller area are symmetric. Every emitted geometry
  issue is WARN. No issue implies PASS only for these checks. An image-only
  page need not be empty even when text extraction returns nothing. Text traces
  also flag invisible, transparent, tiny and likely white-on-white runs.
* Gate: FAIL takes precedence. Any remaining non-PASS required check yields
  WARN. Missing Poppler therefore cannot give gate PASS. The return literal
  fixes submission_ready to false even when the gate passes. Audit target
  coverage is absent from the issue reduction. The gate compares numeric token multisets for each available extraction
  and rejects known fictional template text. For links it compares label/URI
  counts and rechecks missing labels against joined fragments of the same URI.
  This tolerates reflow and can accept a longer label containing the original
  label. Approved baseline removals are exempt, while explicit requirements
  still apply.
* TeX failure hints come from a fixed vocabulary. Unknown diagnostics return
  a generic message because raw compiler lines can contain personal data.

## Regression map

Run python -m unittest discover -s tests -v. See tests/test_properties.py.

| History | Property or boundary |
| --- | --- |
| c33f239 | Token permutations, deletions, expected vs target coverage, label and URI mismatches, privacy |
| 6f9de42, 7ff9423 | Pagination, CJK, existing output, overlap symmetry, geometry vs inspection |
| 1ebfb53 | Module import and all six heading levels across page counts |
| f317f75, 0dfd279 | Approval, unavailable engines, compilation failure, parser loss, link and gate regressions |
| cf44b83 | Protected bytes vs editable bytes and malformed marker sequences |
| 8ae5a75, d86e2fe | Route and setup instructions, missing engines and failed compilation |
| #13/#14 | CJK/mixed phrase edges, label-to-URI gate checks, concise TeX hints |
| v0.4.0 | default.tex CI smoke, editable denylist, openin_any=p |
| v0.4.1 | CJK wrapping, numeric fidelity, link reflow and approved removals, hidden text, placeholders, TeX diagnostics and nested includes |

The route assertions test written instructions only. They cannot establish how an
external agent chooses a tool or installs packages. CI dependency installation
is an integration prerequisite, not a Python runtime invariant. The map does
not establish completeness for unrecorded defects or external clients.
