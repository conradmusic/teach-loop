# Shared checklist

In the live system this is one Markdown file both bots read and write. The real file contains the teacher's corrections and is not published. What follows is the pattern, plus the fixed checks that already exist in `oo-formatcheck`.

## Why it exists

The teacher asked both bots to pass information to each other and to keep refining the review questions. They do that through this file, not through a back-and-forth chat.

## Entry format

```text
- YYYY-MM-DD | source | verbatim quote | what was wrong
```

Sources used in practice:

- teacher correction to the author bot
- reviewer finding
- missed by review (the teacher still found it afterward)
- review accepted, or review rejected, with the teacher's reason

Rules:

- The reviewer reads the whole file before every run and does not repeat a rejected finding.
- The author bot records the teacher's decisions here, promptly, so the reviewer sees them next time without another message.
- The same kind of issue twice: propose a fixed check in `oo-formatcheck` (report only, never rewrite). New profile rules only after approval.
- What a script cannot judge stays a reading duty: whether points and sub-points belong together in meaning, whether text and a figure duplicate the same claim, and similar subject-matter questions.

## Fixed checks already in oo-formatcheck

These grew out of repeated live findings. They are generic format rules, not course content.

| Check id | What it reports |
| --- | --- |
| `buchstaben_prefix` | A line starts with a stray `a)` / `b)` even though the outliner already numbers |
| `lose_klammer` | A line starts with `)` |
| `stil_praefix` | The same letter-prefix comes from the level or line style in the OmniOutliner XML |
| `satz_aufzaehlung` | A list is written as one sentence (`a) b) c)`, `1. 2. 3.`, "first, second, third") |
| `satz_semikolon` | A semicolon series that should be a list |
| `gleiche_bloecke` | Sibling blocks that share a long first word do not share the same level structure |
| `beispiel_reihenfolge` | In an example block, the expected order is figure, then audio, then measure lines; siblings should use the same levels and the same measure notation |
| `ueberschrift_satz` | A heading is a full explaining sentence instead of a short statement |
| `satz_vor_liste` | A sentence sits as a sibling of a list and looks unconnected |

Always run the checker on the section being edited, not on the whole legacy document.

## Illustrative entries (synthetic)

These lines show the shape. They are not from the live checklist.

```text
- 2026-11-25 | teacher correction | "similar examples should share a similar format" | Two example blocks in the same section used a different child order. Propose: compare sibling blocks in the checker.
- 2026-11-25 | reviewer finding | "the script said no a)/b), but the level style still numbers automatically" | The checker had looked at a text export only. Propose: also read numbering attributes in the original XML.
- 2026-12-04 | review rejected (teacher) | finding about a heading tone | Teacher: the heading is a task prompt on purpose; do not flag this pattern again.
```
