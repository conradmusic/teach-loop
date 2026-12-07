# Run 1: polyphonic accompaniment techniques (harmony course outline)

DRAFT. Anonymised. Not yet reviewed by the author. Nothing here is published.

**Input:** one real OmniOutliner file from a harmony course (about 5,400 rows, 98 MB with embedded media), a copy; the original was not touched.
**Command:** `python3 -m oo_formatcheck <copy>.ooutline --abschnitt "<section title>" --json` (v0.2, commit f90f540)
**Run time:** 0.3 s. **Exit code:** 1 (hints found).

## Scope

The section is about writing independent counter-voices to a melody. The block under the matched heading has 89 rows, 33 of them with an automatic style label.

The loose section matcher also matched a second block (a heading further down containing a similar word form). That added 14 hints from 42 more rows. Counts below are for the intended block only (re-run with `--abschnitt-id`: 38 hints).

## Hints by check (intended block)

| Check | Hints |
| --- | --- |
| stil_praefix | 33 (29 × "a)" on level-4 rows, 4 × "1)" on level-2 headings) |
| gleiche_bloecke | 4 |
| satz_aufzaehlung | 1 |
| ueberschrift_satz | 0 (2 more in the stray block) |
| **Total** | **38** |

## Examples (shortened)

- stil_praefix, level 4: a short rule row under a "rules of thumb" block shows the automatic label "a)".
- gleiche_bloecke: "rule-of-thumb 3" has two child rows, the reference block has three.
- satz_aufzaehlung: one rule sentence lists four conditions ("each alone, each with another, all together, with and without chords").

## False-alarm assessment (author's checker, my reading, not yet confirmed by the course author)

- 29 × "a)": justified under the house rule; every sibling carries the same automatic label.
- 4 × "1)" on level-2 headings: false positive. The author confirmed that numbered level-2 headings are intended.
- gleiche_bloecke: 1 of 4 is real (one block has an extra nested row). 3 of 4 differ only in how many child sentences there are, which is content, not format. Probably false alarms. The message says "differs in outline levels", which is misleading for these.
- satz_aufzaehlung: borderline. Four short conditions in one rule sentence; splitting would hurt readability.
- Local model (gemma4:31b, 9 hints sampled): rated all 9 "justified". Its reasoning on the block comparison was wrong, so this adds little.

## What v1.0 learns

1. Report which blocks the section filter matched; prefer exact heading match, recommend `--abschnitt-id` in the template.
2. Compare child counts separately from nesting levels, or word the message correctly.
3. Make level-2 numbering configurable.
