"""SessionStart hook: when CI failed on this commit, the session is told why, in one line, once per reason and commit.

    SessionStart hook:  python -S -B .claude/hooks/watch_ci.py
    python watch_ci.py --selftest

A red CI mark says that something failed, not what. The reason sits in a check run's annotations, two API calls
away, and a session that does not look either misses it or spends turns finding it. At session start this hook
asks GitHub (with the `gh` CLI, 15 seconds at most) for the check runs of HEAD. When any concluded failure or
timed_out run is there, it reads the first such run's annotations and says one of:
  - "CI did not run: the account's GitHub Actions billing (Settings > Billing)" when GitHub refused to start jobs
    for billing (the code was never tested: no point fixing it);
  - "CI failed: <job>: <first failure annotation, 200 characters>";
  - "<n> of <m> jobs failed, first: <job>" when the run has no failure annotation.
A warning or notice annotation (e.g. "Node.js 20 is deprecated") is never given as the cause. It reads GitHub's
check runs only (any service that posts them), never the Actions API: GitHub Actions runs nothing on this account
since 2026-12-31, and the failed-step lookup that asked Actions for a job went with it.
Each distinct reason is said once per commit (a hash of the commit and the reason is kept): a known billing stop is
not repeated session after session on the same commit, while a new commit that fails the same way is said again.
A cancelled run is not a failure and stays silent. The one line is read from the check runs and their annotations
only: the failing job's log is not read, so a run with no failure annotation gives a count and the job.
State: watch-ci.json in the git folder. Silent without `gh`, without a github.com remote, when HEAD has no check
runs, and on any error.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, BAD = "watch-ci.json", ("failure", "timed_out")         # "cancelled" is not a failure (a concurrency stop)
QUIET = ("warning", "notice")                             # annotation levels that never say why a job failed
BILLING = re.compile(r"spending limit|payments have failed", re.I)
REMOTE = re.compile(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


gh = kit.gh                                               # a selftest replaces this name


def github(top) -> tuple:
    """(owner, repo) from the origin remote when it is on github.com, else ("", "")."""
    found = REMOTE.search(kit.git(top, "remote", "get-url", "origin").strip())
    return (found.group(1), found.group(2)) if found else ("", "")


def reason(owner: str, repo: str, sha: str) -> str:
    """What went wrong with CI on `sha`, in one line; "" when nothing failed or nothing can be read."""
    try:
        runs = json.loads(gh(["api", f"repos/{owner}/{repo}/commits/{sha}/check-runs?per_page=100"]) or "{}")
    except ValueError:
        return ""
    runs = runs.get("check_runs") or [] if isinstance(runs, dict) else []
    failed = [r for r in runs if isinstance(r, dict) and r.get("conclusion") in BAD]
    if not failed:
        return ""
    first = failed[0]
    try:
        notes = json.loads(gh(["api", f"repos/{owner}/{repo}/check-runs/{first.get('id')}/annotations"]) or "[]")
    except ValueError:
        notes = []
    notes = [n for n in notes if isinstance(n, dict) and str(n.get("message") or "").strip()] if isinstance(notes, list) else []
    if any(BILLING.search(str(n["message"])) for n in notes):
        return "CI did not run: the account's GitHub Actions billing (Settings > Billing). The code was not tested."
    # A warning is not the cause: on 2026-12-05 all 9 red commits checked in GithubMaster carried "Node.js 20 is deprecated"
    # (warning) before "Process completed with exit code 1." (failure), and the hook said the warning every time.
    messages = [str(n["message"]).strip() for n in notes if n.get("annotation_level") not in QUIET]
    if messages:
        return f"CI failed: {first.get('name')}: {' '.join(messages[0].split())[:200]}"
    return f"CI failed: {len(failed)} of {len(runs)} jobs failed, first: {first.get('name')}"


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    owner, repo = github(top)
    sha = kit.git(top, "rev-parse", "HEAD").strip()
    if not owner or not sha:
        return None
    said = reason(owner, repo, sha)
    if not said:
        return None
    state = kit.load(top, STATE)
    sign = hashlib.sha1(f"{sha}\n{said}".encode("utf-8")).hexdigest()[:12]
    if sign in state.get("said", []):
        return None
    state["said"] = (state.get("said", []) + [sign])[-50:]
    kit.save(top, STATE, state)
    return kit.context("SessionStart", f"[watch.ci] {said} (commit {sha[:8]}; said once per commit)")


def selftest() -> int:
    global gh
    top, bad, real = kit.sandbox(), [], gh
    kit.git(top, "remote", "add", "origin", "git@github.com:acme/app.git")
    answers = {}
    asked: list = []
    gh = lambda args: asked.append(args[-1]) or next((v for k, v in answers.items() if k in args[-1]), "")  # noqa: E731
    ev = {"cwd": str(top), "hook_event_name": "SessionStart"}
    run = lambda name, ok, i=1: {"id": i, "name": name, "conclusion": ok}  # noqa: E731
    answers.update({"check-runs?": json.dumps({"check_runs": [run("checks", "success", 1), run("checks", "success", 2)]})})
    bad += ["all green spoke"] * (reply(ev) is not None)
    answers["check-runs?"] = json.dumps({"check_runs": [run("lint", "success", 1), run("checks (mac)", "cancelled", 8)]})
    bad += ["a cancelled-only run spoke"] * (reply(ev) is not None)
    answers["check-runs?"] = json.dumps({"check_runs": [run("lint", "success", 1), run("checks (linux)", "failure", 7)]})
    answers["7/annotations"] = json.dumps([{"message": "The job was not started because recent account payments have "
                                            "failed or your spending limit needs to be increased."}])
    got = str(reply(ev))
    bad += ["billing not named"] * ("billing" not in got or "not tested" not in got)
    bad += ["billing said twice"] * (reply(ev) is not None)
    answers["7/annotations"] = json.dumps([{"message": "Process completed with exit code 1.\n  at test_x"}])
    got = str(reply(ev))
    bad += ["code failure not said with job and message"] * ("CI failed: checks (linux): Process completed with exit code 1. at test_x" not in got)
    kit.git(top, "commit", "-q", "--allow-empty", "--no-verify", "-m", "second")         # a new red commit, same failure
    sha2 = kit.git(top, "rev-parse", "HEAD").strip()[:8]
    got = str(reply(ev))
    bad += ["same failure on a new commit not said again"] * (f"(commit {sha2}; said once per commit)" not in got
                                                              or "exit code 1. at test_x" not in got)
    bad += ["same commit said twice"] * (reply(ev) is not None)
    answers["7/annotations"] = "[]"
    bad += ["failure without annotation not counted"] * ("1 of 2 jobs failed, first: checks (linux)" not in str(reply(ev)))
    answers["check-runs?"] = json.dumps({"check_runs": [run("checks (mac)", "cancelled", 8), run("checks (linux)", "failure", 7)]})
    answers["7/annotations"] = json.dumps([{"message": "Process completed with exit code 2."}])
    got = str(reply(ev))
    bad += ["failure after a cancel not said"] * ("CI failed: checks (linux): Process completed with exit code 2." not in got
                                                  or "checks (mac)" in got)
    # the real shape (2026-12-05): a deprecation warning first, the failure second
    kit.git(top, "commit", "-q", "--allow-empty", "--no-verify", "-m", "third")
    answers["7/annotations"] = json.dumps([{"annotation_level": "warning", "message": "Node.js 20 is deprecated."},
                                           {"annotation_level": "failure", "message": "Process completed with exit code 1."}])
    got = str(reply(ev))
    bad += ["a warning said as the cause"] * ("Node.js" in got)
    bad += ["failure not said"] * ("CI failed: checks (linux): Process completed with exit code 1." not in got)
    kit.git(top, "commit", "-q", "--allow-empty", "--no-verify", "-m", "fourth")
    answers["7/annotations"] = json.dumps([{"annotation_level": "warning", "message": "Node.js 20 is deprecated."}])
    got = str(reply(ev))
    bad += ["only a warning: not counted"] * ("1 of 2 jobs failed, first: checks (linux)" not in got or "Node.js" in got)
    kit.git(top, "remote", "set-url", "origin", "https://gitlab.com/acme/app.git")
    bad += ["a non-GitHub remote spoke"] * (reply(ev) is not None)
    kit.git(top, "remote", "set-url", "origin", "https://github.com/acme/app")
    bad += ["https remote not read"] * (github(top) != ("acme", "app"))
    bad += ["the Actions API was asked"] * any("/actions/" in a for a in asked)
    answers.clear()
    bad += ["no answer from gh spoke"] * (reply(ev) is not None)
    gh = real
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_ci.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['SessionStart'] if "watch_ci.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['SessionStart'] and bool(wired))
    return kit.report("WATCH.CI", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
