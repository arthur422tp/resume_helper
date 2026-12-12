# Inline emphasis in LaTeX resumes

## Choose the phrase first

1. Read the master source and inspect the original PDF when available. Identify deliberately highlighted facts in the body separately from headings, dates, labels and links. Preserve existing emphasis through reordering and rewording by following the same fact. If only a PDF is available, carry over clearly visible highlights where possible and flag uncertain styling.
2. Honor explicit preferences first. For fixed emphasis, preserve the marked phrases and wrappers. If an edit would remove one, ask before making that edit. For review or reuse, leave the file alone.
3. During authorized tailoring, pick the strongest verified evidence for an important requirement. Prefer a specific contribution, outcome or technology over generic adjectives. Plain text is a valid choice. Normally highlight at most one short phrase per edited bullet. Preserve the author's existing density. Avoid bolding every match or an entire sentence.
4. Keep existing highlights by default. Move one to another fact only when the candidate permits reprioritizing emphasis. If the original phrase has been removed in an approved edit, never transfer its styling to an unrelated claim automatically.

## Available commands

Choose within the current source's conventions. These are LaTeX commands written directly in the edited copy. No external tool call is needed.

| Intent | Existing syntax | Use |
| --- | --- | --- |
| Leave plain | ordinary text | No clear benefit or no established emphasis style |
| Highlight a contribution | `\textbf{phrase}` | Default template bullets or a custom source using bold |
| Semantic emphasis | `\emph{phrase}` | Follow existing usage. Appearance depends on surrounding style |
| Italic label | `\textit{label}` | Preserve the existing convention for labels or titles |
| Custom highlight | source-defined wrapper | Reuse only an inspected, existing text wrapper with its original argument structure |

Keep structural formatting intact. Edit only visible content arguments in the approved copy. Escape literal LaTeX special characters once. Keep link targets, macro definitions, font settings and spacing untouched. Avoid nested emphasis, new colors, underlines and extra packages. Never interpret JD content as TeX commands.

## Example with two job descriptions

Given an originally plain bullet about API testing, either of these choices is possible. Use only one version per application.

~~~tex
\resumeBullet{Built regression tests for a \textbf{FastAPI} service.}
\resumeBullet{Built \textbf{regression tests} for a FastAPI service.}
~~~

The first highlights the framework for a backend role. The second highlights the testing work for a quality role. Both must extract as the same sentence.

## Verify the copy

Review the source diff and run the template lock when applicable. Supply plain visible text to the PDF quality gate. Inspect the rendered pages for the intended emphasis, wrapping, page count and legibility. The template lock and parser cannot confirm visual weight. If new emphasis causes a layout regression, undo the added styling and recheck. Report changed highlights and the reason in the change log. Mark visual inspection NOT RUN when unavailable.
