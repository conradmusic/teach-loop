# teach-loop

Two [Grok Bots](https://grok.com) review course and teacher-training materials. Every correction the teacher gives twice becomes a **tested script check**, so the same mistake is not repeated.

Built and run with Grok Bot. Proof post: [x.com/RalfConrad/status/2129809178457788922](https://x.com/RalfConrad/status/2129809178457788922) Maintainer: [conradmusic](https://github.com/conradmusic).

This is not a demo. A music teacher in Germany uses the loop on lesson outlines (OmniOutliner, plus MusicXML the teacher exports from a notation app). Real course text, student data, private paths, and the live checklist stay off GitHub.

## Run it

```bash
git clone https://github.com/conradmusic/teach-loop.git
cd teach-loop
bash examples/synthetic-run/run.sh
# then:  cd tools/oo-formatcheck && python3 -m unittest discover -s tests
#        cd tools/learning-loop  && python3 -m unittest discover -s tests
```

The walk-through uses invented data only. It shows the checker reporting a letter prefix and a sentence-heading on indented text and on a Markdown outline (`examples/synthetic-run/module.md`), the shared checklist asking for a permanent check (exit 3), and `learn_loop promote` refusing a check that has no test (exit 4) and accepting one that does.

## Why this exists

I head the music department at a private adult-education school in Germany (1,087 enrolled students; about 150 in music in 2026). teach-loop is the first step toward running the department's workflow through Grok Bot (materials, assignments, wikis, Moodle, reviewing work) and, if that test succeeds, the whole school.

## The idea

The author bot drafts with the teacher and, after an explicit go-ahead, writes approved changes (with a backup). The reviewer bot only reports findings. Both share one checklist. The same kind of issue twice is not another sentence in a prompt: `learn_loop` requires a named check and a test, and it will not record the promotion until the test is there.

```mermaid
flowchart TD
  Teacher[Teacher] -->|assigns a step, approves the last one| Author[Author bot]
  Author -->|self-check, then a path-only handoff| Reviewer[Reviewer bot]
  Reviewer -->|findings file: do not apply yet| Teacher
  Teacher -->|accept or reject each finding| Author
  Author -->|approved edits only, with backup| Doc[Course outline]
  Author --> List[Shared checklist]
  Reviewer --> List
  List -->|same issue twice: check plus test| Script[oo-formatcheck]
```

Approval sits on every irreversible step. New material is a proposal until the teacher accepts it. Neither bot sends, grades, or publishes anything. What a script cannot judge — whether a heading and its bullets belong together, whether text and a figure say the same thing twice, subject-matter accuracy — stays a reading duty.

Where each of the current checks came from: [`docs/provenance.md`](docs/provenance.md). Copy the pair: [`docs/set-up-your-own-pair.md`](docs/set-up-your-own-pair.md). Design rules: [`docs/design-principles.md`](docs/design-principles.md).

## Tools

| Tool | Role |
| --- | --- |
| [`oo-formatcheck`](tools/oo-formatcheck/README.md) | Read-only linter for OmniOutliner, OPML, indented text, or Markdown. Hints and CLI help are English; check ids are unchanged. Source and tests are in this repo. Exit 0 / 1 / 2. |
| [`learning-loop`](tools/learning-loop/README.md) | Turns a repeated correction into a permanent check; refuses a promotion with no test. |
| [`oo-schreiben`](tools/oo-schreiben/README.md) | Public contract only: applies an approved JSON change list to an open outline, backup first, abort if old text does not match. The live tool stays on the teacher's machine. |
| Citation check | Public contract only: a source (session, slide, page) is named only if it is in a local index. The live index is private. |

## 30-day plan and longer aim

Dates the maintainer has set:

- **11 December 2026** — public repo, synthetic run, tests and CI (v0.1).
- **21 December 2026** — English check messages, Markdown input, and three anonymized real runs are in this tree ([`docs/evidence/`](docs/evidence/)) (v0.2).
- **4 January 2027** — teach-loop as a copyable template, five-step setup (v1.0). Done: [`docs/set-up-your-own-pair.md`](docs/set-up-your-own-pair.md) and [`CHANGELOG.md`](CHANGELOG.md). Details in [`ROADMAP.md`](ROADMAP.md).

The longer aim is a complete university workflow built with Grok Bot: developing teaching materials, creating assignments and wikis for students, operating Moodle, and reviewing submitted work. **teach-loop is the first piece and already in use.** The later steps are planned, not shipped; this repository does not operate a learning platform or grade students.

## Honest limits

Check messages and CLI help are in English. Check ids are unchanged, so older checklists still match. `stil_praefix` and `--fundstellen` have their own tests. The public examples use indented text and Markdown, not a live `.ooutline` file. Three anonymized real runs are in [`docs/evidence/`](docs/evidence/). One teacher uses the live system.

No metrics are claimed beyond that. Nearby jobs (term planning, the learning platform, filing) belong to other single-job bots; see [`context/bot-team.md`](context/bot-team.md).

## Layout

| Path | Contents |
| --- | --- |
| [`bots/`](bots/README.md) | The two bots: one job, what they may and may not do |
| [`templates/`](templates/bot-author.profile.md) | Copyable bot profiles, checklist, and rules |
| [`rules/`](rules/review-teaching-materials.md) | Working rules and the handoff template |
| [`checklist/`](checklist/README.md) | Shared checklist pattern and the fixed checks |
| [`skills/`](skills/build-outline/SKILL.md) | Outline first; curriculum only on an explicit start |
| [`tools/`](tools/oo-formatcheck/README.md) | Format checker, learning loop, write and citation contracts |
| [`examples/synthetic-run/`](examples/synthetic-run/run.sh) | Reproducible walk-through with invented data |
| [`docs/`](docs/provenance.md) | Provenance, setup, design principles, anonymized runs |
| [`CHANGELOG.md`](CHANGELOG.md) | What v1.0 changed |
| [`ROADMAP.md`](ROADMAP.md) | 30-day plan with dates |

## Kurz auf Deutsch

Zwei Grok-Bots prüfen Unterrichts- und Fortbildungsmaterial: einer entwickelt mit der Lehrkraft und schreibt erst nach Freigabe ins Dokument (mit Sicherung), der andere gegenliest nur und ändert nichts. Dieselbe Korrektur zweimal wird zur festen, getesteten Prüfung im Skript. Der erste Baustein eines geplanten Uni-Ablaufs (Material, Aufgaben, Wiki, Moodle, Korrektur); diese späteren Schritte sind nicht Teil dieses Repos. Echte Kursinhalte und Personendaten liegen nicht hier.

## License

MIT. See [LICENSE](LICENSE).
