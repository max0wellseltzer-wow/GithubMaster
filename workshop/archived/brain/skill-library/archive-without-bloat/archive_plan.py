"""archive_plan - before merging a branch for its few useful files, measure the history a merge would drag into
main's ancestry, and if it is too big, plan copy-the-small-files + archive-tag-the-rest + one index line.

Measures (read-only):
  history  blobs reachable from BRANCH but not from BASE (`git rev-list --objects BASE..BRANCH` sized with
           `git cat-file --batch-check`): what a merge adds to main's history forever (a clone downloads it)
  keep     the size of the --keep paths at the branch tip (what you actually want on main)
Verdict: MERGE-OK when history <= --limit-mb, else COPY+TAG. For COPY+TAG it prints the commands (it never runs
them): branch-file-copy for the keep paths, an annotated archive tag at the branch head, the push, and the
ls-remote check; plus a PLAN_VERSIONS-style index row. --index FILE --write-index appends that row (refusing a
row for a tag already listed; the file's own newline style is kept).

    python archive_plan.py --repo R --branch origin/claude/x [--base origin/main] [--keep PATH]... [--limit-mb 5]
                           [--name plan-v3-raw] [--index plans/PLAN_VERSIONS.md --write-index]
    python archive_plan.py --selftest
Exit: 0 MERGE-OK, 3 COPY+TAG planned, 1 index refused (duplicate), 2 bad args / git error.
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path


class GitError(Exception):
    pass


def _git(repo: Path, *args: str, stdin: bytes | None = None) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True)
    if r.returncode != 0:
        raise GitError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def history_bytes(repo: Path, base: str, branch: str) -> tuple:
    objs = [ln.split()[0] for ln in _git(repo, "rev-list", "--objects", f"{base}..{branch}").splitlines() if ln]
    if not objs:
        return 0, 0
    sizes = _git(repo, "cat-file", "--batch-check=%(objecttype) %(objectsize)", stdin="\n".join(objs).encode() + b"\n")
    total = sum(int(s.split()[1]) for s in sizes.splitlines() if s.startswith("blob "))
    commits = int(_git(repo, "rev-list", "--count", f"{base}..{branch}").strip())
    return total, commits


def keep_bytes(repo: Path, branch: str, paths: list) -> int:
    total = 0
    for p in paths:
        out = _git(repo, "ls-tree", "-r", "-l", branch, "--", p.replace("\\", "/"))
        if not out.strip():
            raise GitError(f"{p} is not in {branch}")
        total += sum(int(ln.split()[3]) for ln in out.splitlines() if ln.split()[1] == "blob")
    return total


def plan(repo: Path, base: str, branch: str, keep: list, limit_mb: float, name: str | None) -> dict:
    sha = _git(repo, "rev-parse", branch).strip()
    hist, commits = history_bytes(repo, base, branch)
    kb = keep_bytes(repo, branch, keep) if keep else 0
    name = name or branch.rstrip("/").split("/")[-1]
    tag = f"archive/{name}"
    mb = lambda b: f"{b / 1e6:.2f} MB"
    verdict = "MERGE-OK" if hist <= limit_mb * 1e6 else "COPY+TAG"
    cmds = []
    if verdict == "COPY+TAG":
        if keep:
            cmds.append(f"python branch_copy.py --repo <repo> {sha[:12]} " + " ".join(keep))
        cmds += [f'git tag -a {tag} {sha} -m "archive of {branch} ({commits} commits, {mb(hist)}); '
                 f'small files copied to main: {", ".join(keep) or "none"}"',
                 f"git push origin {tag}",
                 f"git ls-remote origin refs/tags/{tag}^{{}}     # must print {sha}"]
    row = (f"| {name} | {branch} | {tag} @ {sha[:9]} | {commits} commits, {mb(hist)} | "
           f"{', '.join(keep) or '-'} ({mb(kb)}) | {date.today().isoformat()} |")
    return {"sha": sha, "commits": commits, "history": hist, "keep": kb, "verdict": verdict, "tag": tag,
            "commands": cmds, "index_row": row, "summary": f"{verdict}: merging {branch} adds {commits} commits / "
            f"{mb(hist)} of history to {base}; the files you keep are {mb(kb)} (limit {limit_mb} MB)"}


def append_index(index: Path, row: str, tag: str) -> bool:
    text = index.read_bytes().decode("utf-8") if index.exists() else ""
    if f"| {tag} @" in text:
        return False
    nl = "\r\n" if "\r\n" in text else "\n"
    if text and not text.endswith(("\n", "\r\n")):
        text += nl
    index.write_bytes((text + row + nl).encode("utf-8"))
    return True


# ---------------------------------------------------------------- selftest ----------------------------------------

def _rmtree(p: Path) -> None:
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=onerr)
    else:
        shutil.rmtree(p, onerror=onerr)


def _sandbox() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="archive_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    tmp = _sandbox()
    try:
        r = tmp / "repo"
        r.mkdir()
        _git(r, "init", "-q")
        (r / "README.md").write_text("main\n", encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "base")
        _git(r, "checkout", "-qb", "plan-v3-raw")
        (r / "raw").mkdir()
        for i in range(3):                                   # 3 x 100 KB of incompressible raw dumps
            (r / "raw" / f"dump{i}.bin").write_bytes(os.urandom(100_000))
            _git(r, "add", ".")
            _git(r, "commit", "-qm", f"raw {i}")
        (r / "plans").mkdir()
        (r / "plans" / "PLAN_v3.md").write_bytes(b"the plan\n" * 10)
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "plan")
        _git(r, "rm", "-q", "raw/dump0.bin", "raw/dump1.bin")    # deleted at the tip, still in the history
        _git(r, "commit", "-qm", "tidy")
        _git(r, "checkout", "-qb", "small", "main")
        (r / "note.md").write_text("n\n", encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "note")
        _git(r, "checkout", "-q", "main")
        p = plan(r, "main", "plan-v3-raw", ["plans/PLAN_v3.md"], 0.1, None)
        ok["history counts blobs deleted at the tip too (>= 300 KB)"] = p["history"] >= 300_000 and p["commits"] == 5
        ok["keep size is just the plan file (90 bytes)"] = p["keep"] == 90
        ok["over the limit -> COPY+TAG with tag, push and ls-remote check"] = (
            p["verdict"] == "COPY+TAG" and p["tag"] == "archive/plan-v3-raw"
            and any("git push origin archive/plan-v3-raw" == c for c in p["commands"])
            and any(c.startswith("python branch_copy.py") for c in p["commands"]))
        ok["small branch -> MERGE-OK, no commands"] = (plan(r, "main", "small", [], 0.1, None)["verdict"] == "MERGE-OK"
                                                     and not plan(r, "main", "small", [], 0.1, None)["commands"])
        ok["read-only: no tag created, main untouched"] = (_git(r, "tag").strip() == ""
                                                          and _git(r, "rev-list", "--count", "main").strip() == "1")
        idx = tmp / "PLAN_VERSIONS.md"
        idx.write_bytes(b"| name | branch | where | size | copied | date |\r\n|---|---|---|---|---|---|\r\n")
        first = append_index(idx, p["index_row"], p["tag"])
        again = append_index(idx, p["index_row"], p["tag"])
        raw = idx.read_bytes()
        ok["index row appended once, duplicate refused"] = first and not again and raw.count(b"archive/plan-v3-raw @") == 1
        ok["index CRLF kept"] = raw.count(b"\n") == raw.count(b"\r\n")
        try:
            plan(r, "main", "plan-v3-raw", ["plans/missing.md"], 0.1, None)
            ok["a keep path missing from the branch is refused"] = False
        except GitError:
            ok["a keep path missing from the branch is refused"] = True
    finally:
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    o = {"--repo": ".", "--branch": None, "--base": "origin/main", "--limit-mb": "5", "--name": None, "--index": None}
    keep, write, i = [], False, 0
    while i < len(argv):
        a = argv[i]
        if (a in o or a == "--keep") and i + 1 < len(argv):
            if a == "--keep":
                keep.append(argv[i + 1])
            else:
                o[a] = argv[i + 1]
            i += 2
            continue
        if a == "--write-index":
            write = True
        else:
            print(f"bad argument {a}\n{__doc__}")
            return 2
        i += 1
    if not o["--branch"] or (write and not o["--index"]):
        print(__doc__)
        return 2
    try:
        p = plan(Path(o["--repo"]), o["--base"], o["--branch"], keep, float(o["--limit-mb"]), o["--name"])
    except (GitError, ValueError) as e:
        print(f"ERROR {e}")
        return 2
    print(p["summary"])
    for c in p["commands"]:
        print("  " + c)
    print("index row:\n  " + p["index_row"])
    if write:
        if not append_index(Path(o["--index"]), p["index_row"], p["tag"]):
            print(f"REFUSED: {o['--index']} already lists {p['tag']}")
            return 1
        print(f"appended to {o['--index']}")
    return 0 if p["verdict"] == "MERGE-OK" else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
