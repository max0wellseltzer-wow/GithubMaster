"""branch_harvester - which files of each unmerged branch already reached main, by blob (backs branch-harvester).

For every branch not merged into MAIN (or the ones named), take the files it added or modified since its merge-base
and compare the branch's blob with main:
  ON_MAIN     the same blob is at main's tip (same path, or another path -> MOVED noted)
  IN_HISTORY  the blob was on main at some point (main had it, then changed or removed it)
  DIFFERS     main's tip has the path with other content, and this content was never on main
  MISSING     main has neither the path nor this content
Deleted-on-branch paths are listed as DELETED (informational). Per branch: HARVESTED when nothing is DIFFERS/MISSING,
else HAS_UNIQUE with the counts. Read-only: git plumbing only, nothing is checked out or written.

    python branch_harvester.py REPO [--main origin/main] [--branch NAME ...] [--remote-only] [--show all|unique]
    python branch_harvester.py --selftest
Exit 0 all harvested, 1 some branch has unique files, 2 bad arguments / git error.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

def git(repo, *args, inp=None) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, input=inp,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[:200]}")
    return r.stdout


def default_main(repo) -> str:
    for ref in ("origin/main", "origin/master", "main", "master"):
        if subprocess.run(["git", "-C", str(repo), "rev-parse", "-q", "--verify", ref + "^{commit}"],
                          capture_output=True).returncode == 0:
            return ref
    raise RuntimeError("no main/master ref found; pass --main")


def unmerged(repo, main, remote_only=False) -> list:
    out = git(repo, "for-each-ref", "--format=%(refname:short)", "--no-merged", main, "refs/heads", "refs/remotes")
    names = [n for n in out.split() if not n.endswith("/HEAD") and n != main and "/" + n != main]
    if remote_only:
        names = [n for n in names if "/" in n and (n.split("/")[0] in git(repo, "remote").split())]
    return sorted(names)


def tree_blobs(repo, ref) -> dict:
    """path -> blob sha for every file at ref."""
    out = git(repo, "ls-tree", "-r", "-z", ref)
    m = {}
    for rec in out.split("\0"):
        if not rec:
            continue
        meta, path = rec.split("\t", 1)
        parts = meta.split()
        if parts[1] == "blob":
            m[path] = parts[2]
    return m


def history_blobs(repo, ref) -> set:
    return {ln.split()[0] for ln in git(repo, "rev-list", "--objects", ref).splitlines() if ln.strip()}


def harvest(repo, main=None, branches=None, remote_only=False) -> dict:
    main = main or default_main(repo)
    branches = branches or unmerged(repo, main, remote_only)
    tip = tree_blobs(repo, main)
    by_blob = {}
    for p, b in tip.items():
        by_blob.setdefault(b, p)
    hist = history_blobs(repo, main)
    report = []
    for br in branches:
        try:
            base = git(repo, "merge-base", main, br).strip()
        except RuntimeError:                       # unrelated history (orphan branch): every file counts
            base = EMPTY_TREE
        changed = git(repo, "diff", "--name-status", "-z", "--no-renames", base, br).split("\0")
        btree = tree_blobs(repo, br)
        rows = []
        it = iter([c for c in changed if c])
        for status in it:
            path = next(it)
            if status.startswith("D"):
                rows.append({"path": path, "state": "DELETED", "note": "deleted on branch"})
                continue
            blob = btree.get(path)
            if blob is None:
                continue
            if tip.get(path) == blob:
                st, note = "ON_MAIN", ""
            elif blob in by_blob:
                st, note = "ON_MAIN", f"MOVED to {by_blob[blob]}"
            elif blob in hist:
                st, note = "IN_HISTORY", "main had this content once"
            elif path in tip:
                st, note = "DIFFERS", "main tip has other content"
            else:
                st, note = "MISSING", "not on main"
            rows.append({"path": path, "state": st, "note": note, "blob": blob[:10]})
        unique = sum(r["state"] in ("DIFFERS", "MISSING") for r in rows)
        report.append({"branch": br, "verdict": "HAS_UNIQUE" if unique else "HARVESTED", "unique": unique,
                       "rows": rows})
    return {"main": main, "branches": report}


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    args = list(argv)
    opts = {"--branch": []}
    try:
        for flag in ("--main", "--show"):
            if flag in args:
                i = args.index(flag)
                opts[flag] = args[i + 1]
                del args[i:i + 2]
        while "--branch" in args:
            i = args.index("--branch")
            opts["--branch"].append(args[i + 1])
            del args[i:i + 2]
    except IndexError:
        print("REFUSED: a flag is missing its value", file=sys.stderr)
        return 2
    remote_only = "--remote-only" in args
    args = [a for a in args if a != "--remote-only"]
    if len(args) != 1 or not Path(args[0]).is_dir() or any(a.startswith("--") for a in args):
        print(__doc__)
        return 2
    show = opts.get("--show", "unique")
    try:
        r = harvest(args[0], opts.get("--main"), opts["--branch"] or None, remote_only)
    except RuntimeError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(f"main = {r['main']}; {len(r['branches'])} unmerged branch(es)")
    for b in r["branches"]:
        counts = {}
        for row in b["rows"]:
            counts[row["state"]] = counts.get(row["state"], 0) + 1
        print(f"{b['verdict']:<10} {b['branch']}  " + "  ".join(f"{k} {v}" for k, v in sorted(counts.items())))
        for row in b["rows"]:
            if show == "all" or row["state"] in ("DIFFERS", "MISSING"):
                print(f"    {row['state']:<10} {row['path']}  {row['note']}")
    n = sum(b["verdict"] == "HAS_UNIQUE" for b in r["branches"])
    print(f"{len(r['branches']) - n} HARVESTED, {n} HAS_UNIQUE")
    return 1 if n else 0


def _selftest() -> bool:
    ok = {}
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.invalid")
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "r"
        repo.mkdir()

        def g(*a):
            subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, env=env)

        def put(name, text):
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_bytes(text.encode())
        g("init", "-q", "-b", "main")
        g("config", "core.autocrlf", "false")
        put("a.txt", "a1\n")
        put("b.txt", "b1\n")
        g("add", ".")
        g("commit", "-qm", "base")
        # landed: a change also made on main
        g("checkout", "-qb", "landed")
        put("a.txt", "a2\n")
        g("commit", "-qam", "a2")
        # unique: new file + modified file
        g("checkout", "-q", "main")
        g("checkout", "-qb", "unique")
        put("new.txt", "brand new\n")
        put("b.txt", "b-branch\n")
        g("add", ".")
        g("commit", "-qm", "u")
        # old: content main once had, then overwrote
        g("checkout", "-q", "main")
        g("checkout", "-qb", "old")
        put("c.txt", "c1\n")
        g("add", ".")
        g("commit", "-qm", "c1")
        g("checkout", "-q", "main")
        put("a.txt", "a2\n")
        put("c.txt", "c1\n")
        g("add", ".")
        g("commit", "-qm", "main takes a2 and c1")
        put("c.txt", "c2\n")
        put("moved.txt", "brand moved\n")
        g("add", ".")
        g("commit", "-qm", "main moves on")
        g("checkout", "-qb", "mover", "HEAD~2")
        put("sub/moved_here.txt", "brand moved\n")
        g("rm", "-q", "b.txt")
        g("add", ".")
        g("commit", "-qm", "m")
        g("checkout", "-q", "--orphan", "lone")
        g("rm", "-rqf", ".")
        put("lone.txt", "a2\n")
        g("add", ".")
        g("commit", "-qm", "orphan")
        g("checkout", "-q", "main")
        g("branch", "done", "HEAD~1")              # already merged: must not be listed
        r = harvest(repo, "main")
        by = {b["branch"]: b for b in r["branches"]}
        st = {b: {row["path"]: row["state"] for row in by[b]["rows"]} for b in by}
        ok["all five unmerged branches are found"] = set(by) == {"landed", "unique", "old", "mover", "lone"}
        ok["an orphan branch (no merge-base) is compared file by file"] = st["lone"].get("lone.txt") == "ON_MAIN"
        ok["a change main also made is ON_MAIN and the branch HARVESTED"] = (
            st["landed"].get("a.txt") == "ON_MAIN" and by["landed"]["verdict"] == "HARVESTED")
        ok["a new file is MISSING"] = st["unique"].get("new.txt") == "MISSING"
        ok["a modified file with fresh content DIFFERS"] = st["unique"].get("b.txt") == "DIFFERS"
        ok["HAS_UNIQUE counts DIFFERS + MISSING"] = by["unique"]["verdict"] == "HAS_UNIQUE" and by["unique"]["unique"] == 2
        ok["content main once had is IN_HISTORY"] = st["old"].get("c.txt") == "IN_HISTORY"
        mv = [row for row in by["mover"]["rows"] if row["path"] == "sub/moved_here.txt"]
        ok["the same blob at another path is ON_MAIN (MOVED)"] = bool(mv) and mv[0]["state"] == "ON_MAIN" and "moved.txt" in mv[0]["note"]
        ok["a deletion on the branch is DELETED, not unique"] = st["mover"].get("b.txt") == "DELETED" and by["mover"]["verdict"] == "HARVESTED"
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            rc1 = main([str(repo), "--main", "main"])
            rc0 = main([str(repo), "--main", "main", "--branch", "landed"])
        ok["exit 1 with a unique branch, 0 when the named branch is harvested"] = rc1 == 1 and rc0 == 0
        with contextlib.redirect_stderr(io.StringIO()):
            ok["a bad main ref is refused (2)"] = main([str(repo), "--main", "nosuch"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
