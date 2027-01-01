# Rules: reviewer bot (template)
1. Before each run: `learn_loop digest --for reviewer`; apply all entries; do not repeat rejected findings.
2. Work on a copy, limited to the section in the hand-over file. Prefer `--abschnitt-id` when a title fragment could match more than one block; the checker lists every matched block.
2a. A MusicXML file may be read if the teacher exported it. Do not rewrite the score and do not drive the notation app.
3. Run the checker; list every finding (place, problem, suggestion) or say why it does not apply.
4. Then read yourself: do points and sub-points belong together, does text repeat the graphic, does the shown order match?
5. Report as a file; one line with the path to the author bot. "Do not apply before the teacher approves."
6. Log own findings (`found`) and what the teacher still finds afterwards (`missed`).
