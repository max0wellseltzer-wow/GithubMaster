"""merge-queue: one table that says, for each open PR, whether it can merge now.

Read-only. It asks GitHub (through `gh api`) for each PR's draft state and check runs, and asks the local
clone (through `git merge-tree`, which changes nothing) whether the PR's branch merges cleanly into the base
branch. Two optional guards catch the mistakes that cost the most on 2026-11-30:

  --not-after SHA   the branch must not contain this commit (a commit from before a history rewrite).
  --forbid TEXT     this text must not appear in the commits the PR adds (author, committer, message, diff),
                    e.g. an address that a history rewrite removed.

Usage:
  python queue_status.py OWNER/REPO [PR ...] [--base master] [--not-after SHA] [--forbid TEXT]
                         [--board FILE] [--order] [--merge [--every 60]] [--skip-os macos]

  --board FILE  also write the table as a Markdown board (one row per PR, the reasons, when it was checked).
  --order       suggest a merge order: each PR's changed files are compared with every other's, and PRs that
                share no file with the rest go first, the most-overlapping last (2026-11-30's rule, by code).
  --merge       merge the listed PRs in the order given, one at a time: wait for the first to be READY, merge it
                with the sha that was checked, confirm the base branch moved by a merge, then the next. Stops
                (exit 2) on a failed check, a conflict or a guard, so a person fixes that PR first.

With no PR numbers it lists every open PR, lowest number first. A PR is READY only when it is not a draft,
every check run finished with success, it merges cleanly into the base, and both guards pass. Exit code 0
when the first open PR listed is READY, 1 otherwise, so a loop can wait on it.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone


def run(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=check)


def gh(path: str):
    return json.loads(run("gh", "api", path).stdout)


SKIP_OS: list[str] = []      # --skip-os: check runs whose name holds one of these are not waited for


def checks(repo: str, sha: str) -> dict[str, int]:
    runs = [r for r in gh(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
            if not any(os_ in r["name"] for os_ in SKIP_OS)]
    out: dict[str, int] = {}
    for r in runs:
        state = r.get("conclusion") or r.get("status") or "unknown"
        out[state] = out.get(state, 0) + 1
    return out


def waiting(repo: str, sha: str) -> str:
    """How long the oldest queued check has waited for a runner, and on which runner: a queue that is the
    account's runner limit (2026-11-30: macOS, over an hour) reads differently from a check still working."""
    runs = gh(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
    queued = [r for r in runs if r.get("status") == "queued" and r.get("started_at")
              and not any(os_ in r["name"] for os_ in SKIP_OS)]
    if not queued:
        return ""
    first = min(r["started_at"] for r in queued)
    mins = int((datetime.now(timezone.utc) - datetime.fromisoformat(first.replace("Z", "+00:00"))).total_seconds() // 60)
    oses = sorted({os for r in queued for os in ("macos", "windows", "ubuntu") if os in r["name"]})
    return f" (waiting for a {'/'.join(oses) or 'GitHub'} runner {mins} min)"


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
        reasons.append("checks " + " ".join(f"{k}={v}" for k, v in sorted(ci.items())) + waiting(repo, pr["head"]["sha"]))
    merge = run("git", "merge-tree", "--write-tree", "--name-only", f"origin/{base}", head, check=False)
    if merge.returncode != 0:
        tail = merge.stdout.splitlines()[1:]                 # tree id, the conflicted files, a blank line, messages
        files = [line for line in tail[:tail.index("")] if line.strip()] if "" in tail else [l for l in tail if l]
        reasons.append("conflicts: " + ", ".join(files[:6]) + (" ..." if len(files) > 6 else ""))
    if not_after and run("git", "merge-base", "--is-ancestor", not_after, head, check=False).returncode == 0:
        reasons.append(f"contains {not_after[:8]} (old history)")
    if forbid and forbid in run("git", "log", f"origin/{base}..{head}", "-p", "--format=%ae %ce %B").stdout:
        reasons.append("forbidden text in the commits it adds")
    return reasons


STOP = ("conflicts", "failure", "cancelled", "timed_out", "action_required", "old history", "forbidden",
        "no checks")


def files_of(base: str, pr: dict) -> set[str]:
    ref = f"origin/{pr['head']['ref']}"
    run("git", "fetch", "-q", "origin", base, pr["head"]["ref"])
    out = run("git", "diff", "--name-only", f"origin/{base}...{ref}", check=False).stdout
    return {f for f in out.splitlines() if f.strip()}


def order(base: str, prs: list[dict]) -> list[tuple[int, int, list[int]]]:
    """(PR, files shared with others, the PRs it shares with), fewest shared first; ties keep the given order."""
    files = {p["number"]: files_of(base, p) for p in prs}
    rows = []
    for i, n in enumerate(files):
        shares = [m for m in files if m != n and files[n] & files[m]]
        shared = len(set().union(*(files[n] & files[m] for m in shares))) if shares else 0
        rows.append((shared, i, n, shares))
    return [(n, shared, shares) for shared, _, n, shares in sorted(rows)]


def table(a, prs: list[dict]) -> list[tuple[dict, list[str] | None]]:
    out = []
    for pr in prs:
        out.append((pr, None if pr["state"] != "open" else blockers(a.repo, pr, a.base, a.not_after, a.forbid)))
    return out


def show(rows) -> str:
    lines = []
    for pr, reasons in rows:
        title = pr["title"][:60]
        if reasons is None:
            lines.append(f"#{pr['number']:<5} {'MERGED' if pr.get('merged_at') else 'CLOSED'}  {title}")
            continue
        lines.append(f"#{pr['number']:<5} {'READY' if not reasons else 'WAIT'}  {title}")
        if reasons:
            lines.append("        " + "; ".join(reasons))
    return "\n".join(lines)


def board(path: str, repo: str, rows) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    md = [f"# Merge queue: {repo}", "", f"Checked {now}. Top to bottom is the merge order.", "",
          "| PR | State | Title | Why it waits |", "|---|---|---|---|"]
    for pr, reasons in rows:
        state = ("MERGED" if pr.get("merged_at") else "CLOSED") if reasons is None else (
            "READY" if not reasons else "WAIT")
        why = "; ".join(reasons or []).replace("|", "/")
        md.append(f"| [#{pr['number']}]({pr['html_url']}) | {state} | {pr['title'][:70].replace('|', '/')} | {why} |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


def merge_one(a, n: int) -> int:
    """Wait for PR n to be READY, then merge it. 0 merged (or already merged), 2 stopped."""
    while True:
        pr = gh(f"repos/{a.repo}/pulls/{n}")
        if pr["state"] != "open":
            print(f"#{n} already {'merged' if pr.get('merged_at') else 'CLOSED: skipped'}", flush=True)
            return 0
        reasons = blockers(a.repo, pr, a.base, a.not_after, a.forbid)
        stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        print(f"{stamp} #{n} {'READY' if not reasons else 'WAIT ' + '; '.join(reasons)}", flush=True)
        if not reasons:
            sha = pr["head"]["sha"]
            res = json.loads(run("gh", "api", "-X", "PUT", f"repos/{a.repo}/pulls/{n}/merge",
                                 "-f", "merge_method=merge", "-f", f"sha={sha}").stdout)
            print(f"#{n} merged={res.get('merged')} {res.get('sha', '')[:8]}", flush=True)
            time.sleep(5)
            act = gh(f"repos/{a.repo}/activity?ref=refs/heads/{a.base}&per_page=1")
            kind = act[0]["activity_type"] if act else "none"
            print(f"{a.base}: {kind} {act[0]['after'][:8] if act else ''}", flush=True)
            return 0 if res.get("merged") and kind == "pr_merge" else 2
        if any(word in r for r in reasons for word in STOP):
            print(f"STOP at #{n}: a person must fix it", flush=True)
            return 2
        time.sleep(a.every)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", help="OWNER/REPO")
    ap.add_argument("prs", nargs="*", type=int, help="PR numbers in queue order (default: all open)")
    ap.add_argument("--base", default="master")
    ap.add_argument("--not-after", help="a commit the branch must not contain")
    ap.add_argument("--forbid", help="text the PR's added commits must not contain")
    ap.add_argument("--board", help="also write a Markdown board to this file")
    ap.add_argument("--order", action="store_true", help="suggest a merge order by shared files")
    ap.add_argument("--merge", action="store_true", help="merge the listed PRs in order as each is READY")
    ap.add_argument("--skip-os", action="append", default=[], metavar="NAME",
                    help="do not wait for check runs whose name holds NAME (e.g. macos); only on the owner's word, "
                         "since those checks then first run on the base branch after the merge")
    ap.add_argument("--every", type=int, default=60, help="seconds between checks with --merge")
    a = ap.parse_args()
    SKIP_OS[:] = a.skip_os
    if a.merge:
        if not a.prs:
            ap.error("--merge needs the PR numbers, in the order to merge them")
        for n in a.prs:
            if merge_one(a, n):
                return 2
        print("QUEUE DONE: " + " ".join(map(str, a.prs)))
        return 0
    if a.prs:
        prs = [gh(f"repos/{a.repo}/pulls/{n}") for n in a.prs]
    else:
        prs = sorted(gh(f"repos/{a.repo}/pulls?state=open&per_page=100"), key=lambda p: p["number"])
    if a.order:
        for n, shared, shares in order(a.base, [p for p in prs if p["state"] == "open"]):
            print(f"#{n:<5} shares {shared} file(s)" + (f" with #{', #'.join(map(str, shares))}" if shares else ""))
        return 0
    rows = table(a, prs)
    print(show(rows))
    if a.board:
        board(a.board, a.repo, rows)
    first = next((r for _, r in rows if r is not None), None)
    return 0 if first == [] else 1


if __name__ == "__main__":
    sys.exit(main())
