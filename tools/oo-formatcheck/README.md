# oo-formatcheck

A small, **read-only** checker for course outlines. It looks through OmniOutliner documents (and a few related formats) and prints review hints. It never changes the file and never "fixes" anything on its own.

The source of the checker is in this folder (`oo_formatcheck/`). Python 3.11 or newer, standard library only. Real course files stay off this repository; the examples here are synthetic. A longer walk-through of the learning loop is in `examples/synthetic-run/`.

## Invocation

```bash
python3 -m oo_formatcheck path/to/file.ooutline
python3 -m oo_formatcheck path/to/outline.md
python3 -m oo_formatcheck path/to/file.ooutline --abschnitt "Introduction"
python3 -m oo_formatcheck path/to/copy.xml --abschnitt-id LINE_ID
python3 -m oo_formatcheck path/to/file.ooutline --json
python3 -m oo_formatcheck path/to/file.ooutline --fundstellen TERM [TERM ...]
```

`--abschnitt` limits the run to one heading and its children (a fragment of the title is enough; case does not matter). The report lists every block the filter matched, because a loose fragment can match more than one heading. `--abschnitt-id` selects a line by its OmniOutliner id and is the safer choice for one known block. Use one of these on the section just edited, otherwise the checker will also report older, unrelated issues. The text report ends with a summary that groups repeated hints by check.

## Term search

`--fundstellen` searches instead of scoring format. It looks through line text, notes, and figure captions or attachment names. Matching is case-insensitive and uses a word-start rule, so a stem can hit a longer form, while a short inner fragment does not. Each hit names the term, the source, the level, the path, the line id, and a short context. The file is not changed.

## Formats

| Format | How it is recognized |
| --- | --- |
| `.ooutline` | Zip archive with `contents.xml` |
| `contents.xml` | OmniOutliner XML |
| OPML | XML, root `opml` |
| Indented text | UTF-8, tabs or a consistent run of spaces per level |
| Markdown (`.md`) | Extension. `#` / `##` / `###` are heading levels; `-`, `*`, and `1.` lists follow the indent |

Checks run on the outline-column text. Other columns and notes are used to find a section. Level-2 headings are always listed so the section is visible; they are not hints and do not affect the exit code.

## Checks

See the table in [`checklist/README.md`](../../checklist/README.md). In short: stray letter prefixes (including those that come from a level style in the XML), lists written as a sentence or a semicolon row, sibling example blocks that should share a structure, the figure-then-audio-then-measure order inside an example, headings that are really explaining sentences, and a sentence left as a sibling of a list.

The script does **not** decide whether bullets belong together in meaning. That stays a human read for both bots.

## Exit codes

| Code | Format check | Term search |
| --- | --- | --- |
| 0 | No hints | No hits |
| 1 | At least one hint | At least one hit |
| 2 | Bad input | Bad input |

## Example

`examples/sample-outline.txt` is synthetic. It is written so a current checker would report a letter prefix and a list stuffed into one sentence. It is not an extract from a live course.


## Tests

```bash
cd tools/oo-formatcheck
python3 -m unittest discover -s tests
```

The tests use constructed outlines only. A full loop (checker, checklist status, refused then accepted promotion) is `bash examples/synthetic-run/run.sh` from the repository root.
