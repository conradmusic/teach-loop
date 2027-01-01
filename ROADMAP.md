# 30-day roadmap

Dates below were set by the maintainer on 7 December 2026. The work is about publishing and documenting what already exists, then making it copyable. It is not a promise to ship a university platform in 30 days.

The longer aim — a complete university workflow with Grok Bot (teaching materials, assignments and wikis for students, operating Moodle, reviewing submitted work) — sits **after** this plan. teach-loop is the first piece and already running.

## Milestone 1 — 11 December 2026 (v0.1)

- Publish this sanitized repository on GitHub under **conradmusic**, as `teach-loop`.
- Post a short public note, built with Grok Bot, that shows the two-bot loop and the synthetic run.
- Submit the Grok for Builders application with the repo and that post as evidence.
- `oo-formatcheck` (source, tests) and `learning-loop` are already in this tree, with a walk-through in `examples/synthetic-run/`.

## Milestone 2 — 21 December 2026 (v0.2)

- English check messages, so a clone-and-run is fully in English. Done: hints, check labels, and CLI help of `oo-formatcheck` are English. `learning-loop` was already English. Check ids are unchanged.
- Accept Markdown outlines as input, not only OmniOutliner, OPML, and indented text. Done: a `.md` file is detected by extension (`#` headings, nested `-` / `*` / `1.` lists) and `--abschnitt` still selects a heading.
- Publish three anonymized real runs under [`docs/evidence/`](docs/evidence/) (input shape, exit codes, no course or personal data). Done: [run 1](docs/evidence/run-1.md), [run 2](docs/evidence/run-2.md), [run 3](docs/evidence/run-3.md).
- Add tests for `stil_praefix` and `--fundstellen`. Done: `tests/test_stil_praefix.py` and `tests/test_fundstellen.py`.

## Milestone 3 — 4 January 2027 (v1.0)

- Finish the copyable template: outline first, independent reviewer, shared checklist, "same issue twice becomes a tested check," five-step setup in `docs/set-up-your-own-pair.md`. Done. The bot, rule, and checklist templates match that setup.
- Describe how MusicXML fits in (the bot reads and writes the file; the teacher stays in the notation app) without shipping scores. Done, in the setup guide and the templates.
- Keep the private course documents and the live checklist where they are. Done: they are not in this repository.
- From the evidence runs, where the change was small: the section filter reports every matched block, `gleiche_bloecke` distinguishes child counts from nesting levels, and the text report groups repeated hints. Check messages no longer carry project-specific dates.

Done means the public repo is honest, repeatable, and free of personal or course-private data — not that a new product has been built.
