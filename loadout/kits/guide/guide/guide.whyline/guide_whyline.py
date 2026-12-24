"""Says why some lines of a file exist: each commit that last wrote them, its date, author and subject.

    python -S -B .claude/hooks/guide_whyline.py <file> <first>[-<last>] [repo]
    python guide_whyline.py --selftest

`git log --follow` answers for a whole file; this answers for lines. Reads `git blame --porcelain -L`. One row per commit,
newest first: the lines it wrote, short sha, date, author, subject. Lines not committed yet are named as such.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NONE = "0" * 40


def whyline(top: Path, name: str, span: str) -> str:
    first, _, last = span.partition("-")
    if not first.isdigit() or (last and not last.isdigit()):
        return f"Lines must be a number or two (12 or 12-30), not {span!r}."
    out = kit.git(top, "blame", "--porcelain", "-L", f"{first},{last or first}", "--", name)
    if not out.strip():
        return f"{name} {span}: git blame found nothing (not tracked, past the end, or the path is wrong)."
    commits, order, sha = {}, [], ""
    for line in out.splitlines():
        head = line.split(" ")
        if len(head[0]) == 40 and len(head) >= 3 and head[2].isdigit():
            sha = head[0]
            commits.setdefault(sha, {"lines": []})["lines"].append(int(head[2]))
            order += [sha] * (sha not in order)
        elif line.startswith("author ") and sha:
            commits[sha]["who"] = line[7:]
        elif line.startswith("author-time ") and sha:
            commits[sha]["when"] = int(line[12:])
        elif line.startswith("summary ") and sha:
            commits[sha]["what"] = line[8:]
    rows = []
    for sha in sorted(order, key=lambda s: -commits[s].get("when", 0)):
        c, nums = commits[sha], commits[sha]["lines"]
        where = f"{min(nums)}" if len(nums) == 1 else f"{min(nums)}-{max(nums)} ({len(nums)} lines)"
        if sha == NONE:
            rows.append(f"line {where}: not committed yet")
            continue
        day = time.strftime("%Y-%m-%d", time.gmtime(c.get("when", 0)))
        rows.append(f"line {where}: {sha[:7]} {day} {c.get('who', '?')}: {c.get('what', '')}")
    return "\n".join(rows)


def selftest() -> int:
    top, bad = kit.sandbox(), []
    (top / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    kit.git(top, "add", "a.txt")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add a", given={"GIT_AUTHOR_DATE": "2020-01-01T00:00:00"})
    (top / "a.txt").write_text("one\nTWO\nthree\n", encoding="utf-8")
    kit.git(top, "commit", "-q", "-a", "--no-verify", "-m", "change two")
    got = whyline(top, "a.txt", "1-3")
    bad += [f"lost a commit: {got}"] * ("add a" not in got or "change two" not in got)
    bad += [f"newest is not first: {got}"] * (got.find("change two") > got.find("add a"))
    bad += ["line ranges wrong"] * ("line 2-3 (2 lines)" not in got)
    bad += ["bad span accepted"] * ("must be a number" not in whyline(top, "a.txt", "x"))
    bad += ["missing file not named"] * ("found nothing" not in whyline(top, "nope.txt", "1"))
    (top / "a.txt").write_text("one\nTWO\nthree\nfour\n", encoding="utf-8")
    bad += ["uncommitted line not named"] * ("not committed yet" not in whyline(top, "a.txt", "4"))
    return kit.report("GUIDE.WHYLINE", bad)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if len(args) < 2:
        sys.exit(__doc__)
    print(whyline(Path(args[2]) if len(args) > 2 else kit.root({}), args[0], args[1]))
