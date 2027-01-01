"""Find the commit that broke something (git bisect), in a throwaway worktree so the checkout you work in never
moves. `deck bisect --good REV [--bad REV] [--dir D] [--string NAME | CMD...]`: CMD (or the string's plain steps,
joined with &&) exits 0 on a good commit, non-zero on a bad one, 125 to skip one.
"""
import os
import re
import shutil
import subprocess
import tempfile

from deck.run import runner


def _git(args: list, cwd: str, timeout: float = 120) -> tuple[int, str]:
    try:
        p = subprocess.run(["git", *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           encoding="utf-8",
                           errors="replace", timeout=timeout)
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def _sh() -> str:
    """A POSIX shell: on PATH, else the one Git for Windows ships next to git.exe."""
    got = shutil.which("sh")
    if got:
        return got
    g = shutil.which("git") or ""
    root = os.path.dirname(os.path.dirname(g))
    for c in (os.path.join(root, "bin", "sh.exe"), os.path.join(root, "usr", "bin", "sh.exe")):
        if os.path.isfile(c):
            return c
    return "sh"


def string_cmd(name: str) -> str:
    spec = runner.all_strings().get(name)
    if not spec:
        raise KeyError(f"no string {name}")
    steps = spec.get("steps", [])
    if not steps or not all(isinstance(x, str) for x in steps):
        raise ValueError(f"{name} has steps that are not plain shell lines; give the command instead")
    return " && ".join(f"( {runner.fill(x, {})} )" for x in steps)


def run(good: str, bad: str, cmd: str, cwd: str, timeout: float = 1800) -> dict:
    code, top = _git(["rev-parse", "--show-toplevel"], cwd)
    if code:
        return {"ok": False, "text": f"not a git repository: {cwd}"}
    top = top.strip()
    for rev in (good, bad):
        if _git(["rev-parse", "--verify", "--quiet", rev + "^{commit}"], top)[0]:
            return {"ok": False, "text": f"no commit {rev}"}
    tmp = tempfile.mkdtemp(prefix="deck-bisect-")
    wt = os.path.join(tmp, "wt")
    try:
        code, out = _git(["worktree", "add", "--detach", wt, bad], top)
        if code:
            return {"ok": False, "text": "worktree: " + out.strip()[-300:]}
        code, out = _git(["bisect", "start", bad, good], wt)
        if code:
            return {"ok": False, "text": "bisect start: " + out.strip()[-300:]}
        code, out = _git(["bisect", "run", _sh(), "-c", cmd], wt, timeout)
        steps = len(re.findall(r"^running ", out, re.M))
        # git words this differently by version ("first bad commit", "first 'bad' commit"); once it has found
        # one, refs/bisect/bad is that commit
        found = not code and re.search(r"first\W{0,2}bad\W{0,2}commit", out)
        sha = _git(["rev-parse", "--verify", "--quiet", "refs/bisect/bad"], wt)[1].strip() if found else ""
        if not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            return {"ok": False, "text": "no single first bad commit found (" + (out.strip().splitlines() or ["?"])[-1][:200]
                    + ")", "steps": steps}
        _, subject = _git(["log", "-1", "--format=%h %an %ad %s", "--date=short", sha], top)
        _, files = _git(["show", "--stat", "--format=", sha], top)
        return {"ok": True, "sha": sha, "subject": subject.strip(), "steps": steps,
                "files": [x.strip() for x in files.strip().splitlines()[-6:]],
                "text": f"first bad commit: {subject.strip()} (found in {steps} runs)"}
    finally:
        _git(["bisect", "reset"], wt) if os.path.isdir(wt) else None
        _git(["worktree", "remove", "--force", wt], top)
        _git(["worktree", "prune"], top)
        shutil.rmtree(tmp, ignore_errors=True)
