#!/usr/bin/env bash
# Reproducible walk-through with synthetic data only. No network, no API keys.
# Run from the repo root:  bash examples/synthetic-run/run.sh
set -u
root="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$root"
work="$(mktemp -d)"; cp templates/CHECKLIST.example.md "$work/CHECKLIST.md"
echo "== 1. Author bot hands over a module; the checker runs on the copy =="
( cd tools/oo-formatcheck && python3 -m oo_formatcheck ../../examples/synthetic-run/module.txt ); echo "exit code: $?"
LL="python3 tools/learning-loop/learn_loop.py --tests tools/oo-formatcheck/tests"
echo; echo "== 2. Status of the shared checklist: heading-sentence was corrected twice =="
$LL status "$work/CHECKLIST.md"; echo "exit code: $? (3 = a check should be written)"
echo; echo "== 3. Promotion is refused while no test exists for the check =="
$LL promote "$work/CHECKLIST.md" --category heading-sentence --check no_such_check --date 2026-03-19; echo "exit code: $?"
echo; echo "== 4. With the real check and its test, the promotion is recorded =="
$LL promote "$work/CHECKLIST.md" --category heading-sentence --check ueberschrift_satz --date 2026-03-19; echo "exit code: $?"
echo; echo "== 5. What the reviewer must read before its next run =="
$LL digest "$work/CHECKLIST.md" --for reviewer
echo; echo "== 6. The same findings on an invented Markdown outline =="
( cd tools/oo-formatcheck && python3 -m oo_formatcheck ../../examples/synthetic-run/module.md ); echo "exit code: $?"
