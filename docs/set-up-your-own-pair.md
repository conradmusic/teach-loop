# Set up your own pair in 5 steps

The template is the loop itself: outline first, an independent reviewer, one shared checklist, and the same issue twice becomes a tested check. Course files, scores, and the live checklist stay on the teacher's machine.

1. Clone this repo and run `bash examples/synthetic-run/run.sh` to see the loop with invented data. The checker prints English hints, lists every block a `--abschnitt` filter matched, and groups repeated hints in the summary. Prefer `--abschnitt-id` when a title fragment could match more than one heading.
2. Create two Grok Bots. Paste `templates/bot-author.profile.md` into one and `templates/bot-reviewer.profile.md` into the other. Put your own course folder name where the profile says "course files". The author builds the outline first (headings only, then content, then figures) and waits for approval at each step. The reviewer is independent: findings only, and nothing is applied before the teacher approves.
3. Copy `templates/CHECKLIST.example.md` to `checklist/CHECKLIST.md` and delete the example lines. Keep the format line. Both bots read and write this one file. The reviewer reads it before every run and does not repeat a rejected finding.
4. Give both bots `tools/oo-formatcheck` and `tools/learning-loop` (they need Python 3.11, nothing else). Scores stay in the notation app: the teacher exports MusicXML, the bot reads and writes that MusicXML file, and the teacher opens the result in the notation app. The bot does not drive the notation app. This repository ships no scores.
5. After every teacher correction, the author bot runs `learn_loop add`. When `learn_loop status` exits with 3, the same issue has appeared twice: write the check and its test, then `learn_loop promote`. A promotion is refused until the check id appears in the tests.

Start with your own materials as copies. Never give a bot your only original. Keep private course documents and the live checklist where they are.
