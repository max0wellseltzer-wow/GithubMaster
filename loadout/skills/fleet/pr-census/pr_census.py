"""Sort every open pull request of a repo into DONE, ONE MORE PASS, STALE or LIVE, with the facts behind each.

    python pr_census.py OWNER/REPO [--base BRANCH]   # default: the repo's default branch [--live-hours 2]
    python pr_census.py --selftest

A PR with no check runs (GitHub Actions starts nothing on Max's account since 2026-12-31) is judged by the local proof
instead: the proof record verifyGHM (or ship.py gate) writes in this clone (hookkit.proved, matched by the head's tree).
Proved: DONE; not proved, or the head is not in this clone: ONE MORE PASS, to run the gate. Run it inside a clone of
the repo, fetched, for that look to see anything.
Reads only (gh api, REST, and this clone's git). Born 2026-12-15: "which of our sessions are basically done?" was answered by hand from
merge state, commits behind the base, check runs and the age of the branch tip; this does the same in one call.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import re
import subprocess
import sys
from pathlib import Path


def gh(path: str):
    done = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        raise SystemExit(f"pr_census: gh api {path} failed: {done.stderr.strip()[:200]}")
    got = json.loads(done.stdout or "null")
    if isinstance(got, list) and len(got) == 100 and "per_page=100" in path:      # a full page: there may be more
        page = int((re.search(r"&page=(\d+)", path) or [0, 1])[1])
        got += gh(re.sub(r"&page=\d+", "", path) + f"&page={page + 1}")
    return got


def classify(pr: dict, live_hours: float = 2.0) -> tuple[str, str]:
    """The class and the one next step, from the facts only (pure, so the selftest can hold it)."""
    checks, behind, state, age = pr["checks"], pr["behind"], pr["state"], pr["tip_hours"]
    red = checks.get("failure", 0) + checks.get("cancelled", 0) + checks.get("timed_out", 0)
    running = checks.get("in_progress", 0) + checks.get("queued", 0)
    never = set(checks) == {"skipped"} if checks else not pr.get("proved")   # all skipped, or none and no local proof
    if state == "dirty":     # a conflict wins over age: a fresh PR that cannot merge is not LIVE (GithubMaster #441, 2026-12-19)
        young = f" (tip is {age:.1f} h old: ask its session first)" if age < live_hours else ""
        return "STALE", "conflicts with the base: merge the base in (a worktree, keep both sides' value), verify, push; or close if superseded" + young
    if age < live_hours:
        return "LIVE", f"tip is {age:.1f} h old: its session may still be on it; leave it, or ask first"
    if behind > 40 and age > 48:     # behind alone is not stale: master moved 71 commits in 12 h
        return "STALE", "merge the base in (a worktree, keep both sides' value), verify, push; or close if superseded"
    if red or behind:
        why = f"{red} red check(s)" if red else f"{behind} behind"
        return "ONE MORE PASS", f"{why}: merge the base in, or fix the red check's root cause" + "; no checks ran on this commit" * never
    if never:
        return "ONE MORE PASS", ("no checks ran on this commit and no local proof of its head: run the gate on it (GithubMaster: "
                                 "`python -B workshop/bench/verifyGHM.py`; elsewhere `ship.py gate`), then push; waiting starts nothing")
    if running:
        return "DONE", "checks still running: wait for them, then the readiness check" + (" (draft: mark ready)" if pr["draft"] else "")
    proved = " (no GitHub check; its head is proved by the local gate)" if not checks else ""
    return "DONE", ("mark ready" if pr["draft"] else "ready: run the merge readiness check, then the owner merges") + proved


def local_proof(sha: str, top: str = ".") -> str:
    """The line the local gate recorded for this commit's tree in this clone's proof record ("" when none, or when the
    commit is not in this clone): hookkit.proved, read here so the skill needs no GHM checkout beside it."""
    def git(*a):
        done = subprocess.run(["git", "-C", top, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return done.stdout.strip() if done.returncode == 0 else ""
    tree, common = git("rev-parse", "-q", "--verify", f"{sha}^{{tree}}"), git("rev-parse", "--git-common-dir")
    record = Path(top, common, "info", "ghm-proved.txt") if common else None
    if not tree or record is None or not record.is_file():
        return ""
    return next((line for line in reversed(record.read_text(encoding="utf-8", errors="replace").splitlines())
                 if line.split(" ", 1)[0] == tree), "")


def github_default_branch(repo: str) -> str:
    """The repo's own default branch (6 of Max's 7 repos use main, not master: 2026-12-19)."""
    return gh(f"repos/{repo}")["default_branch"]


def facts(repo: str, number: int, base: str) -> dict:
    pr = gh(f"repos/{repo}/pulls/{number}")
    sha = pr["head"]["sha"]
    cmp = gh(f"repos/{repo}/compare/{base}...{sha}")
    runs = gh(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
    checks: dict[str, int] = {}
    for run in runs:
        key = run.get("conclusion") or run.get("status") or "?"
        checks[key] = checks.get(key, 0) + 1
    when = dt.datetime.fromisoformat(gh(f"repos/{repo}/commits/{sha}")["commit"]["committer"]["date"].replace("Z", "+00:00"))
    hours = (dt.datetime.now(dt.timezone.utc) - when).total_seconds() / 3600
    return {"number": number, "title": pr["title"], "draft": pr["draft"], "state": pr.get("mergeable_state") or "unknown",
            "behind": cmp["behind_by"], "ahead": cmp["ahead_by"], "checks": checks, "tip_hours": hours,
            "proved": bool(local_proof(sha)) if not checks else False}


def selftest() -> int:
    base = {"draft": False, "state": "clean", "behind": 0, "checks": {"success": 5}, "tip_hours": 30.0}
    cases = [({}, "DONE"), ({"draft": True}, "DONE"), ({"tip_hours": 0.5}, "LIVE"), ({"state": "dirty"}, "STALE"), ({"state": "dirty", "tip_hours": 0.5}, "STALE"),
             ({"behind": 300, "tip_hours": 100.0}, "STALE"), ({"behind": 71, "tip_hours": 12.0}, "ONE MORE PASS"), ({"behind": 3}, "ONE MORE PASS"), ({"checks": {"failure": 1, "success": 4}}, "ONE MORE PASS"),
             ({"checks": {"queued": 2, "success": 3}}, "DONE"),
             ({"checks": {}}, "ONE MORE PASS"), ({"checks": {"skipped": 4}}, "ONE MORE PASS"), ({"checks": {}, "draft": True}, "ONE MORE PASS"), ({"checks": {}, "proved": True}, "DONE"), ({"checks": {}, "proved": False}, "ONE MORE PASS")]
    bad = [f"{change} gave {classify({**base, **change})[0]}, not {want}" for change, want in cases if classify({**base, **change})[0] != want]
    bad += ["a fresh conflicting PR is not told it conflicts"] * ("conflicts" not in classify({**base, "state": "dirty", "tip_hours": 0.5})[1])
    bad += ["a PR without checks is not told that none ran"] * any("no checks ran" not in classify({**base, "checks": {}, **more})[1]
                                                                    for more in ({}, {"behind": 3}))
    bad += ["an unproved PR with no checks is not told to run the gate"] * ("verifyGHM" not in classify({**base, "checks": {}})[1])
    bad += ["a commit not in this clone reads as proved"] * bool(local_proof("0" * 40))
    bad += ["a draft that is done is not told to mark ready"] * ("mark ready" not in classify({**base, "draft": True})[1])
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        code = main(["--help"])
    bad += [f"--help gave {code} {shown.getvalue()!r}"] * (code != 0 or not shown.getvalue().startswith("usage: python pr_census.py"))
    print("\n".join(bad) or f"PR CENSUS OK ({len(cases)} cases)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    usage = "usage: " + __doc__.strip().splitlines()[2].strip()
    if "--help" in argv or "-h" in argv:
        print(usage)
        return 0
    if not argv or "/" not in argv[0]:
        print(usage, file=sys.stderr)
        return 2
    repo, live = argv[0], 2.0
    base = argv[argv.index("--base") + 1] if "--base" in argv else github_default_branch(repo)
    if "--live-hours" in argv:
        live = float(argv[argv.index("--live-hours") + 1])
    rows = []
    for pr in gh(f"repos/{repo}/pulls?state=open&per_page=100"):
        row = facts(repo, pr["number"], base)
        row["class"], row["next"] = classify(row, live)
        rows.append(row)
    order = ["DONE", "ONE MORE PASS", "LIVE", "STALE"]
    for cls in order:
        group = [r for r in rows if r["class"] == cls]
        if group:
            print(f"\n{cls} ({len(group)})")
        for r in group:
            checks = ",".join(f"{k}={v}" for k, v in sorted(r["checks"].items())) or "no checks"
            print(f"  #{r['number']:<5} {r['title'][:60]}\n         {r['state']}, {r['behind']} behind/{r['ahead']} ahead, {checks}, "
                  f"tip {r['tip_hours']:.1f} h{', draft' if r['draft'] else ''}\n         next: {r['next']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
