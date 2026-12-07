# Run 2: short-form period and sentence structure (harmony course outline)

DRAFT. Anonymised. Not yet reviewed by the author. Nothing here is published.

**Input:** same real harmony-course outline as run 1 (a copy; original untouched).
**Command:** `python3 -m oo_formatcheck <copy>.ooutline --abschnitt "<section title>" --json` (v0.2, commit f90f540)
**Run time:** 0.3 s. **Exit code:** 1.

## Scope

The section is about writing short intros and interludes with period and sentence forms. One matched block, 111 rows, 28 of them with an automatic style label.

## Hints by check

| Check | Hints |
| --- | --- |
| stil_praefix | 28 (all "a)" on level-4 rows) |
| ueberschrift_satz | 1 |
| **Total** | **29** |

## Examples (shortened)

- stil_praefix, level 4: a row in a list of formal features shows the automatic label "a)".
- ueberschrift_satz, level 3: a 15-word heading that is a teaching maxim ("repeat the idea so it stays in the ear ...").

## False-alarm assessment (my reading, not yet confirmed by the author)

- 28 × "a)": justified under the house rule. All 28 hints are exactly the rows that carry a style label, so this check is purely mechanical here.
- ueberschrift_satz: technically correct (long heading), but it is a deliberate maxim. Low value, possible false alarm.
- Local model (gemma4:31b, 5 hints sampled): all "justified". It mostly restated the rule.

## What v1.0 learns

1. 97 % of hints are one repeated check. A grouped view ("28 rows with label 'a)' under 10 parents") would be easier to act on than a flat list.
2. Let authors mark a heading as an intended maxim or quote.
