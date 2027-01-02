"""claims: status lines in handoffs and notes that state a fact about the world, how old each is, and whether it
carries the command that proves it.

Companion to facts with a half-life: those check claims written from now on; this finds the old ones already
sitting in handoffs, CONTEXT files and notes, so they can be re-checked or given a proof before they are repeated.

  python -m deck.companions claims [REPO|FOLDER ...] [--older DAYS] [--json]

A claim is a line saying CI/tests/a build/a check is green, red, failing, passing or blocked; something is blocked
by or waiting on something; a PR is open, merged or closed; something is down, broken or fixed. It has a PROOF when
the same line holds a `backticked command`. Age is from git blame (the day the line was last written).
Lines younger than --older (default 3) days are left out.
"""
import json
import re
import sys
import time

from deck.companions import _scan

CLAIM = re.compile(
    r"\b(?:CI|tests?|build|checks?|pipeline|deploy)\b[^.\n]{0,30}\b(?:green|red|fail|failing|fails|failed|pass|passing|passes|passed|blocked|broken)\b"
    r"|\bblocked (?:by|on)\b|\bwaiting (?:on|for)\b"
    r"|\bPR\s*#?\d+\b[^.\n]{0,20}\b(?:open|merged|closed|pending|stuck)\b"
    r"|\b(?:is|are) (?:down|broken|fixed|live|deployed)\b", re.I)
PROOF = re.compile(r"`[^`]*\b(?:gh|git|python|deck|pytest|curl|npm|cargo|make|forge|ghm)\b[^`]*`")
NOTE = re.compile(r"(?:^|/)(?:[^/]*handoff[^/]*|CONTEXT|STATUS|NOTES?|TODO|NEXT|HANDOFF)[^/]*\.md$|/handoffs?/", re.I)


def blame_ages(root: str, rel: str) -> dict:
    """line number -> unix time the line was last written; {} when git cannot blame it (untracked, no git)."""
    out, ages, line = _scan.git(root, "blame", "--line-porcelain", "--", rel), {}, 0
    for row in out.splitlines():
        head = row.split(" ")
        if len(head) >= 3 and len(head[0]) == 40 and head[1].isdigit() and head[2].isdigit():
            line = int(head[2])
        elif row.startswith("author-time "):
            ages[line] = int(row.split()[1])
    return ages


def scan(root: str, older_days: float = 3, now: float = 0) -> list:
    now, rows = now or time.time(), []
    for rel in _scan.files(root, (".md", ".txt")):
        if not NOTE.search("/" + rel) or "template" in rel.lower():  # a template's "Waiting on:" is a blank form
            continue
        hits = [(n, ln) for n, ln in enumerate(_scan.read(root, rel).splitlines(), 1) if CLAIM.search(ln)]
        if not hits:
            continue
        ages = blame_ages(root, rel)
        for n, ln in hits:
            days = (now - ages[n]) / 86400 if n in ages else None
            if days is not None and days < older_days:
                continue
            rows.append({"file": rel, "line": n, "days": None if days is None else round(days, 1),
                         "proof": bool(PROOF.search(ln)), "text": ln.strip()[:110]})
    rows.sort(key=lambda r: (r["proof"], -(r["days"] or 0)))
    return rows


def main(argv: list) -> int:
    older = 3.0
    if "--older" in argv:
        older = float(argv[argv.index("--older") + 1])
    names = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--older")]
    every = {name: scan(root, older) for name, root in _scan.roots(names).items()}
    if "--json" in argv:
        print(json.dumps(every, indent=1))
        return 0
    for name, rows in every.items():
        if rows:
            bare = sum(not r["proof"] for r in rows)
            print(f"{name}: {len(rows)} claims {older:g}+ days old, {bare} with no proof command")
            for r in rows[:30]:
                age = "?" if r["days"] is None else f"{r['days']:g}d"
                print(f"  {'  ' if r['proof'] else '! '}{age:>6} {r['file']}:{r['line']}  {r['text']}")
            if len(rows) > 30:
                print(f"  ... {len(rows) - 30} more (--json for all)")
    print("! = no `command` on the line to re-check it. Re-run the check before repeating the claim.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
