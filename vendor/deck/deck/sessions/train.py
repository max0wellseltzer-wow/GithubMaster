"""Merge train: which branches will conflict, found by git alone (no checkout, no worktree), and an order that lands.

Today's lesson: PRs were merged one after another by hand and collided: routing PR 8 had to be rebuilt as PR 11 after
PR 9 landed, wave 3 was re-filed as PR 50, and every merge waited on a person to read "conflict-free?" off GitHub.
`git merge-tree --write-tree` (git 2.38+) does a real three-way merge in memory and says clean or which files
conflict. Feeding each clean result to the next car (as a commit object no ref points at) simulates landing the
whole train in order, exactly as main would see it:

    deck train [BRANCH...] [--base origin/main] [--dir D]     default: open PR heads (gh), else origin/* ahead of base
Prints the cars that land clean in order, then each branch that would conflict, with the car and files it hits.
Writes nothing but loose git objects (garbage-collected); moves no ref and touches no working tree.
"""
import os
import re
import subprocess


def git(d: str, *args) -> tuple:
    p = subprocess.run(["git", "-C", d, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout


def files_changed(d: str, base: str, ref: str) -> list:
    return [f for f in git(d, "diff", "--name-only", f"{base}...{ref}")[1].split("\n") if f]


def merge(d: str, ours: str, theirs: str) -> tuple:
    """(tree or "", conflicted files). merge-tree exits 0 clean, 1 on conflicts."""
    code, out = git(d, "merge-tree", "--write-tree", "--name-only", "--no-messages", ours, theirs)
    lines = out.split("\n")
    if code == 0:
        return lines[0].strip(), []
    if code == 1:
        files = []
        for ln in lines[1:]:
            if ln.strip() and ln.strip() not in files:
                files.append(ln.strip())
        return "", files
    raise RuntimeError(f"git merge-tree failed ({code}): needs git 2.38+; {out[:200]}")


def land(d: str, onto: str, ref: str, tree: str) -> str:
    """A merge commit object for `tree` (parents onto and ref): the next car merges onto it. No ref points at it."""
    return git(d, "commit-tree", tree, "-p", onto, "-p", ref, "-m", f"train: {ref}")[1].strip()


def plan(d: str, base: str, refs: list) -> dict:
    """{cars: [(ref, files)], blocked: [(ref, against, files)], pairs: {(a, b): files}}. Smallest change first, so
    the branches that touch least land before the big ones that will need a rebase anyway."""
    sizes = {r: files_changed(d, base, r) for r in refs}
    order = sorted(refs, key=lambda r: (len(sizes[r]), r))
    head, cars, blocked, who = base, [], [], {}
    for r in order:
        tree, bad = merge(d, head, r)
        if tree:
            head = land(d, head, r, tree)
            cars.append((r, sizes[r]))
            for f in sizes[r]:
                who.setdefault(f, r)
        else:
            against = sorted({who.get(f, base) for f in bad})
            blocked.append((r, against, bad))
    pairs = {}
    for i, a in enumerate(order):
        for b in order[i + 1:]:
            if set(sizes[a]) & set(sizes[b]):  # disjoint files cannot conflict: skip the merge
                _, bad = merge(d, a, b)
                if bad:
                    pairs[(a, b)] = bad
    return {"cars": cars, "blocked": blocked, "pairs": pairs, "base": base}


def default_refs(d: str, base: str) -> list:
    """Open PR heads (gh api, fetched as refs/train/pr-N), else origin/* branches with commits not in base."""
    _, url = git(d, "remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/]+/[^/.]+)", url or "")
    if m:
        try:
            p = subprocess.run(["gh", "api", f"repos/{m.group(1)}/pulls?state=open&per_page=100",
                                "--jq", '.[] | "\\(.number) \\(.head.sha)"'], capture_output=True, text=True,
                               encoding="utf-8", timeout=30, stdin=subprocess.DEVNULL)
            rows = [ln.split() for ln in p.stdout.split("\n") if ln.strip()] if p.returncode == 0 else []
        except (OSError, subprocess.SubprocessError):
            rows = []
        refs = []
        for n, sha in rows:
            if git(d, "cat-file", "-e", sha)[0]:
                git(d, "fetch", "-q", "origin", f"pull/{n}/head")
            if git(d, "cat-file", "-e", sha)[0] == 0:
                git(d, "update-ref", f"refs/train/pr-{n}", sha)
                refs.append(f"refs/train/pr-{n}")
        if refs:
            return refs
    out = git(d, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin")[1].split("\n")
    return [r for r in out if r and not r.endswith("/HEAD") and r != base
            and git(d, "rev-list", "--count", f"{base}..{r}")[1].strip() not in ("", "0")]


def show(p: dict) -> str:
    rows = [f"train onto {p['base']}: {len(p['cars'])} land clean in this order, {len(p['blocked'])} need a rebase"]
    for i, (r, fs) in enumerate(p["cars"], 1):
        rows.append(f"  {i}. {r} ({len(fs)} files)")
    for r, against, fs in p["blocked"]:
        rows.append(f"  rebase {r}: conflicts after {', '.join(against)} in {', '.join(fs[:5])}"
                    + (f" (+{len(fs) - 5})" if len(fs) > 5 else ""))
    if p["pairs"]:
        rows.append("pairs that conflict whatever the order:")
        rows += [f"  {a} x {b}: {', '.join(fs[:4])}" for (a, b), fs in p["pairs"].items()]
    return "\n".join(rows)


def main(a: list) -> int:
    from deck.base.args import flag
    d = flag(a, "--dir", os.getcwd())
    base = flag(a, "--base", "")
    if not base:
        base = "origin/main" if git(d, "rev-parse", "--verify", "--quiet", "origin/main")[0] == 0 else "main"
    refs = a or default_refs(d, base)
    if not refs:
        print(f"train: no branches ahead of {base}")
        return 0
    p = plan(d, base, refs)
    print(show(p))
    return 1 if p["blocked"] else 0
