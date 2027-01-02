"""hotspots: the files that live branches keep touching at once, where merges jam.

Companion to the merge train: the train orders today's open PRs; this names the files that keep making trains
necessary, so they can be split or owned. A branch is LIVE when it is not merged into the default branch and had a
commit in the last --days (default 14). Per file: how many live branches change it, and its commits in that window.

  python -m deck.companions hotspots [REPO|FOLDER ...] [--days 14] [--top 12] [--fetch] [--json]

Uses the remote-tracking branches git already has (--fetch runs `git fetch --prune` first). Reads only.
"""
import collections
import json
import sys

from deck.companions import _scan


def default_branch(root: str) -> str:
    head = _scan.git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip()
    if head:
        return head
    for b in ("origin/main", "origin/master", "main", "master"):
        if _scan.git(root, "rev-parse", "--verify", "--quiet", b).strip():
            return b
    return ""


def live_branches(root: str, base: str, days: int) -> list:
    out = _scan.git(root, "for-each-ref", "--format=%(refname:short) %(committerdate:unix)",
                    f"--no-merged={base}", "refs/remotes/origin")
    newest = max((int(r.split()[1]) for r in out.splitlines() if len(r.split()) == 2), default=0)
    # "recent" is measured from the newest branch, not the clock, so an old clone still gives an answer
    return [r.split()[0] for r in out.splitlines()
            if len(r.split()) == 2 and r.split()[0] != base and not r.split()[0].endswith("/HEAD")
            and newest - int(r.split()[1]) <= days * 86400]


def scan(root: str, days: int = 14, top: int = 12) -> dict:
    base = default_branch(root)
    if not base:
        return {"base": "", "branches": 0, "files": []}
    branches = live_branches(root, base, days)
    touch = collections.defaultdict(list)
    for b in branches:
        for f in _scan.git(root, "diff", "--name-only", f"{base}...{b}").splitlines():
            touch[f].append(b.split("/", 1)[-1])
    churn = collections.Counter(f for f in _scan.git(root, "log", f"--since={days} days ago", "--format=",
                                                     "--name-only", base).splitlines() if f)
    rows = [{"file": f, "branches": len(bs), "commits": churn.get(f, 0), "who": sorted(bs)[:6]}
            for f, bs in touch.items() if len(bs) > 1]
    rows.sort(key=lambda r: (-r["branches"], -r["commits"], r["file"]))
    return {"base": base, "branches": len(branches), "files": rows[:top]}


def main(argv: list) -> int:
    opt = {k: argv[argv.index(k) + 1] for k in ("--days", "--top") if k in argv}
    names = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in opt)]
    found = _scan.roots(names)
    if "--fetch" in argv:
        for name, root in found.items():
            if not _scan.git(root, "fetch", "--prune", timeout=300) and not _scan.git(root, "remote").strip():
                print(f"{name}: no remote to fetch; using the branches already here")
    every = {n: scan(r, int(opt.get("--days", 14)), int(opt.get("--top", 12))) for n, r in found.items()}
    if "--json" in argv:
        print(json.dumps(every, indent=1))
        return 0
    for name, got in every.items():
        if not got["base"]:
            print(f"{name}: skipped, no default branch found (not a git clone with an origin?)")
            continue
        if not got["files"]:
            print(f"{name}: {got['branches']} live branches off {got['base']}; no file is changed by two of them")
            continue
        print(f"{name}: {got['branches']} live branches off {got['base']}; files two or more of them change:")
        for r in got["files"]:
            print(f"  {r['branches']:3} branches  {r['commits']:3} commits  {r['file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
