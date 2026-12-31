"""merge-queue: one table that says, for each open PR, whether it can merge now.

Read-only. It asks GitHub (through `gh api`) for each PR's draft state and check runs, and asks the local
clone (through `git merge-tree`, which changes nothing) whether the PR's branch merges cleanly into the base
branch. Two optional guards catch the mistakes that cost the most on 2026-11-30:

  --not-after SHA   the branch must not contain this commit (a commit from before a history rewrite).
  --forbid TEXT     this text must not appear in the commits the PR adds (author, committer, message, diff),
                    e.g. an address that a history rewrite removed.

Usage:
  python queue_status.py OWNER/REPO [PR ...] [--base master] [--not-after SHA] [--forbid TEXT]
                         [--board FILE] [--order] [--train] [--spent] [--merge [--every 60]] [--skip-os macos]
  python queue_status.py --selftest

  --board FILE  also write the table as a Markdown board (one row per PR, the reasons, when it was checked).
  --order       suggest a merge order: each PR's changed files are compared with every other's, and PRs that
                share no file with the rest go first, the most-overlapping last (2026-11-30's rule, by code).
  --train       replay the PRs in the order given, each merged onto the previous ones (on a scratch chain of
                commits: no branch moves), and name the earlier PR behind each conflict. Checked one by one against
                the base, 15 of 16 PRs merged cleanly on 2026-12-04; in sequence, 9 of 16 did.
  --spent       name the PRs that have nothing left to merge: SPENT when merging the PR into the base changes
                nothing (its work is already there), INSIDE #n when merging it into another open PR's head changes
                nothing (that PR carries all of it, by the same commits or by other ones). Those can be closed
                instead of queued: 2 of 36 open PRs on 2026-12-04. A PR is never called inside one that is itself
                spent, and two PRs with the same content are each named inside the other. Exit 1 when any is found.
  --merge       merge the listed PRs in the order given, one at a time: wait for the first to be READY, merge it
                with the sha that was checked, confirm the base branch moved by a merge, then the next. Stops
                (exit 2) on a failed check, a conflict or a guard, so a person fixes that PR first. A job cancelled
                before any runner took it (no runner, no steps) is re-run once per push instead of stopping.

With no PR numbers it lists every open PR, lowest number first. A PR is READY only when it is not a draft,
every check run finished with success (or, with no check runs at all, as now that GitHub Actions runs nothing: the
local gate proved its head's files in this clone), it merges cleanly into the base, and both guards pass. Exit code 0
when the first open PR listed is READY, 1 otherwise, so a loop can wait on it.
"""
from __future__ import annotations

import argparse
import re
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


def job(r: dict) -> str:
    """A check's job name without its matrix: "install (${{ matrix.os }})" and "install (macos-latest)" match."""
    return r["name"].split(" (")[0]


def tally(runs: list[dict]) -> dict[str, int]:
    """Check runs counted by state. ci.yml skips most jobs while a PR is a draft; those skipped runs drop out only once
    a newer check suite (a later workflow run: suite ids only grow) has runs that were not skipped. Until then they
    count, so a PR just marked ready waits for its full run instead of reading READY on the draft run's one success."""
    skipped = [r for r in runs if r.get("conclusion") == "skipped"]
    real = [r for r in runs if r.get("conclusion") != "skipped"]
    # each skipped job must have a run of the same job in a newer suite: another workflow's or app's suite proves nothing
    proven = bool(skipped) and all(any(job(o) == job(r) and o["check_suite"]["id"] > r["check_suite"]["id"]
                                       for o in real) for r in skipped)
    out: dict[str, int] = {}
    for r in runs:
        state = r.get("conclusion") or r.get("status") or "unknown"
        if state == "skipped" and proven:
            continue
        # a cancelled run that a newer suite ran again (the draft run cancelled on "ready", #378) is no blocker
        if state == "cancelled" and any(job(o) == job(r) and o["check_suite"]["id"] > r["check_suite"]["id"]
                                        and o.get("conclusion") != "cancelled" for o in real):
            continue
        out[state] = out.get(state, 0) + 1
    return out


def no_runner(runs: list[dict], job_of, tried: set[str]) -> dict[str, int] | None:
    """The cancelled Actions jobs that never got a runner (no runner name, no steps), by name, with the workflow run
    to re-run; None when any cancelled job did run, is not an Actions job, or was already re-run once for this head
    (#400, 2026-12-16: a macOS job queued 15 min, then cancelled; it tested nothing). A re-run costs no session
    turns; a second stall stops for a person, who may pass --skip-os: the queue never drops a check by itself."""
    real = [r for r in runs if r.get("conclusion") != "skipped"]
    dead = [r for r in runs if r.get("conclusion") == "cancelled" and not any(
        job(o) == job(r) and o["check_suite"]["id"] > r["check_suite"]["id"] and o.get("conclusion") != "cancelled"
        for o in real)]
    out: dict[str, int] = {}
    for r in dead:
        m = re.search(r"/actions/runs/(\d+)/job/(\d+)", r.get("details_url") or "")
        j = job_of(int(m.group(2))) if m and (r.get("app") or {}).get("slug") == "github-actions" else None
        if not j or j.get("runner_name") or j.get("steps") or r["name"] in tried:
            return None
        out[r["name"]] = int(m.group(1))
    return out or None


REFUSED_RERUNS: dict[str, int] = {}   # sha -> how many polls GitHub refused its re-run (the run still had a job going)
REFUSED_RERUN_MAX = 30                 # about half an hour of one-minute polls; then a person looks


def rerun_stalled(repo: str, sha: str, tried: set[str], fetch=None, post=None) -> bool:
    """Re-run the jobs no_runner finds on this sha (each once). True when it asked GitHub to re-run, or GitHub
    refused because another job of that run is still going: the loop then waits and asks again. The refusal raised
    and ended the whole --merge loop (2026-12-23, #494: a macOS job cancelled while Windows still ran)."""
    fetch = fetch or gh
    post = post or (lambda path: run("gh", "api", "-X", "POST", path, check=False).returncode == 0)
    runs = [r for r in fetch(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
            if not any(os_ in r["name"] for os_ in SKIP_OS)]
    stalled = no_runner(runs, lambda jid: fetch(f"repos/{repo}/actions/jobs/{jid}"), tried)
    if not stalled:
        return False
    refused = {rid for rid in sorted(set(stalled.values())) if not post(f"repos/{repo}/actions/runs/{rid}/rerun-failed-jobs")}
    asked = [name for name, rid in stalled.items() if rid not in refused]
    tried.update(asked)
    if asked:
        print(f"RERUN {', '.join(asked)}: cancelled before any runner took it (once per job)", flush=True)
    if refused:
        REFUSED_RERUNS[sha] = REFUSED_RERUNS.get(sha, 0) + 1
        if REFUSED_RERUNS[sha] > REFUSED_RERUN_MAX:
            print(f"RERUN REFUSED {REFUSED_RERUN_MAX} times for {sha[:9]}: a person must re-run it", flush=True)
            return bool(asked)
        print(f"RERUN REFUSED for run {', '.join(map(str, sorted(refused)))} (a job of it still runs): waiting",
              flush=True)
    return True


def checks(repo: str, sha: str) -> dict[str, int]:
    runs = [r for r in gh(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
            if not any(os_ in r["name"] for os_ in SKIP_OS)]
    out = tally(runs)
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


def proved_here(ref: str) -> bool:
    """GitHub Actions runs nothing (2026-12-31): a PR with no check runs is ready only when a local gate (verifyGHM,
    ship.py gate) recorded exactly the tree of its head in this clone's info/ghm-proved.txt (hookkit.prove)."""
    tree = run("git", "rev-parse", "-q", "--verify", f"{ref}^{{tree}}", check=False).stdout.strip()
    where = run("git", "rev-parse", "--path-format=absolute", "--git-path", "info/ghm-proved.txt", check=False).stdout.strip()
    try:
        return bool(tree) and any(line.split(" ", 1)[0] == tree for line in open(where, encoding="utf-8"))
    except OSError:
        return False


def blockers(repo: str, pr: dict, base: str, not_after: str | None, forbid: str | None) -> list[str]:
    """Every reason this PR cannot merge now; empty means READY."""
    ref = pr["head"]["ref"]
    run("git", "fetch", "-q", "origin", base, ref)
    head = f"origin/{ref}"
    reasons = []
    if pr["draft"]:
        reasons.append("draft")
    ci = checks(repo, pr["head"]["sha"])
    if not ci and not proved_here(head):
        reasons.append("no checks, and its files were not proved here (run `python -B workshop/bench/verifyGHM.py` or "
                       "`ship.py gate` on its head)")
    elif set(ci) != {"success"}:
        reasons.append("checks " + " ".join(f"{k}={v}" for k, v in sorted(ci.items())) + waiting(repo, pr["head"]["sha"]))
    merge = run("git", "merge-tree", "--write-tree", "--name-only", f"origin/{base}", head, check=False)
    if merge.returncode != 0:
        files = conflicted(merge.stdout)
        reasons.append("conflicts: " + ", ".join(files[:6]) + (" ..." if len(files) > 6 else ""))
    if not_after and run("git", "merge-base", "--is-ancestor", not_after, head, check=False).returncode == 0:
        reasons.append(f"contains {not_after[:8]} (old history)")
    if forbid and forbid in added_text(f"origin/{base}..{head}"):
        reasons.append("forbidden text in the commits it adds")
    return reasons


def plus_lines(diff: str) -> str:
    """Only the lines a diff adds. 2026-12-04: #178 removed the retired address and was blocked for it, because
    the scan read the removed lines too."""
    out, body = [], False
    for l in diff.splitlines():
        if l.startswith("diff --git ") or l.startswith("diff --cc "):
            body = False                                # a file's header: ---/+++ lines here are names, not content
        elif l.startswith("@@"):
            body = True
        elif body and l.startswith("+"):
            out.append(l[1:])
        elif body and l.startswith(" +") and l[:2] == " +":     # --cc: added by the merge's own resolution
            out.append(l[2:])
        elif body and l.startswith("++"):
            out.append(l[2:])
    return "\n".join(out)


def added_text(rng: str, cwd: str | None = None) -> str:
    """What the commits in rng add: authors, committers, messages and added lines, never removed ones."""
    def g(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", check=True).stdout
    return (g("log", rng, "--format=%ae %ce %B") + g("log", rng, "--format=", "--name-only")
            + plus_lines(g("log", rng, "-p", "--cc", "--format=")))


def conflicted(out: str) -> list[str]:
    """The conflicted files from `git merge-tree --write-tree --name-only` output: tree id, files, blank, messages."""
    tail = out.splitlines()[1:]
    return [line for line in tail[:tail.index("")] if line.strip()] if "" in tail else [l for l in tail if l]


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


def train(tip: str, items: list[tuple[int, str]], files: dict[int, set[str]], cwd: str | None = None
          ) -> list[tuple[int, list[str], list[int]]]:
    """Merge each (PR, ref) onto the chain built so far. Returns (PR, conflicted files, earlier PRs in the
    train that touched those files) per PR; a PR that conflicts is left out of the chain, as a queue would."""
    git = ["git", "-c", "user.name=merge-train", "-c", "user.email=merge-train@localhost"]
    rows, merged = [], []
    for n, ref in items:
        m = subprocess.run(git + ["merge-tree", "--write-tree", "--name-only", tip, ref], cwd=cwd,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        first = (m.stdout.splitlines() or [""])[0]
        if m.returncode not in (0, 1) or not re.fullmatch(r"[0-9a-f]{40,64}", first):   # a missing ref exits 1 too
            rows.append((n, [f"ERROR {(m.stderr.strip().splitlines() or ['git merge-tree failed'])[0]}"], []))
            continue
        if m.returncode == 0:
            tree = m.stdout.splitlines()[0]
            tip = subprocess.run(git + ["commit-tree", tree, "-p", tip, "-p", ref, "-m", f"train #{n}"], cwd=cwd,
                                 capture_output=True, text=True, check=True).stdout.strip()
            merged.append(n)
            rows.append((n, [], []))
        else:
            bad = conflicted(m.stdout)
            rows.append((n, bad, [k for k in merged if files.get(k, set()) & set(bad)]))
    return rows


def spent(base: str, items: list[tuple[int, str]], cwd: str | None = None) -> list[tuple[int, str, list[int]]]:
    """(PR, "spent" | "inside" | "error: ...", the PRs that hold it) for each PR with nothing left to merge.
    A merge that leaves the other side's tree as it was adds nothing; a conflict or any change means work is left."""
    def merged(into: str, ref: str) -> str:
        m = subprocess.run(["git", "merge-tree", "--write-tree", into, ref], cwd=cwd,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        first = (m.stdout.splitlines() or [""])[0]
        if m.returncode == 0 and re.fullmatch(r"[0-9a-f]{40,64}", first):
            return first
        if m.returncode == 1 and re.fullmatch(r"[0-9a-f]{40,64}", first):
            return ""                                                   # a conflict: work is left
        raise ValueError((m.stderr.strip().splitlines() or ["git merge-tree failed"])[0])

    def tree(ref: str) -> str:
        r = subprocess.run(["git", "rev-parse", "--verify", "-q", ref + "^{tree}"], cwd=cwd,
                           capture_output=True, text=True)
        if r.returncode:
            raise ValueError(f"no such ref {ref}")
        return r.stdout.strip()

    rows, live, base_tree = [], [], tree(base)
    for n, ref in items:
        try:
            if merged(base, ref) == base_tree:
                rows.append((n, "spent", []))
            else:
                live.append((n, ref, tree(ref)))
        except ValueError as e:
            rows.append((n, f"error: {e}", []))
    for n, ref, _ in live:
        inside = [m for m, other, t in live if m != n and merged(other, ref) == t]
        if inside:
            rows.append((n, "inside", inside))
    return sorted(rows)


def stacked(n: int, by: list[int], prs: list[dict], base: str) -> str:
    """What an INSIDE row hides: a carrying PR that does not target the base. If it targets this PR's own branch,
    this PR is the one that reaches the base and keeps its slot."""
    head = {p["number"]: p["head"]["ref"] for p in prs}
    to = {p["number"]: p["base"]["ref"] for p in prs}
    notes = []
    for b in by:
        if to.get(b, base) == base:
            continue
        notes.append(f"#{b} targets this PR's branch: #{n} is the one that reaches {base}" if to[b] == head.get(n)
                     else f"#{b} targets {to[b]}, not {base}")
    return "; ".join(notes)


def selftest() -> int:
    """Two PRs that each merge cleanly into the base but not after each other, plus one that is unrelated."""
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        def g(*args: str) -> str:
            return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *args], cwd=d,
                                  capture_output=True, text=True, check=True).stdout.strip()

        def commit(branch: str, name: str, text: str) -> None:
            g("checkout", "-q", "-B", branch, "base")
            with open(f"{d}/{name}", "w", encoding="utf-8") as f:
                f.write(text)
            g("add", name)
            g("commit", "-q", "-m", branch)
        g("init", "-q")
        with open(f"{d}/f.txt", "w", encoding="utf-8") as f:
            f.write("one\n")
        g("add", "f.txt")
        g("commit", "-q", "-m", "base")
        g("branch", "base")
        commit("a", "f.txt", "one from a\n")
        commit("b", "f.txt", "one from b\n")
        commit("c", "g.txt", "other\n")
        alone = [subprocess.run(["git", "merge-tree", "--write-tree", "base", b], cwd=d,
                                capture_output=True).returncode for b in "abc"]
        rows = train(g("rev-parse", "base"), [(1, "a"), (2, "b"), (3, "c"), (4, "nope")],
                     {1: {"f.txt"}, 2: {"f.txt"}, 3: {"g.txt"}}, cwd=d)
        # spent: 5 is a's change made again by another commit; 6 is c plus more; 7 is the base itself; 8 touches
        # a file nothing else holds (work is left); 2 conflicts with 1 and 5 (work is left); 9 is no ref
        commit("a2", "f.txt", "one from a\n")
        g("checkout", "-q", "-B", "c2", "c")
        with open(f"{d}/h.txt", "w", encoding="utf-8") as f:
            f.write("more\n")
        g("add", "h.txt")
        g("commit", "-q", "-m", "c2")
        commit("e", "k.txt", "alone\n")
        gone = spent("base", [(1, "a"), (2, "b"), (3, "c"), (5, "a2"), (6, "c2"), (7, "base"), (8, "e"),
                              (9, "nope")], cwd=d)
    want_gone = [(1, "inside", [5]), (3, "inside", [6]), (5, "inside", [1]), (7, "spent", [])]
    gone_ok = gone[:4] == want_gone and len(gone) == 5 and gone[4][0] == 9 and gone[4][1].startswith("error")
    want = [(1, [], []), (2, ["f.txt"], [1]), (3, [], [])]
    missing = rows[3][1][0].startswith("ERROR") if len(rows) == 4 and rows[3][1] else False
    ok = alone == [0, 0, 0] and rows[:3] == want and missing
    grace = (early_no_checks(["no checks"], 60) and not early_no_checks(["no checks"], NO_CHECKS_GRACE + 1)
             and not early_no_checks(["checks failure=1"], 60)
             and step([], 0) == "merge" and step(["no checks"], 60) == "wait"
             and step(["no checks"], NO_CHECKS_GRACE + 1) == "stop" and step(["checks failure=1"], 60) == "stop"
             and clock("a", 0, "a", 2000) == (0, "a") and clock("a", 0, "b", 2000) == (2000, "b"))
    run_ = lambda suite, c, n="checks (ubuntu)": {"check_suite": {"id": suite}, "conclusion": c,  # noqa: E731
                                                  "status": "completed", "name": n}
    draft_run = [run_(5, "success"), run_(5, "skipped", "install (${{ matrix.os }})"), run_(5, "skipped", "apps (x)")]
    full = [run_(9, "success"), run_(9, "success", "install (macos-latest)"), run_(9, "success", "apps (x)")]
    tallies = (tally(draft_run) == {"success": 1, "skipped": 2}                       # just marked ready: wait
               and tally(draft_run + full) == {"success": 4}                          # full run in: skipped drop
               and tally(draft_run + [run_(9, None)]) == {"success": 1, "completed": 1, "skipped": 2}
               and tally(draft_run + [run_(9, "success", "release (x)")]) == {"success": 2, "skipped": 2}  # other app
               and tally(draft_run + full[:2]) == {"success": 3, "skipped": 2}        # apps not yet rerun
               and tally([run_(5, "success")]) == {"success": 1}
               # #378, 2026-12-14: the draft run was cancelled when the PR was marked ready; a newer run replaces it
               and tally([run_(5, "cancelled")] + full) == {"success": 3}
               and tally([run_(5, "cancelled")]) == {"cancelled": 1})                  # nothing newer: it still blocks
    # #400, 2026-12-16: a macOS job waited 15 min for a runner, was cancelled with 0 steps; re-run it once, then stop
    url = lambda rid, jid: f"https://github.com/o/r/actions/runs/{rid}/job/{jid}"  # noqa: E731
    mac = {**run_(9, "cancelled", "checks (macos)"), "details_url": url(7, 70), "app": {"slug": "github-actions"}}
    ran = {**mac, "name": "checks (win)", "details_url": url(7, 71)}
    jobs = {70: {"runner_name": "", "steps": []}, 71: {"runner_name": "w1", "steps": [{}]}}.get
    stalls = (no_runner(full + [mac], jobs, set()) == {"checks (macos)": 7}
              and no_runner(full + [mac], jobs, {"checks (macos)"}) is None         # stalled twice: a person decides
              and no_runner(full + [mac, ran], jobs, set()) is None                  # one ran and was cancelled: stop
              and no_runner(full, jobs, set()) is None
              and no_runner([{**mac, "app": {"slug": "other"}}], jobs, set()) is None)
    ok = ok and stalls
    # #494, 2026-12-23: GitHub refused the re-run while the run's Windows job still ran; that ended the loop
    pages = {"check-runs": {"check_runs": full + [mac]}}
    fake = lambda path: pages["check-runs"] if "check-runs" in path else jobs(int(path.rsplit("/", 1)[1]))  # noqa: E731
    tried_: set = set()
    REFUSED_RERUNS.clear()
    waits = rerun_stalled("o/r", "s1", tried_, fake, lambda path: False) and not tried_   # refused: wait, ask again
    waits = waits and rerun_stalled("o/r", "s1", tried_, fake, lambda path: True) and tried_ == {"checks (macos)"}
    REFUSED_RERUNS["s2"] = REFUSED_RERUN_MAX
    waits = waits and not rerun_stalled("o/r", "s2", set(), fake, lambda path: False)       # refused too long: stop
    stalls = stalls and waits
    ok = ok and waits
    ok = ok and tallies
    ok = ok and grace and gone_ok
    # #448/#464, 2026-12-18: "#448 INSIDE #464" read as "448 needs no slot", but 464's base was 448's branch
    pr_ = lambda n, head, to: {"number": n, "head": {"ref": head}, "base": {"ref": to}}  # noqa: E731
    stack = [pr_(448, "fermi", "master"), pr_(464, "carson", "fermi"), pr_(9, "x", "release"), pr_(5, "y", "master")]
    ok = ok and (stacked(448, [464], stack, "master") == "#464 targets this PR's branch: #448 is the one that reaches master"
                 and stacked(448, [9], stack, "master") == "#9 targets release, not master"
                 and stacked(448, [5], stack, "master") == "" and stacked(448, [77], stack, "master") == "")
    print("QUEUE_STATUS SELFTEST " + ("PASS" if ok else f"FAIL alone={alone} rows={rows} grace={grace} "
                                                        f"spent={gone} tallies={tallies} stalls={stalls}"))
    return 0 if ok else 1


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


NO_CHECKS_GRACE = 15 * 60


def early_no_checks(reasons: list[str], waited: float) -> bool:
    """'no checks' right after a push is GitHub still registering the runs: wait it out for 15 min, then stop."""
    return "no checks" in reasons and waited < NO_CHECKS_GRACE


def clock(head: str | None, seen: float, sha: str, now: float) -> tuple[float, str]:
    """The grace counts from when the loop first saw this head sha, not from the loop's start."""
    return (seen, head) if sha == head else (now, sha)


def step(reasons: list[str], waited: float) -> str:
    """merge / wait / stop for one look at a PR; waited = seconds since the loop first saw this head sha.
    A repo with no CI at all also waits the 15 min before the stop (cheap; GithubMaster runs CI)."""
    if not reasons:
        return "merge"
    if early_no_checks(reasons, waited):
        return "wait"
    return "stop" if any(word in r for r in reasons for word in STOP) else "wait"


def merge_one(a, n: int) -> int:
    """Wait for PR n to be READY, then merge it. 0 merged (or already merged), 2 stopped."""
    first_seen, head, tried = time.monotonic(), None, set()
    while True:
        pr = gh(f"repos/{a.repo}/pulls/{n}")
        if pr["head"]["sha"] != head:
            tried = set()                       # a new push gets its own one re-run per stalled job
        first_seen, head = clock(head, first_seen, pr["head"]["sha"], time.monotonic())
        if pr["state"] != "open":
            print(f"#{n} already {'merged' if pr.get('merged_at') else 'CLOSED: skipped'}", flush=True)
            return 0
        reasons = blockers(a.repo, pr, a.base, a.not_after, a.forbid)
        stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        print(f"{stamp} #{n} {'READY' if not reasons else 'WAIT ' + '; '.join(reasons)}", flush=True)
        what = step(reasons, time.monotonic() - first_seen)
        if what == "merge":
            sha = pr["head"]["sha"]
            res = json.loads(run("gh", "api", "-X", "PUT", f"repos/{a.repo}/pulls/{n}/merge",
                                 "-f", "merge_method=merge", "-f", f"sha={sha}").stdout)
            print(f"#{n} merged={res.get('merged')} {res.get('sha', '')[:8]}", flush=True)
            time.sleep(5)
            act = gh(f"repos/{a.repo}/activity?ref=refs/heads/{a.base}&per_page=1")
            kind = act[0]["activity_type"] if act else "none"
            print(f"{a.base}: {kind} {act[0]['after'][:8] if act else ''}", flush=True)
            return 0 if res.get("merged") and kind == "pr_merge" else 2
        only_cancelled = not any(w in r for r in reasons for w in STOP if w != "cancelled")
        if what == "stop" and only_cancelled and rerun_stalled(a.repo, head, tried):
            time.sleep(a.every)
            continue
        if what == "stop":                      # 2026-12-04: a loop started right after a push saw "no checks"
            print(f"STOP at #{n}: a person must fix it" + (
                f" ({', '.join(sorted(tried))} got no runner twice: re-run it, or pass --skip-os to merge without it)"
                if tried and only_cancelled else ""), flush=True)
            return 2
        time.sleep(a.every)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    ap.add_argument("repo", help="OWNER/REPO")
    ap.add_argument("prs", nargs="*", type=int, help="PR numbers in queue order (default: all open)")
    ap.add_argument("--base", default="master")
    ap.add_argument("--not-after", help="a commit the branch must not contain")
    ap.add_argument("--forbid", help="text the PR's added commits must not contain")
    ap.add_argument("--board", help="also write a Markdown board to this file")
    ap.add_argument("--order", action="store_true", help="suggest a merge order by shared files")
    ap.add_argument("--train", action="store_true", help="replay the PRs in order, each onto the ones before")
    ap.add_argument("--spent", action="store_true", help="name the PRs with nothing left to merge")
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
    if a.spent:
        open_ = [p for p in prs if p["state"] == "open"]
        run("git", "fetch", "-q", "origin", a.base, *[p["head"]["ref"] for p in open_])
        rows_s = spent(f"origin/{a.base}", [(p["number"], f"origin/{p['head']['ref']}") for p in open_])
        for n, what, by in rows_s:
            note = stacked(n, by, open_, a.base) if what == "inside" else ""
            print(f"#{n:<5} " + ("SPENT   merging it changes nothing: its work is already in " + a.base
                                 if what == "spent" else
                                 f"INSIDE  #{', #'.join(map(str, by))} carr{'ies' if len(by) == 1 else 'y'} all of it"
                                 + (f" ({note})" if note else "")
                                 if what == "inside" else what.upper()))
        print(f"SPENT {len(rows_s)}/{len(open_)} open PRs have nothing left to merge")
        return 1 if rows_s else 0
    if a.train:
        open_ = [p for p in prs if p["state"] == "open"]
        run("git", "fetch", "-q", "origin", a.base, *[p["head"]["ref"] for p in open_])
        tip = run("git", "rev-parse", f"origin/{a.base}").stdout.strip()
        files = {p["number"]: files_of(a.base, p) for p in open_}
        rows_t = train(tip, [(p["number"], f"origin/{p['head']['ref']}") for p in open_], files)
        for n, bad, by in rows_t:
            if bad and bad[0].startswith("ERROR"):
                print(f"#{n:<5} {bad[0]}")
                continue
            print(f"#{n:<5} " + ("ok" if not bad else "CONFLICT " + ", ".join(bad[:6])
                                 + (f"  (after #{', #'.join(map(str, by))}, which touched them)" if by
                                    else "  (with the base)")))
        clean = sum(1 for _, bad, _ in rows_t if not bad)
        print(f"TRAIN {clean}/{len(rows_t)} merge in this order")
        return 0 if clean == len(rows_t) else 1
    rows = table(a, prs)
    print(show(rows))
    if a.board:
        board(a.board, a.repo, rows)
    first = next((r for _, r in rows if r is not None), None)
    return 0 if first == [] else 1


if __name__ == "__main__":
    sys.exit(main())
