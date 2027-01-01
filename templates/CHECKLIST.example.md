# Shared checklist (synthetic example, invented data)

Format: `- DATE | SOURCE | "QUOTE" | WHAT WAS WRONG | #category`
Sources: teacher, found, missed, accepted, rejected. Only teacher/found/missed count towards promotion.
A promotion line is valid only if the check id appears in the tests: use `learn_loop promote`.
The same category twice is the signal to write that check. One shared file; both bots read it.

- 2026-03-02 | teacher | "Lists, not sentences, please." | Enumeration written as one sentence | #enum-in-sentence
- 2026-03-04 | found | "Heading in unit 3 is a full sentence" | Heading is a full sentence | #heading-sentence
- 2026-03-09 | found | "a) b) c) before each point" | Letter prefix duplicates the outline numbering | #letter-prefix
- 2026-03-11 | teacher | "There is still an a) in front of it." | Letter prefix again, this time from the level style | #letter-prefix
- 2026-03-11 | PROMOTED | #letter-prefix | check=buchstaben_prefix
- 2026-03-12 | rejected | "Suggest merging units 2 and 3" | Teacher keeps them apart on purpose (different audiences) | #structure-merge
- 2026-03-18 | teacher | "Heading is a whole sentence again." | Heading as sentence, second time | #heading-sentence
