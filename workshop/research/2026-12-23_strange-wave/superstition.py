"""superstition.py: which of GHM's rules still know what earned them (from "What the plan never asks", 2026-10-13, no. 3).

"In practice each rule was an event: a scar on a date. A rule whose event is forgotten becomes superstition." The rules
here are the pieces that say no: every guard and every check. Each is in one of three states:

    remembers     its own files name what happened: a date, a measured cost, an incident, a word of Max's
    forgot        its files do not, but the commit that laid it down does; the line is given, to be written back
    superstition  neither does: nobody can say what it is for except what it does

    python -B superstition.py             the forgetful and the superstitious, one line each
    python -B superstition.py --all       every rule and the words that remember
    python -B superstition.py --selftest

It reads words, so a rule kept for a good reason nobody wrote down looks like superstition too: that is the point. Do
not retire a rule for being on this list; ask what earned it. Reads git and files only.
"""
from __future__ import annotations

import re
import sys

from ghosts import ROOT, git

EVENT = re.compile(r"[^.\n;]*(?:\b20\d\d-\d\d-\d\d\b|\bincidents?\b|\bMax(?:'s (?:words|word|ask)| said| asked| decided|, 20)|\bonce (?:cost|lost|did)\b|"
                   r"\b(?:lost|cost|wasted|burned|broke|leaked|deleted|slipped)\b(?= (?:a|an|the|\d|us|two|three|every|its))|"
                   r"\$\d|\b\d+ of \d+\b|\bin \d[\d,]* (?:sessions|transcripts|runs|calls)\b)[^.\n;]*")


def event(text: str) -> str:
    """The first clause that names something that happened, or ""."""
    hit = EVENT.search(text)
    return " ".join(hit.group(0).split())[:160] if hit else ""


def laid(paths: list[str]) -> dict[str, tuple[str, str]]:
    """{piece: (commit, message)} of the first commit that added its install.py, wherever it lived then."""
    out: dict[str, tuple[str, str]] = {}
    raw = git("log", "--reverse", "--no-renames", "--diff-filter=A", "--name-only", "--format=%x00%h%x01%B%x02", "--", "loadout").decode(errors="replace")
    want = {p.split("/")[-1] for p in paths}
    for block in raw.split("\0")[1:]:
        head, files = block.split("\2", 1)
        commit, message = head.split("\1", 1)
        for f in files.split("\n"):
            name = f.split("/")[-2] if f.endswith("/install.py") else ""
            if name in want:
                out.setdefault(name, (commit, re.sub(r"(?m)^(Co-Authored-By|Claude-Session|Signed-off-by):.*$", "", message)))
    return out


def rules() -> list[tuple[str, str, str, str]]:
    """[(state, piece, the words that remember, the commit that laid it)] of every guard and check."""
    homes = sorted(p.parent for d in ("guards", "checks") for p in (ROOT / "loadout" / d).rglob("install.py")
                   if "." in p.parent.name and "evals" not in p.parts and "archived" not in p.parts)
    first = laid([h.relative_to(ROOT).as_posix() for h in homes])
    out = []
    for home in homes:
        own = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted(home.glob("*")) if p.suffix in (".py", ".md", ".txt"))
        commit, message = first.get(home.name, ("", ""))
        said, then = event(own), event(message)
        out.append(("remembers" if said else "forgot" if then else "superstition", home.name, said or then, commit))
    return out


def selftest() -> int:
    assert event("Refuses a push. On 2026-11-14 a session pushed with nobody asking; so.") == "On 2026-11-14 a session pushed with nobody asking"
    assert event("It cost a week.") == "It cost a week" and not event("Refuses a big read. The cost of a read is small.")
    assert not event("Runs in 2 s, told once a day, until Max makes the file.") and event("because Max's words were lost")
    got = {r[1]: r for r in rules()}
    assert len(got) > 50 and all(r[0] in ("remembers", "forgot", "superstition") for r in got.values())
    print("SUPERSTITION OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv and argv != ["--all"]:
        print(__doc__)
        return 2
    rows = rules()
    print(", ".join(f"{sum(r[0] == s for r in rows)} {s}" for s in ("remembers", "forgot", "superstition")) + f" of {len(rows)} rules")
    for state, name, words, commit in sorted(rows):
        if argv or state != "remembers":
            print(f"{state:12} {name:24} {commit:10} {words}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
