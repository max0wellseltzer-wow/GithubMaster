"""The quorum's organ: a claim is memory only when two or more sibling branches say it independently.

For each claude/* branch (newest first, capped): shallow-fetch it, take the lines it added to brain/CONTEXT.md and
brain/_lineage.md beyond origin/main, and fingerprint each line by its rare words. A fingerprint shared by two or more
branches is a QUORUM claim, with its witnesses; the rest are LONE. Branches that cannot be fetched are UNREACHED.

Usage: quorum.py [--max 40] [--write] [--selftest]
"""
from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = ("brain/CONTEXT.md", "brain/_lineage.md")
STOP = set("the and for that this with from have has had not our you your can could should would will about into any all than then "
           "them they there here when what which where who how brain line lines file files session sessions 2026".split())


def git(*args: str, timeout: int = 60) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=timeout)
    return r.stdout if r.returncode == 0 else ""


def fingerprint(line: str) -> frozenset:
    words = {w for w in re.findall(r"[a-z][a-z_\-]{5,}", line.lower()) if w not in STOP}
    return frozenset(sorted(words)[:12])


def added_lines(branch: str) -> list[str] | None:
    """Lines the branch added to the two files beyond origin/main; None if the branch could not be fetched."""
    if not git("fetch", "--depth", "1", "origin", branch, timeout=120) and not git("rev-parse", "--verify", f"origin/{branch}"):
        return None
    out = []
    for f in FILES:
        base = git("show", f"origin/main:{f}").splitlines()
        theirs = git("show", f"origin/{branch}:{f}").splitlines()
        known = set(base)
        out += [l.strip() for l in theirs if l.strip() and l not in known and len(l.strip()) > 40]
    return out


def quorum(branches: list[str]) -> tuple[dict, list, list]:
    by_fp: dict = defaultdict(dict)
    unreached = []
    for b in branches:
        lines = added_lines(b)
        if lines is None:
            unreached.append(b)
            continue
        for l in lines:
            fp = fingerprint(l)
            if len(fp) >= 4:
                by_fp[fp].setdefault(b, l)
    # two claims agree when they share at least 5 rare words, so near-identical wordings count as one
    keys = list(by_fp)
    merged: dict = {}
    for k in keys:
        home = next((m for m in merged if len(m & k) >= 5), None)
        if home is None:
            merged[k] = dict(by_fp[k])
        else:
            merged[home].update(by_fp[k])
    quorum_claims = {k: v for k, v in merged.items() if len(v) >= 2}
    lone = [(b, l) for k, v in merged.items() if len(v) == 1 for b, l in v.items()]
    return quorum_claims, lone, unreached


def report(branches, q, lone, unreached) -> str:
    out = [f"# Quorum {dt.date.today()}: {len(q)} claims with 2+ witnesses, {len(lone)} LONE, {len(unreached)} UNREACHED of {len(branches)} branches", "",
           "Quorum is a filter for repetition, not truth: branches that copied each other still count as agreeing.", "", "## QUORUM", ""]
    for k, v in sorted(q.items(), key=lambda kv: -len(kv[1])):
        out.append(f"- **{len(v)} witnesses** ({', '.join(sorted(v))}): {next(iter(v.values()))[:200]}")
    out += ["", "## LONE (one witness; not memory yet)", ""] + [f"- {b}: {l[:160]}" for b, l in lone[:60]]
    if len(lone) > 60:
        out.append(f"- ... {len(lone) - 60} more")
    out += ["", "## UNREACHED", ""] + [f"- {b}" for b in unreached]
    return "\n".join(out) + "\n"


def _selftest() -> bool:
    ok = {}
    a = "- 2026-11-05: brain/_me/global-CLAUDE.md and root-CLAUDE.md are 0 bytes, archived copies in startup_2026-11-03"
    b = "- 2026-11-05: the two 0-byte files global-CLAUDE.md and root-CLAUDE.md have archived copies under startup_2026-11-03"
    c = "- 2026-11-05: connectome.py maps which note names which; coactivation.py reads transcripts for notes opened together"
    ok["near-identical claims share 5+ rare words"] = len(fingerprint(a) & fingerprint(b)) >= 5
    ok["different claims do not"] = len(fingerprint(a) & fingerprint(c)) < 5
    ok["stop words and digits are not fingerprint"] = not (fingerprint(a) & {"2026", "brain", "the"})
    import unittest.mock as um
    with um.patch(__name__ + ".added_lines", side_effect=lambda br: {"x": [a], "y": [b], "z": [c]}.get(br)):
        q, lone, un = quorum(["x", "y", "z", "w"])
        ok["two witnesses make a quorum, one stays LONE, unfetchable is UNREACHED"] = len(q) == 1 and len(lone) == 1 and un == ["w"]
        ok["witnesses are named"] = sorted(next(iter(q.values()))) == ["x", "y"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    cap = int(argv[argv.index("--max") + 1]) if "--max" in argv else 40
    heads = git("ls-remote", "--heads", "origin", "refs/heads/claude/*", timeout=120)
    branches = [l.split("refs/heads/")[1] for l in heads.splitlines() if "refs/heads/" in l]
    branches = branches[-cap:]
    q, lone, un = quorum(branches)
    text = report(branches, q, lone, un)
    if "--write" in argv:
        (HERE / "quorum").mkdir(exist_ok=True)
        (HERE / "quorum" / f"{dt.date.today()}.md").write_text(text, encoding="utf8")
    print("\n".join(text.splitlines()[: 8 + len(q)]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
