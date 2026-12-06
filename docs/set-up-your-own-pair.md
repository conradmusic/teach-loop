# Set up your own pair in 5 steps

1. Clone this repo and run `bash examples/synthetic-run/run.sh` to see the loop with invented data.
2. Create two Grok Bots. Paste `templates/bot-author.profile.md` into one and `templates/bot-reviewer.profile.md` into the other. Put your own course folder name where the profile says "course files".
3. Copy `templates/CHECKLIST.example.md` to `checklist/CHECKLIST.md` and delete the example lines. Keep the format line.
4. Give both bots `tools/oo-formatcheck` and `tools/learning-loop` (they need Python 3.11, nothing else).
5. After every teacher correction, the author bot runs `learn_loop add`. When `learn_loop status` exits with 3, write the check and its test, then `learn_loop promote`.

Start with your own materials as copies. Never give a bot your only original.
