# Design principles for a bot pair

Rules this project follows. Each one exists because the opposite went wrong at least once.

1. **One job per bot.** The author bot drafts. The reviewer only reports. Nothing else is added to a profile.
2. **Anti-jobs are written down.** Each profile lists what the bot never does (overwrite originals, delete, send, grade).
3. **Reads / writes / retire-when.** Every profile names what it reads, what it writes, and when it should be switched off.
4. **Short profiles (under 150 words).** Procedures live in rules and skills, not in the profile.
5. **Strike first, then add.** Before a rule is added, look for one that can be removed or merged.
6. **Same correction twice becomes code.** A repeated correction is not a new sentence in a prompt. It becomes a check with a test.
7. **Limits and logs live in the script.** Exit codes, backups and abort conditions are in code, not in the bot's good intentions.
8. **Hand-overs are file paths.** Long text travels as a file; the message is one line.
9. **Two failed attempts: stop and ask.** The report always says what could not be checked.
10. **Three real runs before "done".** A change counts as working after three real runs with a saved trace, not after one demo.
11. **The human approves.** New content is a proposal until accepted; writes into a live document need an explicit go-ahead and make a backup first.
