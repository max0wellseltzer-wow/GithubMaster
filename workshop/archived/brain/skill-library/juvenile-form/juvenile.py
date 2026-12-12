"""juvenile - find the oldest version of a file that already passes TODAY's test (juvenile-form skill).

Neoteny: an adult that keeps its juvenile form (the axolotl breeds as a larva). Heterochrony: the timing of
development shifts. Here: walk a file's (or directory's) history newest -> oldest; at each version put THAT
version of the path into a throwaway worktree of REV (so every other file, including today's tests, stays at REV)
and run today's test command there. The oldest version in the unbroken passing run is the juvenile form that
already did the job; the lines added since are what the job did not need (or what the test does not check).

The user's working tree, index and branches are never touched: one detached `git worktree add` in a temp dir,
removed and pruned in a finally block.

    python juvenile.py REPO PATH --test "python -m pytest -q tests/test_x.py" [--rev HEAD] [--max N] [--all]
                                 [--timeout 300]
    python juvenile.py --selftest
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "ship-of-theseus"))
from theseus import (GitError, build, git, git_rc, make_repo, rel_in_repo, require_repo, rmtree,  # noqa: E402
                     tgit, verify_rev)


def _run_test(cmd, cwd, timeout):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, timeout=timeout, env=env)
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        return False


def juvenile(repo, path, test_cmd, rev="HEAD", max_versions=None, scan_all=False, timeout=300) -> dict:
    top = require_repo(repo)
    rel = rel_in_repo(top, path)
    head = verify_rev(top, rev)
    log = git(top, "log", "--format=%H%x1f%at%x1f%s", head, "--", rel).splitlines()
    versions = [dict(zip(("sha", "time", "subject"), ln.split("\x1f", 2))) for ln in log if ln]
    if not versions:
        raise GitError(f"no history for {rel} at {rev}")
    if max_versions:
        versions = versions[:max_versions]
    tmp = Path(tempfile.mkdtemp(prefix="juvenile_"))
    wt = tmp / "wt"
    results, added = [], False
    try:
        git(top, "worktree", "add", "--detach", "-q", str(wt), head)
        added = True
        target = wt / rel
        for v in versions:
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
            rc, _ = git_rc(wt, "checkout", "-q", v["sha"], "--", rel)
            if rc != 0:
                results.append({**v, "passed": None})          # path absent at this version
                break
            v["passed"] = _run_test(test_cmd, wt, timeout)
            results.append(v)
            if not v["passed"] and not scan_all:
                break
    finally:
        if added:
            git_rc(top, "worktree", "remove", "--force", str(wt))
        rmtree(tmp)
        git_rc(top, "worktree", "prune")
    juv = None                                   # oldest version of the unbroken passing run from REV backwards
    for r in results:
        if not r["passed"]:
            break
        juv = r
    passing = [r for r in results if r["passed"]]
    oldest = passing[-1] if passing and juv else None   # with --all: may sit beyond a failing gap
    since = {"added": 0, "deleted": 0}
    if juv:
        for ln in git(top, "diff", "--numstat", juv["sha"], head, "--", rel).splitlines():
            a, d, _p = ln.split("\t", 2)
            since["added"] += int(a) if a.isdigit() else 0
            since["deleted"] += int(d) if d.isdigit() else 0
    return {"path": rel, "rev": rev, "test": test_cmd, "results": results, "juvenile": juv, "since": since,
            "oldest_passing": oldest,
            "head_passes": bool(results and results[0]["passed"])}


def report(r) -> str:
    out = [f"{r['path']} @ {r['rev']} - today's test: {r['test']}"]
    for i, v in enumerate(r["results"]):
        st = {True: "PASS", False: "fail", None: "absent"}[v["passed"]]
        out.append(f"  -{i:<3} {v['sha'][:7]} {time.strftime('%Y-%m-%d', time.gmtime(int(v['time'])))} {st:6} "
                   f"{v['subject'][:60]}")
    if not r["head_passes"]:
        out.append("today's version fails today's test - no juvenile form (fix the adult first)")
    else:
        j = r["juvenile"]
        out.append(f"JUVENILE FORM: {j['sha'][:7]} ({j['subject'][:60]}) already passes; since then "
                   f"+{r['since']['added']} -{r['since']['deleted']} lines")
        o = r["oldest_passing"]
        if o and o["sha"] != j["sha"]:
            out.append(f"  an even older version passes across a failing gap: {o['sha'][:7]} ({o['subject'][:60]})")
    return "\n".join(out)


def _selftest() -> bool:
    ok, t0 = {}, time.time()
    repo = make_repo("juvenile_")
    try:
        good = "def add(a, b):\n    return a + b\n"
        build(repo, [
            {"msg": "v0 correct first draft", "files": {"calc.py": good}},
            {"msg": "v1 refactor with a bug", "files": {"calc.py": "def add(a, b):\n    return a - b\n"}},
            {"msg": "v2 fix", "files": {"calc.py": good}},
            {"msg": "v3 comments", "files": {"calc.py": "# calc\n" + good + "# end\n"}},
            {"msg": "unrelated", "files": {"README.md": "r\n"}},
            {"msg": "v4 sub()", "files": {"calc.py": "# calc\n" + good + "\ndef sub(a, b):\n    return a - b\n# end\n"}},
        ])
        tgit(repo, "checkout", "-q", "-f", "main")
        dirty = "def add(a, b):\n    return 'uncommitted work'\n"
        (repo / "calc.py").write_text(dirty)
        # today's "test" must be cheap (a python spawn costs ~1.7 s here): git grep exits 0 when add() is correct
        test = 'git grep -q -F "return a + b" -- calc.py'
        r = juvenile(repo, "calc.py", test, scan_all=True)
        ok["--all walks newest->oldest past the failure"] = [v["passed"] for v in r["results"]] == [True, True, True, False, True]
        ok["juvenile form (unbroken run) is v2 fix"] = bool(r["juvenile"]) and r["juvenile"]["subject"] == "v2 fix"
        ok["lines added since v2 = 5"] = r["since"] == {"added": 5, "deleted": 0}
        ok["--all finds the older passing v0 across the gap"] = r["oldest_passing"]["subject"] == "v0 correct first draft"
        ok["user's dirty working tree untouched"] = (repo / "calc.py").read_text() == dirty
        ok["worktrees cleaned up"] = len(git(repo, "worktree", "list").splitlines()) == 1
        rf = juvenile(repo, "calc.py", 'git grep -q -F "no such text zq" -- calc.py')
        ok["default mode stops at the first failure; failing today -> no juvenile"] = (
            len(rf["results"]) == 1 and rf["juvenile"] is None and not rf["head_passes"])
        try:
            juvenile(repo, "never_existed.py", test)
            ok["planted unknown path raises GitError"] = False
        except GitError:
            ok["planted unknown path raises GitError"] = True
        bad = tempfile.mkdtemp(prefix="juvenile_nonrepo_")
        try:
            juvenile(bad, "x.py", test)
            ok["non-repo path raises GitError"] = False
        except GitError:
            ok["non-repo path raises GitError"] = True
        finally:
            rmtree(bad)
    finally:
        rmtree(repo)
    ok["temp repo cleaned up"] = not repo.exists()
    ok["under 30 s"] = time.time() - t0 < 30
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    ap = argparse.ArgumentParser(description="oldest version of a path that passes today's test")
    ap.add_argument("repo")
    ap.add_argument("path")
    ap.add_argument("--test", required=True, help="shell command, run in the temp worktree root; exit 0 = pass")
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--max", type=int, default=None, help="newest N versions only")
    ap.add_argument("--all", action="store_true", help="keep scanning past the first failure")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args(argv)
    try:
        print(report(juvenile(a.repo, a.path, a.test, a.rev, a.max, a.all, a.timeout)))
    except GitError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
