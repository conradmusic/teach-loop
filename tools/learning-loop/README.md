# learning-loop

Turns repeated corrections into permanent, tested checks. One checklist file, two bots, one rule:
**the same category twice means a check with a test must be written.**

```bash
python3 learn_loop.py --tests ../oo-formatcheck/tests add  CHECKLIST.md --source teacher \
   --quote "Heading is a whole sentence again." --problem "Heading as sentence" --category heading-sentence
python3 learn_loop.py --tests ../oo-formatcheck/tests status  CHECKLIST.md        # exit 3 = write a check
python3 learn_loop.py --tests ../oo-formatcheck/tests promote CHECKLIST.md --category heading-sentence --check ueberschrift_satz
python3 learn_loop.py --tests ../oo-formatcheck/tests digest  CHECKLIST.md --for reviewer
```

| Exit | Meaning |
| --- | --- |
| 0 | ok |
| 2 | input error |
| 3 | a promotion is proposed (category seen twice, no check yet) |
| 4 | a promotion is claimed but the check id is not in the tests (or `promote` refused) |

A promotion is only accepted when the check id appears in the test directory. Entries from
`accepted` and `rejected` decisions never count towards promotion; rejected findings are listed
for the reviewer so they are not repeated. Standard library only; `python3 -m unittest discover -s tests`.
