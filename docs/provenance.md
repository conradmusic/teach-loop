# Provenance: where each check came from

Every fixed check in `tools/oo-formatcheck` exists because a teacher corrected the author bot
(or a reviewer finding was accepted) more than once. Dates are real (2026); the wording of the
corrections is paraphrased and contains no student, colleague or course data.

| Category | Corrected on | Permanent check | Test |
| --- | --- | --- | --- |
| Letter prefix `a)` left in front of outline points | 16.11., 25.11., 30.11. | `buchstaben_prefix`, `lose_klammer`, `stil_praefix` | `tests/test_grundpruefungen.py` |
| Enumeration written as one sentence instead of a list | 23.11. | `satz_aufzaehlung`, `satz_semikolon` | `tests/test_grundpruefungen.py`, `tests/test_struktur.py` |
| Similar example blocks built differently | 24.11., 25.11., 30.11. | `gleiche_bloecke`, `beispiel_reihenfolge` | `tests/test_grundpruefungen.py`, `tests/test_struktur.py` |
| Heading is a whole sentence | 23.11., 02.12. | `ueberschrift_satz` | `tests/test_struktur.py` |
| Sentence stands unconnected next to a list | 03.12., 04.12. | `satz_vor_liste` | `tests/test_struktur.py` |

Not automated (stays a reading duty for both bots): whether points and sub-points belong together
in substance, whether text and graphic repeat each other, note spelling.

Status: this table is a claim about the author's own workflow. The check code and tests are in
this repo; the dated corrections are the author's private log and are not published.
