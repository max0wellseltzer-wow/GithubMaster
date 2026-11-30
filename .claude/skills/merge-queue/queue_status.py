"""merge-queue: one table that says, for each open PR, whether it can merge now.

Read-only. It asks GitHub (through `gh api`) for each PR's draft state and check runs, and asks the local
clone (through `git merge-tree`, which changes nothing) whether the PR's branch merges cleanly into the base
branch. Two optional guards catch the mistakes that cost the most on 2026-11-30:

  --not-after SHA   the branch must not contain this commit (a commit from before a history rewrite).
  --forbid TEXT     this text must not appear in the commits the PR adds (author, committer, message, diff),
                    e.g. an address that a history rewrite removed.

Usage:
  python queue_status.py OWNER/REPO [PR ...] [--base master] [--not-after SHA] [--forbid TEXT]

With no PR numbers it lists every open PR, lowest number first. A PR is READY only when it is not a draft,
every check run finished with success, it merges cleanly into the base, and both guards pass. Exit code 0
when the first open PR listed is READY, 1 otherwise, so a loop can wait on it.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys


def run(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=check)


def gh(path: str):
    return json.loads(run("gh", "api", path).stdout)


def checks(repo: str, sha: str) -> dict[str, int]:
    runs = gh(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
    out: dict[str, int] = {}
    for r in runs:
        state = r.get("conclusion") or r.get("status") or "unknown"
        out[state] = out.get(state, 0) + 1
    return out


def blockers(repo: str, pr: dict, base: str, not_after: str | None, forbid: str | None) -> list[str]:
    """Every reason this PR cannot merge now; empty means READY."""
    ref = pr["head"]["ref"]
    run("git", "fetch", "-q", "origin", base, ref)
    head = f"origin/{ref}"
    reasons = []
    if pr["draft"]:
        reasons.append("draft")
    ci = checks(repo, pr["head"]["sha"])
    if not ci:
        reasons.append("no checks")
    elif set(ci) != {"success"}:
        reasons.append("checks " + " ".join(f"{k}={v}" for k, v in sorted(ci.items())))
    merge = run("git", "merge-tree", "--write-tree", "--name-only", f"origin/{base}", head, check=False)
    if merge.returncode != 0:
        files = [line for line in merge.stdout.splitlines()[1:] if line.strip()]
        reasons.append("conflicts: " + ", ".join(files[:6]) + (" ..." if len(files) > 6 else ""))
    if not_after and run("git", "merge-base", "--is-ancestor", not_after, head, check=False).returncode == 0:
        reasons.append(f"contains {not_after[:8]} (old history)")
    if forbid and forbid in run("git", "log", f"origin/{base}..{head}", "-p", "--format=%ae %ce %B").stdout:
        reasons.append("forbidden text in the commits it adds")
    return reasons


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", help="OWNER/REPO")
    ap.add_argument("prs", nargs="*", type=int, help="PR numbers in queue order (default: all open)")
    ap.add_argument("--base", default="master")
    ap.add_argument("--not-after", help="a commit the branch must not contain")
    ap.add_argument("--forbid", help="text the PR's added commits must not contain")
    a = ap.parse_args()
    if a.prs:
        prs = [gh(f"repos/{a.repo}/pulls/{n}") for n in a.prs]
    else:
        prs = sorted(gh(f"repos/{a.repo}/pulls?state=open&per_page=100"), key=lambda p: p["number"])
    first_ready = None
    for pr in prs:
        title = pr["title"][:60]
        if pr["state"] != "open":
            print(f"#{pr['number']:<5} {'MERGED' if pr.get('merged_at') else 'CLOSED'}  {title}")
            continue
        reasons = blockers(a.repo, pr, a.base, a.not_after, a.forbid)
        if first_ready is None:
            first_ready = not reasons
        print(f"#{pr['number']:<5} {'READY' if not reasons else 'WAIT'}  {title}")
        if reasons:
            print("        " + "; ".join(reasons))
    return 0 if first_ready else 1


if __name__ == "__main__":
    sys.exit(main())
