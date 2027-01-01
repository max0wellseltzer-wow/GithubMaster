"""The repos Deck works across: deck itself, every git repo next to it, and any folder named in config "repos".

graph, vault, mods and recall all walk this one list, so a repo added once (a clone next to deck, or
`"repos": ["D:/work/x"]` in DECK_HOME/config.json) is seen by all four.
"""
import os

from deck.base import store

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # the deck repo


def all_repos() -> dict:
    """name -> folder. A sibling counts when it is a git checkout or already has a code graph."""
    out = {os.path.basename(ROOT): ROOT}
    parent = os.path.dirname(ROOT)
    try:
        names = sorted(os.listdir(parent))
    except OSError:
        names = []
    for n in names:
        p = os.path.join(parent, n)
        if p != ROOT and (os.path.isdir(os.path.join(p, ".git")) or os.path.isdir(os.path.join(p, "graphify-out"))):
            out[n] = p
    for p in store.config().get("repos", []):
        p = os.path.abspath(os.path.expanduser(p))
        if os.path.isdir(p):
            out[os.path.basename(p.rstrip("/\\"))] = p
    return out


def pick(name: str) -> dict:
    """One repo by name (any case), or all of them for an empty name."""
    every = all_repos()
    if not name:
        return every
    got = {k: v for k, v in every.items() if k.lower() == name.lower()}
    if not got:
        raise KeyError(f"no repo {name}; known: {', '.join(every)}")
    return got


def _git(root: str, *a) -> str:
    import subprocess
    try:
        r = subprocess.run(["git", "-C", root, *a], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def health(stale_days: int = 30) -> list:
    """One row per repo, from local git only (no fetch, no network): branch, uncommitted files, commits ahead and
    behind its upstream as last fetched, days since the last commit, and local branches with no commit in
    stale_days. `deck repos` prints it."""
    import time
    out = []
    for name, root in sorted(all_repos().items()):
        if not os.path.isdir(os.path.join(root, ".git")):
            continue
        ab = _git(root, "rev-list", "--left-right", "--count", "@{upstream}...HEAD").split()
        last = _git(root, "log", "-1", "--format=%ct")
        stale = []
        for ln in _git(root, "for-each-ref", "--format=%(committerdate:unix) %(refname:short)", "refs/heads").splitlines():
            ts, _, br = ln.partition(" ")
            if ts.isdigit() and time.time() - int(ts) > stale_days * 86400:
                stale.append(br)
        out.append({"repo": name, "branch": _git(root, "branch", "--show-current") or "(detached)",
                    "dirty": len([x for x in _git(root, "status", "--porcelain").splitlines() if x]),
                    "behind": int(ab[0]) if len(ab) == 2 else None, "ahead": int(ab[1]) if len(ab) == 2 else None,
                    "days": round((time.time() - int(last)) / 86400, 1) if last.isdigit() else None,
                    "stale_branches": stale})
    return out


def health_text(rows: list) -> str:
    out = []
    for r in rows:
        sync = "no upstream" if r["ahead"] is None else f"+{r['ahead']}/-{r['behind']}"
        out.append(f"{r['repo']:18} {r['branch'][:28]:28} {sync:12} {r['dirty']:>3} dirty  "
                   f"{'-' if r['days'] is None else str(r['days']) + 'd'} since commit"
                   + (f"  stale: {', '.join(r['stale_branches'][:4])}" if r["stale_branches"] else ""))
    return "\n".join(out) or "no repos found (siblings of deck, or config \"repos\")"
