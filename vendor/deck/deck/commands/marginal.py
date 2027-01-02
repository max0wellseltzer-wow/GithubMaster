"""deck marginal: is adding to Deck getting cheaper? Lines, shared-file edits and merge conflicts per new command, by PR.

Read from git history, first-parent on the branch (one row per merged PR or direct commit). A row counts the
commands that came in (every dispatch name in cli.py, every COMMANDS key, every plug-in file) and what it took:
lines added, files touched, edits to the shared HUBS, and the files a merge into it conflicted on (re-run with
`git merge-tree`, git 2.38+). The verdict compares the older half of the rows with the newer half. Rows are kept in
DECK_HOME/marginal.json by commit, so a second run reads only new commits.
"""
import os
import re
import subprocess

from deck.base import args, store
from deck.run import runner

USAGE = "[--json] [--ref REF] [--rows N]"
JOB = "fix"
EXAMPLES = [(["--json"], '"verdict"'), (["--rows", "3"], "hub edits per command")]

# The files every feature used to touch: a feature that edits one waits on, or conflicts with, every other feature.
HUBS = ("deck/base/cli.py", "deck/base/extras.py", "deck/interfaces/mcp.py", "deck/base/jobs.py", "deck/work/crossbred.py", "README.md")
_CMD = re.compile(r'''cmd ==\s*"([a-z0-9-]+)"|if cmd in \(([^)]*)\)''')
_KEY = re.compile(r'''"([a-z0-9][a-z0-9-]*)":\s*[A-Za-z_]''')
_BLOCK = re.compile(r"COMMANDS\s*(?:=|\.update\()\s*\{(.*?)\}", re.S)


def _git(*a) -> str:
    p = subprocess.run(["git", "-C", runner.ROOT, *a], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return p.stdout if p.returncode == 0 else ""


def commands_at(rev: str) -> set:
    names = set()
    for m in _CMD.finditer(_git("show", f"{rev}:deck/base/cli.py")):
        names |= {m.group(1)} if m.group(1) else set(re.findall(r'"([a-z0-9-]+)"', m.group(2)))
    for f in _git("grep", "-l", "COMMANDS", rev, "--", "deck/*.py").split():
        for blk in _BLOCK.findall(_git("show", f)):
            names |= set(_KEY.findall(blk))
    for f in _git("ls-tree", "--name-only", f"{rev}:deck/commands").split():
        if f.endswith(".py") and not f.startswith("_"):
            names.add(f[:-3].replace("_", "-"))
    return names


def _conflicts(parent: str, rev: str) -> list:
    """Files that conflicted in any merge the row brought in (a PR branch's own merges of main count: that is where
    a PR pays for its conflicts), each merge re-run by `git merge-tree`."""
    files = []
    for m in _git("rev-list", "--merges", f"{parent}..{rev}").split():
        parents = _git("rev-list", "--parents", "-n", "1", m).split()[1:3]
        p = subprocess.run(["git", "-C", runner.ROOT, "merge-tree", "--write-tree", "--name-only", *parents],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 1:  # 0 clean; anything else: this git cannot say (older than 2.38)
            continue
        for line in p.stdout.splitlines()[1:]:
            if not line.strip():
                break
            files.append(line.strip())
    return files


def row(rev: str, parent: str) -> dict:
    add, files, hub, hub_add = 0, 0, 0, 0
    for line in _git("diff", "--numstat", parent, rev).splitlines():
        p = line.split("\t")
        if len(p) < 3 or p[0] == "-":
            continue
        files += 1
        add += int(p[0])
        if p[2] in HUBS:
            hub += 1
            hub_add += int(p[0])
    return {"rev": rev[:9], "date": _git("show", "-s", "--format=%cs", rev).strip(), "commands": len(commands_at(rev)),
            "added": add, "files": files, "hub_files": hub, "hub_lines": hub_add, "conflicts": _conflicts(parent, rev)}


def history(ref: str = "HEAD") -> list:
    revs = _git("rev-list", "--reverse", "--first-parent", ref).split()
    cache_p = store.path("marginal.json")
    cache = store._read_json(cache_p, {})
    cache = cache if isinstance(cache, dict) else {}
    out, prev = [], None
    for i, rev in enumerate(revs):
        r = cache.get(rev) or (row(rev, revs[i - 1]) if i else None)
        if r is None:  # the first commit: no parent to diff against, nothing to compare
            prev = {"commands": len(commands_at(rev))}
            continue
        cache[rev] = r
        out.append({**r, "new": r["commands"] - prev["commands"]})
        prev = r
    if out:
        store._write_json(cache_p, cache, pretty=False)
    return out


def summary(rows: list) -> dict:
    def part(rs):
        new = sum(max(r["new"], 0) for r in rs)
        return {"rows": len(rs), "new_commands": new, "lines_per_command": round(sum(r["added"] for r in rs) / new, 1)
                if new else None, "hub_edits_per_command": round(sum(r["hub_files"] for r in rs) / new, 2) if new else None,
                "hub_lines_per_command": round(sum(r["hub_lines"] for r in rs) / new, 1) if new else None,
                "merges_conflicted": sum(1 for r in rs if r["conflicts"]),
                "conflicted_files": sum(len(r["conflicts"]) for r in rs)}
    half = len(rows) // 2
    old, new = part(rows[:half]), part(rows[half:])
    hot: dict = {}
    for r in rows:
        for f in r["conflicts"]:
            hot[f] = hot.get(f, 0) + 1
    a, b = old["hub_edits_per_command"], new["hub_edits_per_command"]
    verdict = ("not enough history" if a is None or b is None else
               "cheaper: each new command touches fewer shared files than before" if b < a else
               "costlier: each new command touches more shared files than before" if b > a else "flat")
    return {"older": old, "newer": new, "verdict": verdict,
            "conflict_hotspots": sorted(hot.items(), key=lambda kv: -kv[1])[:8]}


def run(a: list, as_json: bool) -> int:
    ref = args.flag(a, "--ref", "HEAD")
    n = int(args.flag(a, "--rows", "12"))
    if not _git("rev-parse", "--git-dir").strip():
        print(f"deck marginal: {runner.ROOT} is not a git checkout; nothing to measure")
        return 2
    rows = history(ref)
    s = summary(rows)
    if as_json:
        args.out_json({**s, "rows": rows[-n:] if n else rows})
        return 0
    print(f"{'rev':9} {'date':10} {'cmds':>5} {'new':>4} {'lines':>6} {'files':>5} {'hubs':>4}  conflicted on")
    for r in rows[-n:] if n else rows:
        print(f"{r['rev']:9} {r['date']:10} {r['commands']:>5} {r['new']:>4} {r['added']:>6} {r['files']:>5} "
              f"{r['hub_files']:>4}  {', '.join(os.path.basename(f) for f in r['conflicts'])}")
    for k in ("older", "newer"):
        h = s[k]
        print(f"{k} half: {h['rows']} rows, {h['new_commands']} new commands, {h['lines_per_command']} lines and "
              f"{h['hub_edits_per_command']} hub edits per command, {h['merges_conflicted']} rows with merge conflicts")
    print("conflict hotspots: " + (", ".join(f"{f} {n}" for f, n in s["conflict_hotspots"]) or "none"))
    print("verdict: " + s["verdict"])
    return 0
