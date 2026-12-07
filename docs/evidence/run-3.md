# Run 3: fourth-species counterpoint (suspensions) in a harmony course outline

DRAFT. Anonymised. Not yet reviewed by the author. Nothing here is published.

**Input:** same real harmony-course outline as run 1 (a copy; original untouched).
**Command:** `python3 -m oo_formatcheck <copy>.ooutline --abschnitt "<section title>" --json` (v0.2, commit f90f540)
**Run time:** 0.3 s. **Exit code:** 1.

## Scope

A short section on tied notes and the rules for the fourth species. One matched block, 26 rows, 14 of them with an automatic style label.

## Hints by check

| Check | Hints |
| --- | --- |
| stil_praefix | 14 (10 × "a)" on level-4 rows, 4 × "1)" on level-2 headings) |
| ueberschrift_satz | 1 |
| **Total** | **15** |

## Examples (shortened)

- stil_praefix, level 2: a heading shows the automatic number "1)".
- ueberschrift_satz, level 3: a 19-word row that opens a list of rules ("... then the following applies").

## False-alarm assessment (my reading, not yet confirmed by the author)

- 10 × "a)": justified.
- 4 × "1)" on level-2 headings: false positive. The author confirmed that numbered level-2 headings are intended.
- ueberschrift_satz: justified; the row is a lead-in sentence and should be a short heading.
- Local model (gemma4:31b, 6 hints sampled): all "justified".

## What v1.0 learns

1. The same patterns recur across sections: automatic labels dominate (91 % of all hints over the three runs), and `--abschnitt` matching can pull in extra blocks.
2. A local model agreed with every hint (20 of 20) and is not a reliable check on precision. v1.0 should ship a small hand-labelled sample instead of claiming a false-alarm rate.
3. One hint text contains a project-specific date remark ("Correction 2 Dec ..."). A copyable template must not carry that.
