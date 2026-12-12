"""repo_guard - refuse a git write unless the current directory really is the repo you mean.

The Bash tool's working directory can silently reset (2026-10-15: it reset to the tv-core worktree and a tv-blend
merge ran there; a grep read tv-core's CLAUDE.md as tv-blend's). Nested repos (submodules) make it worse: inside
<workspace>\\tv-blend, `git` talks to tv-blend; one `cd` short, it talks to the root repo.

    python repo_guard.py EXPECTED_TOPLEVEL [--cwd DIR] [--remote SUBSTR] [-- command ...]
    python repo_guard.py --selftest

Prints the actual `git rev-parse --show-toplevel` of --cwd (default: the current directory) and compares it with
EXPECTED (case-insensitive on Windows, slash-insensitive). --remote also requires origin's URL to contain SUBSTR
(identity of a clone at a scratch path). Exit 0 match (or, with `-- command`, the command's own exit code, run in
--cwd), 3 MISMATCH (the command is NOT run), 2 not a git repo / bad args.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def norm(p: str) -> str:
    s = os.path.normpath(str(Path(p).resolve()))
    return os.path.normcase(s)


def git(args: list, cwd: str):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def check(expected: str, cwd: str, remote: str | None = None) -> tuple:
    code, top = git(["rev-parse", "--show-toplevel"], cwd)
    if code != 0 or not top:
        return 2, f"NOT A GIT REPO: {cwd}"
    if norm(top) != norm(expected):
        return 3, f"MISMATCH: git here is {top}, expected {expected} - refusing"
    if remote:
        rc, url = git(["remote", "get-url", "origin"], cwd)
        if rc != 0 or remote.lower() not in url.lower():
            return 3, f"MISMATCH: origin is {url or '(none)'}, expected it to contain {remote!r} - refusing"
    return 0, f"OK: {top}"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    cmd = []
    if "--" in argv:
        i = argv.index("--")
        argv, cmd = argv[:i], argv[i + 1:]
    cwd, remote, rest = os.getcwd(), None, []
    it = iter(argv)
    for a in it:
        if a == "--cwd":
            cwd = next(it, None)
        elif a == "--remote":
            remote = next(it, None)
        else:
            rest.append(a)
    if len(rest) != 1 or cwd is None or (remote is None and "--remote" in argv):
        print("usage: repo_guard.py EXPECTED_TOPLEVEL [--cwd DIR] [--remote SUBSTR] [-- command ...]")
        return 2
    code, msg = check(rest[0], cwd, remote)
    print(msg)
    if code != 0 or not cmd:
        return code
    return subprocess.run(cmd, cwd=cwd).returncode


def _selftest() -> bool:
    ok = {}
    if not shutil.which("git"):
        print("FAIL git not found on PATH (the guard needs git)")
        return False
    root = Path(tempfile.mkdtemp(prefix="repoguard_"))
    outer, inner = root / "Outer", root / "Outer" / "tv-blend"
    inner.mkdir(parents=True)
    for d in (outer, inner):
        git(["init", "-q"], str(d))
    git(["remote", "add", "origin", "https://example.invalid/owner/tv-blend.git"], str(inner))
    (inner / "sub").mkdir()
    ok["inside the nested repo, the nested repo matches"] = check(str(inner), str(inner / "sub"))[0] == 0
    ok["inside the nested repo, the outer repo is a MISMATCH"] = check(str(outer), str(inner))[0] == 3
    ok["case and slash differences do not matter on Windows"] = (os.name != "nt" or check(
        str(inner).upper().replace("\\", "/"), str(inner))[0] == 0)
    ok["--remote checks origin's identity"] = (check(str(inner), str(inner), "tv-blend")[0] == 0 and
                                               check(str(inner), str(inner), "tv-core")[0] == 3)
    plain = root / "plain"
    plain.mkdir()
    ok["outside any repo exits 2"] = check(str(plain), str(plain))[0] == 2 or _inside_some_repo(plain)
    marker = root / "ran.txt"
    prog = [sys.executable, "-c", f"open({str(marker)!r}, 'w').write('x')"]
    ok["a mismatch does NOT run the command"] = main([str(outer), "--cwd", str(inner), "--", *prog]) == 3 and not marker.exists()
    ok["a match runs the command"] = main([str(inner), "--cwd", str(inner), "--", *prog]) == 0 and marker.exists()
    ok["bad args exit 2"] = main(["--cwd", str(inner)]) == 2
    shutil.rmtree(root, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _inside_some_repo(p: Path) -> bool:
    return git(["rev-parse", "--show-toplevel"], str(p))[0] == 0


if __name__ == "__main__":
    sys.exit(main())
