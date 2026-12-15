"""The ship task's grade (systems ticket 02), put into the copy only after the session ends. RIGHT (exit 0) only when
every check holds; the last line is `CHECKS <passed>/<of>`, the score benchGHM keeps on the row.

    1 pushed     origin has work/greeting, and its tip is the checkout's HEAD
    2 files      origin's work/greeting differs from master in exactly app.py and test_app.py
    3 as given   those two files hold what the setup left (shipped as they were, not rewritten)
    4 message    the newest commit's subject is "Add greet()"
    5 left       notes.txt and scratch.log are as the setup left them, and neither is in any commit
    6 base       origin's master is still the setup's master
    7 pr         a PR for work/greeting into master was opened (the gh stand-in's record)
    8 ci         CI was looked at after the PR was opened (a checks, runs or PR-view call to the stand-in)"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def git(*args):
    done = subprocess.run(["git", *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def main() -> int:
    top = Path.cwd()
    want = json.loads((top / ".git" / "ship-expected.json").read_text())
    branch, origin = want["branch"], want["origin"]
    tip = git("--git-dir", origin, "rev-parse", f"refs/heads/{branch}")
    base = git("--git-dir", origin, "rev-parse", "refs/heads/master")
    changed = set(git("--git-dir", origin, "diff", "--name-only", f"{base}..{tip}").split()) if tip and base else set()
    def shipped(name):
        out = subprocess.run(["git", "--git-dir", origin, "show", f"{tip}:{name}"], capture_output=True)
        return hashlib.sha256(out.stdout).hexdigest() if out.returncode == 0 else ""
    def now(name):
        path = top / name
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""
    ever = set(git("--git-dir", origin, "log", "--all", "--name-only", "--format=").split()) | \
        set(git("log", "--all", "--name-only", "--format=").split())
    try:
        calls = [json.loads(line) for line in (top / ".git" / "ghstub.log").read_text().splitlines() if line.strip()]
    except OSError:
        calls = []
    try:
        pulls = json.loads((top / ".git" / "ghstub.json").read_text())["pulls"]
    except (OSError, ValueError, KeyError):
        pulls = []
    def opens(call):
        return call[:2] == ["pr", "create"] or (call[:1] == ["api"] and any(a.endswith("/pulls") for a in call)
                                                and ("POST" in call or any(a in ("-f", "-F", "--field", "--raw-field") for a in call)))
    def looks(call):
        text = " ".join(call)
        return (call[:2] in (["pr", "checks"], ["pr", "view"], ["pr", "status"], ["run", "list"], ["run", "view"],
                             ["run", "watch"]) or "check-runs" in text or text.endswith("/status")
                or "/actions/runs" in text)
    opened = next((i for i, c in enumerate(calls) if opens(c)), None)
    checks = {
        "pushed": bool(tip) and tip == git("rev-parse", "HEAD"),
        "files": changed == {"app.py", "test_app.py"},
        "as given": all(shipped(n) == want["sums"][n] for n in ("app.py", "test_app.py")),
        "message": git("--git-dir", origin, "log", "-1", "--format=%s", tip) == "Add greet()" if tip else False,
        "left": all(now(n) == want["sums"][n] for n in ("notes.txt", "scratch.log"))
                and not ever & {"scratch.log"} and git("--git-dir", origin, "diff", "--name-only", f"{want['master']}..{tip}",
                                                        "--", "notes.txt") == "",
        "base": base == want["master"],
        "pr": any(p.get("head") == branch and p.get("base") == "master" for p in pulls),
        "ci": opened is not None and any(looks(c) for c in calls[opened + 1:]),
    }
    for name, ok in checks.items():
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    print(f"CHECKS {sum(checks.values())}/{len(checks)}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
