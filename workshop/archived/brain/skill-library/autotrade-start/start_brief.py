"""Mechanize the file-reading steps of the autotrade-start ritual: the decisions tail and the mailbox triage.

Step 4 of the ritual reads the last 8 decision rows and takes the next number; step 3 puts every mailbox post
marked `NEEDS: Max` at the top of the first message and requires the FROM/TO/TOPIC/NEEDS header on posts. This
module parses those texts so a fresh instance gets them right in seconds: `parse_decisions` finds decision ids
(table rows `| D75 | ...`, headings `## D75 ...` or list items `- D75 ...`), `last_decisions` returns the tail,
`next_decision` gives max+1, and `duplicate_decisions` flags an id used twice (the renumbering accident the
ritual warns about). `needs_max` returns the mailbox posts whose NEEDS line names Max; `header_problems` says
which of FROM/TO/TOPIC/NEEDS a draft post is missing. No paths are hardcoded: pass the repo's own files. The
in-repo `tools/status.py` remains the full briefing; this is the portable part.

Usage:
    python start_brief.py decisions <path/to/DECISIONS.md> [N]
    python start_brief.py mailbox <file with the mailbox comments saved as text>
    python start_brief.py header <draft post file>
    python start_brief.py --selftest
"""
import re
import sys

_DEC_LINE = re.compile(r"^\s*(?:\|\s*|#{1,6}\s*|[-*]\s+)?\**D(\d{1,4})\**\b(.*)$")
HEADER_KEYS = ("FROM", "TO", "TOPIC", "NEEDS")


def parse_decisions(text):
    """Return [(number, line)] for every line that opens with a decision id, in file order."""
    out = []
    for line in text.splitlines():
        m = _DEC_LINE.match(line)
        if m:
            out.append((int(m.group(1)), line.strip()))
    return out


def last_decisions(text, n=8):
    """The n highest-numbered decision rows (the 'last rows' even when the file is not sorted)."""
    rows = sorted(parse_decisions(text), key=lambda r: r[0])
    return rows[-n:] if n > 0 else []


def next_decision(text):
    rows = parse_decisions(text)
    return (max(r[0] for r in rows) + 1) if rows else 1


def duplicate_decisions(text):
    seen, dups = set(), []
    for num, _ in parse_decisions(text):
        if num in seen and num not in dups:
            dups.append(num)
        seen.add(num)
    return dups


def split_posts(text):
    """Split saved mailbox text into posts; a post starts at a line beginning with FROM:."""
    posts, cur = [], []
    for line in text.splitlines():
        if re.match(r"^\s*\**FROM\**\s*:", line, re.I) and cur:
            posts.append("\n".join(cur))
            cur = []
        cur.append(line)
    if cur and any(l.strip() for l in cur):
        posts.append("\n".join(cur))
    return posts


def needs_max(text):
    """Posts whose NEEDS line names Max (these go to the top of the first message)."""
    hits = []
    for post in split_posts(text):
        m = re.search(r"^\s*\**NEEDS\**\s*:(.*)$", post, re.I | re.M)
        if m and re.search(r"\bmax\b", m.group(1), re.I):
            hits.append(post)
    return hits


def header_problems(post):
    """Which of FROM/TO/TOPIC/NEEDS are missing or empty in a post. Empty list = header is complete."""
    missing = []
    for key in HEADER_KEYS:
        # [ \t]* keeps the match on the key's own line: with \s* an empty "TO: " swallowed the newline and read the
        # next line ("TOPIC: x") as its value (the 2026-10-24 survey saw that empty TO pass as OK).
        m = re.search(r"^[ \t]*\**" + key + r"\**[ \t]*:[ \t]*(\S.*)?$", post, re.M)
        if not m or not (m.group(1) or "").strip():
            missing.append(key)
    return missing


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    dec = "\n".join(["# Decisions", "| id | what |", "|---|---|"] +
                    ["| D%d | rule %d |" % (i, i) for i in range(60, 76)] + ["## D76 heading form", "- D77 list form",
                     "not a D78 row"])
    check([r[0] for r in parse_decisions(dec)][-3:] == [75, 76, 77], "table, heading and list rows parsed; prose mention ignored")
    check([r[0] for r in last_decisions(dec, 8)] == list(range(70, 78)), "last 8 decisions are D70..D77")
    check(next_decision(dec) == 78 and next_decision("") == 1, "next decision number is max+1 (1 for empty)")
    check(duplicate_decisions(dec) == [] and duplicate_decisions(dec + "\n| D75 | clash |") == [75],
          "duplicate decision id is CAUGHT when planted")

    mail = ("FROM: cloud-a\nTO: pc\nTOPIC: C4 done\nNEEDS: nothing\nbody\n"
            "FROM: pc\nTO: all\nTOPIC: keys\nNEEDS: Max - approve spend\nbody2\n"
            "FROM: cloud-b\nTO: pc\nTOPIC: maximum drawdown\nNEEDS: pc\n")
    nm = needs_max(mail)
    check(len(split_posts(mail)) == 3 and len(nm) == 1 and "approve spend" in nm[0],
          "only the post whose NEEDS names Max is surfaced ('maximum' in TOPIC does not count)")
    check(header_problems("FROM: pc\nTO: all\nTOPIC: x\nNEEDS: none") == [] and
          header_problems("FROM: pc\nTOPIC: x\nNEEDS:") == ["TO", "NEEDS"], "header check names missing and empty keys")
    check(header_problems("FROM: pc\nTO: \nTOPIC: C4 done\nNEEDS: nothing\nbody") == ["TO"] and
          header_problems("FROM: pc\nTO:\n\nTOPIC: x\nNEEDS: none") == ["TO"],
          "survey 2026-10-24: an empty TO line followed by more header lines is flagged (regex stays on its line)")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    cmd, rest = argv[0], argv[1:]
    if not rest:
        print(__doc__)
        return 2
    with open(rest[0], encoding="utf-8", errors="replace") as f:
        text = f.read()
    if cmd == "decisions":
        n = int(rest[1]) if len(rest) > 1 else 8
        for num, line in last_decisions(text, n):
            print(line)
        print("next decision: D%d" % next_decision(text))
        d = duplicate_decisions(text)
        if d:
            print("DUPLICATE ids: " + ", ".join("D%d" % x for x in d))
            return 1
        return 0
    if cmd == "mailbox":
        posts = needs_max(text)
        print("%d post(s) NEED Max" % len(posts))
        for p in posts:
            print("---\n" + p)
        return 0
    if cmd == "header":
        miss = header_problems(text)
        print("header OK" if not miss else "missing: " + ", ".join(miss))
        return 0 if not miss else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
