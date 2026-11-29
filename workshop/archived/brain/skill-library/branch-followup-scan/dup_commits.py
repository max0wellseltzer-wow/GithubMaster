"""dup_commits - find commits that exist twice under different hashes (rebased or cherry-picked copies) across all
refs, by `git patch-id --stable`, and say which copy is landed and which refs carry only an archive copy
(candidate #69 for branch-followup-scan).

  DUPLICATE     same patch-id, two or more hashes: each hash with its subject and the refs that contain it; with
                --landed REF the copy reachable from REF is marked LANDED and the others ARCHIVE-COPY
  SUBJECT-TWIN  same subject, different patch-id (an amended or re-done commit: read both before calling it landed)
  BRANCH        with --landed: for each other ref, how many of its own commits are archive copies of landed work vs
                genuinely unlanded (so a branch full of copies is not mistaken for open work)

    python dup_commits.py --repo R [--landed origin/master] [--json]
    python dup_commits.py --selftest
Exit 0 nothing found, 1 duplicates or twins listed, 2 git error. Read-only. Stdlib only.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path


class GitError(Exception):
    pass


def _git(repo: Path, *args: str, stdin: bytes | None = None, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True)
    if check and r.returncode != 0:
        raise GitError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def patch_ids(repo: Path, refs: str = "--all") -> dict:
    """{commit: patch_id} for every non-merge commit with a diff."""
    raw = subprocess.run(["git", "-C", str(repo), "log", refs, "--no-merges", "-p", "--format=commit %H"],
                         capture_output=True).stdout
    out = subprocess.run(["git", "-C", str(repo), "patch-id", "--stable"], input=raw, capture_output=True).stdout
    ids = {}
    for line in out.decode("utf-8", "replace").splitlines():
        parts = line.split()
        if len(parts) == 2:
            ids[parts[1]] = parts[0]
    return ids


def subjects(repo: Path) -> dict:
    out = {}
    for line in _git(repo, "log", "--all", "--no-merges", "--format=%H%x00%s").splitlines():
        if "\0" in line:
            h, s = line.split("\0", 1)
            out[h] = s
    return out


def refs_containing(repo: Path, sha: str) -> list:
    return [r for r in _git(repo, "for-each-ref", "--contains", sha, "--format=%(refname:short)",
                            "refs/heads", "refs/remotes", "refs/tags").splitlines() if r and not r.endswith("/HEAD")]


def _reachable(repo: Path, sha: str, ref: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", sha, ref],
                          capture_output=True).returncode == 0


def scan(repo: Path, landed: str | None = None) -> dict:
    ids, subj = patch_ids(repo), subjects(repo)
    by_pid = defaultdict(list)
    for h, p in ids.items():
        by_pid[p].append(h)
    dups = []
    for p, hs in sorted(by_pid.items()):
        if len(hs) > 1:
            copies = []
            for h in sorted(hs):
                c = {"sha": h, "subject": subj.get(h, ""), "refs": refs_containing(repo, h)}
                if landed:
                    c["state"] = "LANDED" if _reachable(repo, h, landed) else "ARCHIVE-COPY"
                copies.append(c)
            dups.append({"patch_id": p, "copies": copies})
    by_subj = defaultdict(set)
    for h, s in subj.items():
        if h in ids:
            by_subj[s].add(ids[h])
    twins = [{"subject": s, "shas": sorted(h for h in ids if subj.get(h) == s)}
             for s, pids in sorted(by_subj.items()) if len(pids) > 1]
    branches = []
    if landed:
        landed_pids = {p for h, p in ids.items() if _reachable(repo, h, landed)}
        for ref in _git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes").splitlines():
            if not ref or ref.endswith("/HEAD") or ref == landed:
                continue
            own = [h for h in _git(repo, "rev-list", "--no-merges", ref, f"^{landed}").split() if h in ids]
            if own:
                copies = sum(ids[h] in landed_pids for h in own)
                branches.append({"ref": ref, "own_commits": len(own), "archive_copies": copies,
                                 "unlanded": len(own) - copies})
    return {"duplicates": dups, "subject_twins": twins, "branches": branches}


def _selftest() -> bool:
    ok = {}
    td = tempfile.mkdtemp()
    try:
        repo = Path(td) / "r"
        repo.mkdir()
        g = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        _git(repo, "init", "-q", "-b", "master")

        def commit(fn, text, msg):
            (repo / fn).write_text(text, encoding="utf-8")
            _git(repo, "add", fn)
            _git(repo, *g, "commit", "-q", "-m", msg)
            return _git(repo, "rev-parse", "HEAD").strip()

        commit("base.txt", "base\n", "base")
        _git(repo, "checkout", "-q", "-b", "wip/a")
        a1 = commit("feat.txt", "feature\n", "W3 blocked-null tests")
        commit("only.txt", "unlanded\n", "really unlanded work")
        _git(repo, "checkout", "-q", "master")
        commit("m.txt", "master moved on\n", "master work")      # new parent, so the copy gets a new hash
        _git(repo, *g, "cherry-pick", a1)
        a2 = _git(repo, "rev-parse", "HEAD").strip()
        commit("x.txt", "one\n", "errata E61")
        _git(repo, "checkout", "-q", "-b", "wip/b", "HEAD~1")
        commit("x.txt", "two\n", "errata E61")
        _git(repo, "checkout", "-q", "master")
        r = scan(repo, "master")
        d = r["duplicates"]
        ok["cherry-picked copy found as one DUPLICATE group of two hashes"] = len(d) == 1 and \
            sorted(c["sha"] for c in d[0]["copies"]) == sorted([a1, a2])
        st = {c["sha"]: c["state"] for c in d[0]["copies"]}
        ok["--landed marks the master copy LANDED and the branch copy ARCHIVE-COPY"] = st[a2] == "LANDED" and \
            st[a1] == "ARCHIVE-COPY"
        ok["refs that carry each copy are named"] = any("wip/a" in c["refs"] for c in d[0]["copies"] if c["sha"] == a1)
        ok["same subject, different content -> SUBJECT-TWIN, not DUPLICATE"] = [t["subject"] for t in r["subject_twins"]] == ["errata E61"]
        b = {x["ref"]: x for x in r["branches"]}
        ok["wip/a: 2 own commits = 1 archive copy + 1 really unlanded"] = (b["wip/a"]["own_commits"], b["wip/a"]["archive_copies"],
                                                                         b["wip/a"]["unlanded"]) == (2, 1, 1)
        ok["wip/b: its E61 is not a copy (different patch) -> unlanded 1"] = b["wip/b"]["unlanded"] == 1
        ok["main: findings -> exit 1; not a repo -> exit 2"] = main(["--repo", str(repo)]) == 1 and \
            main(["--repo", str(Path(td) / "nope")]) == 2
    finally:
        def _onerr(func, path, _exc):
            os.chmod(path, stat.S_IWRITE)
            func(path)
        shutil.rmtree(td, onerror=_onerr)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    repo, landed, as_json = Path("."), None, False
    it = iter(argv)
    for x in it:
        if x == "--repo":
            repo = Path(next(it, "."))
        elif x == "--landed":
            landed = next(it, None)
        elif x == "--json":
            as_json = True
        else:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
    try:
        if not repo.is_dir():
            raise GitError(f"not a folder: {repo}")
        _git(repo, "rev-parse", "--git-dir")
        r = scan(repo, landed)
    except GitError as e:
        print(f"dup_commits: {e}", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(r, indent=1))
    else:
        for d in r["duplicates"]:
            print(f"DUPLICATE patch {d['patch_id'][:10]}")
            for c in d["copies"]:
                print(f"   {c.get('state', ''):<12} {c['sha'][:9]} {c['subject'][:70]}  [{', '.join(c['refs'][:4])}]")
        for t in r["subject_twins"]:
            print(f"SUBJECT-TWIN {t['subject'][:70]}  {' '.join(s[:9] for s in t['shas'])}")
        for b in r["branches"]:
            if b["archive_copies"]:
                print(f"BRANCH {b['ref']}: {b['own_commits']} own commit(s), {b['archive_copies']} archive copies of "
                      f"landed work, {b['unlanded']} unlanded")
        print(f"{len(r['duplicates'])} duplicate group(s), {len(r['subject_twins'])} subject twin(s)")
    return 1 if r["duplicates"] or r["subject_twins"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
