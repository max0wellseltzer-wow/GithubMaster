"""The working tree as it is now (uncommitted edits to tracked files included), isolated like a clone: nothing can push.

    worktree:.                  this repo (GithubMaster) with its uncommitted edits
    worktree:/some/repo         any local git repo, the same way
    worktree:/some/repo@rev     that repo at rev (a branch, tag or commit), no edits

Idea #52 (2026-12-18): "`ghm run lab` in a worktree, auto-cleaned". A real `git worktree` shares the source's config,
remotes and hooks, so a probe's `git push` would reach origin and its branches would land in the source repo. This is
an empty repo that reads the source's objects through alternates (what `git clone --shared` does; that flag is
ignored for a shallow source, as cloud clones are, and then the stash commit is not sent), checked out at one
commit (GithubMaster: 1.18 s against 4.46 s for repo:'s full clone, `--selftest --time`), with its own refs and config and no remote, so nothing can push. Uncommitted edits come over as the
commit `git stash create` makes (written to the source's object store, touching no branch, index or file there).
Untracked files are not carried. The lab deletes the copy when the run ends (labGHM.py `finally: rmtree`); there is
no worktree entry to prune. Only for a run that lasts minutes: a `git gc` in the source meanwhile could drop the
stash commit the copy reads.

    python -B subjects/worktree.py --selftest
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]


sys.path.insert(0, str(Path(__file__).resolve().parent))
from repo import git  # noqa: E402  the lab subjects' one git helper


def make(spec: str, into: Path) -> Path:
    source, rev = spec, ""
    m = re.match(r"^(.+)@([^/@:]+)$", spec)
    if m:
        source, rev = m.group(1), m.group(2)
    local = (GHM if source in ("", ".") else Path(source).expanduser()).resolve()
    if not (local / ".git").exists():
        raise RuntimeError(f"worktree:{spec}: {local} is not a git repo (repo: copies a plain folder)")
    commit = rev or git("stash", "create", cwd=local).strip() or "HEAD"
    sha = git("rev-parse", "--verify", f"{commit}^{{commit}}", cwd=local).strip()
    objects = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=local).strip()) / "objects"
    into.mkdir(parents=True, exist_ok=True)
    git("init", "-q", "--template=", cwd=into)       # no remote, no hooks: nothing can push
    (into / ".git" / "objects" / "info").mkdir(parents=True, exist_ok=True)
    (into / ".git" / "objects" / "info" / "alternates").write_text(str(objects) + "\n", encoding="utf-8")
    shallow = objects.parent / "shallow"            # a shallow source: its history ends where the copy's does
    if shallow.is_file():
        (into / ".git" / "shallow").write_bytes(shallow.read_bytes())
    git("-c", "advice.detachedHead=false", "checkout", "-q", "--detach", sha, cwd=into)
    return into


def selftest() -> int:
    import shutil
    import tempfile
    import time
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "src"
        src.mkdir()
        git("init", "-q", "--template=", cwd=src)
        (src / "a.txt").write_text("committed\n", encoding="utf-8")
        git("add", "-A", cwd=src)
        git("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "one", cwd=src)
        git("remote", "add", "origin", "https://example.invalid/r.git", cwd=src)
        (src / "a.txt").write_text("edited, not committed\n", encoding="utf-8")
        before = (git("status", "--porcelain", cwd=src), git("branch", "-a", cwd=src), git("stash", "list", cwd=src))
        copy = make(str(src), Path(tmp) / "copy")
        bad += ["the uncommitted edit did not come over"] * ((copy / "a.txt").read_text(encoding="utf-8") != "edited, not committed\n")
        bad += ["the copy can reach origin"] * bool(git("remote", cwd=copy).strip())
        bad += ["the source changed"] * (before != (git("status", "--porcelain", cwd=src), git("branch", "-a", cwd=src),
                                                     git("stash", "list", cwd=src)))
        bad += ["a worktree entry was made"] * (src / ".git" / "worktrees").exists()
        at_rev = make(f"{src}@HEAD", Path(tmp) / "rev")
        bad += ["@rev did not take the committed file"] * ((at_rev / "a.txt").read_text(encoding="utf-8") != "committed\n")
        try:
            make(tmp, Path(tmp) / "plain")
            bad.append("a folder that is no repo was taken")
        except RuntimeError:
            pass
        if "--time" in sys.argv:                 # this repo: this subject against the repo: subject's full clone
            for kind in ("worktree", "repo"):
                start = time.monotonic()
                if kind == "worktree":
                    make(".", Path(tmp) / kind)
                else:
                    git("clone", "-q", "--no-hardlinks", str(GHM), str(Path(tmp) / kind))
                print(f"  {kind:8} copy of GithubMaster: {time.monotonic() - start:.2f} s")
                shutil.rmtree(Path(tmp) / kind, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("worktree subject FAILED" if bad else "worktree subject OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else 2)
