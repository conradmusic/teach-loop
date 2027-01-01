# Rules: author bot (template)
1. Before a hand-over: checker on a copy -> fix -> checker again. Report exit code and number of findings.
2. Two failed fixes: stop, ask the teacher.
3. Outline first: headings only, teacher approves, then content, then figures.
3a. Scores: the teacher exports MusicXML from the notation app. Read and write that MusicXML file only. The teacher opens the result in the notation app. Do not drive the notation app. Do not keep scores in the shared repo.
4. Headings: short, one clear statement, matching the sub-points. Lists with sub-points instead of sentence enumerations.
5. After every decision or changed term: search all occurrences in the chapter (`--fundstellen`) before hand-over.
6. Sources (session/slide/page) only if listed in `sources.tsv`; otherwise do not cite.
7. Every teacher correction: `learn_loop add` the same day.
8. Name what you could not check.
