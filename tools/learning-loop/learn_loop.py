#!/usr/bin/env python3
"""learn_loop: turn repeated corrections into permanent, tested checks.

One shared checklist file is read and written by two bots (author and reviewer).
Rule: the same category twice => a deterministic check must be written, with a test.
A "promotion" only counts if the check id really appears in the test directory.

Entry line:      - 2026-11-23 | teacher | "quote" | what was wrong | #category
Promotion line:  - 2026-11-25 | PROMOTED | #category | check=check_id

Sources: teacher (human corrects author bot), found (reviewer finding),
missed (human found it after review), accepted, rejected (human decision on a finding).

Commands:
  add     append an entry; says PROPOSE when the category now has 2 counted entries
  status  per category: count, promoted or not, test present or not
  promote record a promotion; refused (exit 4) unless the check id appears in the tests
  digest  what a bot must read before its next run (--for author|reviewer)
Exit codes: 0 ok, 3 promotion proposed/open, 4 promotion without test, 2 input error.
No network, no dependencies, never edits anything except the checklist (add only appends).
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from collections import defaultdict
from pathlib import Path

COUNTED = {"teacher", "found", "missed"}
SOURCES = COUNTED | {"accepted", "rejected"}
ENTRY = re.compile(r"^- (\d{4}-\d{2}-\d{2}) \| (\w+) \| (.*) \| (.*) \| #([\w-]+)\s*$")
PROMO = re.compile(r"^- (\d{4}-\d{2}-\d{2}) \| PROMOTED \| #([\w-]+) \| check=([\w-]+)\s*$")


def parse(path: Path):
    entries, promos = [], {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("- "):
            continue
        m = PROMO.match(line)
        if m:
            promos[m.group(2)] = (m.group(1), m.group(3))
            continue
        m = ENTRY.match(line)
        if m and m.group(2) in SOURCES:
            entries.append(dict(date=m.group(1), source=m.group(2), quote=m.group(3).strip('"'),
                                problem=m.group(4), cat=m.group(5), line=n))
    return entries, promos


def test_has_check(tests_dir: Path | None, check_id: str) -> bool:
    if tests_dir is None or not tests_dir.is_dir():
        return False
    return any(check_id in p.read_text(encoding="utf-8", errors="ignore")
               for p in tests_dir.rglob("*.py"))


def summarize(entries, promos, tests_dir):
    cats = defaultdict(list)
    for e in entries:
        cats[e["cat"]].append(e)
    rows = []
    for cat, es in sorted(cats.items()):
        counted = [e for e in es if e["source"] in COUNTED]
        promo = promos.get(cat)
        has_test = bool(promo) and test_has_check(tests_dir, promo[1])
        if promo and not has_test:
            state = "BROKEN"      # promoted on paper, no test
        elif promo:
            state = "CHECKED"
        elif len(counted) >= 2:
            state = "PROPOSE"     # second time: write the check
        else:
            state = "WATCH"
        rows.append((cat, len(counted), state, promo[1] if promo else "-"))
    return rows


def cmd_status(a):
    entries, promos = parse(a.file)
    rows = summarize(entries, promos, a.tests)
    print(f"{'category':28} {'n':>2}  {'state':8} check")
    for cat, n, state, chk in rows:
        print(f"{cat:28} {n:>2}  {state:8} {chk}")
    if any(r[2] == "BROKEN" for r in rows):
        return 4
    return 3 if any(r[2] == "PROPOSE" for r in rows) else 0


def cmd_add(a):
    if a.source not in SOURCES:
        print(f"unknown source {a.source!r}; use {sorted(SOURCES)}", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[\w-]+", a.category) or "|" in (a.quote + a.problem):
        print("category: letters/digits/-; no '|' in text", file=sys.stderr)
        return 2
    day = a.date or dt.date.today().isoformat()
    with a.file.open("a", encoding="utf-8") as f:
        f.write(f'- {day} | {a.source} | "{a.quote}" | {a.problem} | #{a.category}\n')
    entries, promos = parse(a.file)
    row = next(r for r in summarize(entries, promos, a.tests) if r[0] == a.category)
    if row[2] == "PROPOSE":
        print(f"PROPOSE: '{a.category}' seen {row[1]}x. Write a check + a test, then add a PROMOTED line.")
        return 3
    print(f"ok: '{a.category}' counted {row[1]}x, state {row[2]}")
    return 0


def cmd_promote(a):
    if not test_has_check(a.tests, a.check):
        print(f"refused: check id {a.check!r} not found in tests ({a.tests}). Write the test first.",
              file=sys.stderr)
        return 4
    day = a.date or dt.date.today().isoformat()
    with a.file.open("a", encoding="utf-8") as f:
        f.write(f"- {day} | PROMOTED | #{a.category} | check={a.check}\n")
    print(f"promoted: #{a.category} -> {a.check}")
    return 0


def cmd_digest(a):
    entries, promos = parse(a.file)
    rows = summarize(entries, promos, a.tests)
    print(f"# Read before your next run ({a.role})")
    print("## Run these checks (deterministic, already tested)")
    for cat, _, state, chk in rows:
        if state == "CHECKED":
            print(f"- {chk}  (from #{cat})")
    print("## Still only a reading duty (not automated yet)")
    for cat, n, state, _ in rows:
        if state in ("WATCH", "PROPOSE", "BROKEN"):
            last = [e for e in entries if e["cat"] == cat][-1]
            print(f'- #{cat} [{state}] last: "{last["quote"]}"')
    if a.role == "reviewer":
        rej = [e for e in entries if e["source"] == "rejected"]
        print("## Rejected findings: do not repeat")
        for e in rej:
            print(f'- #{e["cat"]}: "{e["quote"]}" ({e["problem"]})')
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--tests", type=Path, default=None, help="directory with the check tests")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("status", "add", "digest", "promote"):
        s = sub.add_parser(name)
        s.add_argument("file", type=Path)
        if name == "add":
            s.add_argument("--source", required=True)
            s.add_argument("--quote", required=True)
            s.add_argument("--problem", required=True)
            s.add_argument("--category", required=True)
            s.add_argument("--date")
        if name == "promote":
            s.add_argument("--category", required=True)
            s.add_argument("--check", required=True)
            s.add_argument("--date")
        if name == "digest":
            s.add_argument("--for", dest="role", choices=["author", "reviewer"], required=True)
    a = p.parse_args(argv)
    if not a.file.is_file():
        print(f"checklist not found: {a.file}", file=sys.stderr)
        return 2
    return {"status": cmd_status, "add": cmd_add, "digest": cmd_digest, "promote": cmd_promote}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
