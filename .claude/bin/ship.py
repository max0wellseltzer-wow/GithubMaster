"""ship: the save-and-ship cycle a session does by hand, done by code. A model is asked twice at most: the commit
message when none is given, and whether a red CI job is a flake. Everything else is git and GitHub's REST API.
Where GitHub shows no check at all (GitHub Actions runs nothing on Max's account since 2026-12-31), the proof is local:
`gate` records the tree it passed on (hookkit.prove), and `look` calls the PR READY only when its head holds exactly
that tree; with none recorded it says STOP and names `ship.py gate`.

    python .claude/bin/ship.py all [-m MSG] [--trailer T]... FILE...   save, sync, gate (once, after the merge), push, pr, look
    python .claude/bin/ship.py gate                                   the repo's gate command (ship.json "gate")
    python .claude/bin/ship.py save [-m MSG] [--trailer T]... FILE... stage the named files, commit
    python .claude/bin/ship.py sync                                   merge the base branch in when behind
    python .claude/bin/ship.py push                                   push, retrying, merging a moved remote branch
    python .claude/bin/ship.py pr [--title T] [--body B]              the branch's open PR, or a new one, ready for review
    python .claude/bin/ship.py look                                   one look at the PR's checks (never waits)
    python ship.py --selftest

Why: in 192 carded sessions (workshop/vaults/sessions/cards, mined 2026-12-13) the routines done by hand most were
run the gate before saying done (71 cards), watch CI and PRs (50), commit and push after a Stop-hook nag (42),
merge master into a branch to unstick CI (16), re-run failed jobs (17), fix conflicts in generated files (22).
Each took turns of a large model. Here they are one command; the session reads one line per step.

The last line says what is next, and the exit code says the same:
    SHIP READY: <url>             every check green. This never merges; a session merges when Max asks, before CI
                                  when it recommends an immediate merge, or on READY (merge-self).                        exit 0
    SHIP WAITING: <what>          checks still running or skipped on a draft, or a flake or a job that never got a runner re-run
                                  once. Look again later.                                                  exit 0
    SHIP STOP: <why>              a person or a real fix is needed; the lines above say which.             exit 2
Green is a check that passed or ended neutral; a skipped one is counted apart, and holds a draft at WAITING. One that ended any other way without failing (cancelled,
action_required, stale) did not run: the text says how many and names them, and the PR is never READY with one. A
cancelled Actions job that no runner ever took (no runner name, no step: a runner shortage, not code) is re-run once
and the look is WAITING; cancelled again, or any other, is STOP. On 2026-12-25 a PR with 14 checks passed and one
cancelled unassigned read "15 checks green".
Never waits or polls: one look per call (a session is woken by PR events instead).

Settings, all optional, in <repo>/.claude/ship.json:
    {"gate": "python -B workshop/bench/verifyGHM.py",      the command that must pass first (none: gate skipped)
     "regen": {"workshop/maps/PIECES.md": "python -B workshop/bench/benchGHM.py --map"},
                                                            generated files: a merge conflict in one takes the base
                                                            side and reruns the command, instead of stopping
     "trailers": ["Co-Authored-By: ..."]}                   added to every commit ship makes
Rules kept: never on the base branch; never merges a PR; never force-pushes; a failed CI run is re-run once at most
(remembered in the git folder, ship.json); a red job judged REAL, or no model to judge, stops. A re-run GitHub does
not take is never counted as that one: WAITING while another job of the run is still going, else STOP.
State: <git folder>/ship.json. Cost: 0 to 2 small-model calls (hookkit.ask), about 2,000 tokens each. Not yet
measured against a session doing the same by hand.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)] + [str(p / "kits") for p in Path(__file__).resolve().parents
                                                         if p.name == "loadout"][:1]
import hookkit  # noqa: E402

gh = hookkit.gh            # a selftest replaces these names, not hookkit's
ask = hookkit.ask
sleep = time.sleep
STATE = "ship.json"
FAILED = ("failure", "timed_out", "startup_failure")
GREEN = ("success", "neutral", "skipped")
UNRUN = "did not run"      # look's words for a check that ended neither green nor failed; the factory's look reads them
SUBJECT = ("Write the git commit message for this change: one subject line in the imperative, under 72 characters, "
           "then optionally a blank line and at most 3 short lines. Plain text: no quotes, no markdown, no trailers.")
JUDGE = ("You read the end of a failed CI job's log. Answer with one line: 'FLAKE: <reason>' when the failure is "
         "the runner, the network, a timeout or a service outage that a re-run would likely pass, else "
         "'REAL: <the failing test or error>'.")


class Stop(Exception):
    """A step that needs a person or a real fix. Its text is the SHIP STOP line."""


def say(text: str) -> None:
    print(f"ship: {text}", flush=True)


def run(top: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    env = {k: v for k, v in __import__("os").environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(list(args), cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)
    if check and done.returncode:
        raise Stop(f"`{' '.join(args)}` failed: {(done.stderr or done.stdout).strip()[-400:]}")
    return done


def git(top: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    return run(top, "git", *args, check=check)


def settings(top: Path) -> dict:
    try:
        got = json.loads((top / ".claude" / "ship.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def folder_remote(url: str) -> bool:
    """Is this remote a folder, not a server? Git's own rule: file://, a drive (C:\\, C:/) or any backslash, and with no
    scheme, no colon before the first slash (host:owner/repo is ssh). The one place that tells the two apart."""
    if "://" in url:
        return url.lower().startswith("file://")
    return bool(url) and ("\\" in url or bool(re.match(r"[A-Za-z]:/", url)) or ":" not in url.split("/")[0])


def origin_slug(url: str):
    """(owner, repo) from a remote URL, or None. A folder names no GitHub repo, whatever its last two parts are. (From
    2026-12-14 to 2026-12-26 one was read as owner/repo, Windows paths too: only the selftests leaned on that, with a
    bare repo on disk as their GitHub. They replace `origin_url` now.)"""
    found = None if folder_remote(url) else re.search(r"[:/]([^/:]+)/([^/]+?)(?:\.git)?/?$", url)
    return (found.group(1), found.group(2)) if found else None


def origin_url(top: Path) -> str:
    return git(top, "remote", "get-url", "origin").stdout.strip()


def slug(top: Path) -> tuple[str, str]:
    url = origin_url(top)
    found = origin_slug(url)
    if not found:
        raise Stop(f"origin's URL names no GitHub owner/repo: {url!r}")
    return found


def api(path: str, *fields: str, method: str = "GET"):
    out = gh(["api", "-X", method, path, *fields])
    try:
        return json.loads(out) if out.strip() else None
    except ValueError:
        return None


def post(path: str) -> bool:
    """Whether GitHub took a POST that may answer with no body (a re-run). `gh` gives "" for a refusal and for an empty
    answer alike; asked to include the status line, it prints `HTTP/... 201` first, so "" is left to mean refused or
    out of reach (gh 2.89, 2026-12-26: a 404 with the flag exits 1). `--include=true` as one word: the stand-ins for
    gh in this selftest and in factory_land.py read every word after the path as key=value."""
    return bool(gh(["api", "-X", "POST", path, "--include=true"]))


def branch(top: Path) -> str:
    name = git(top, "branch", "--show-current").stdout.strip()
    if not name:
        raise Stop("not on a branch (detached HEAD)")
    return name


def base(top: Path) -> str:
    got = {} if folder_remote(origin_url(top)) else api(f"repos/{'/'.join(slug(top))}") or {}
    if got.get("default_branch"):
        return got["default_branch"]
    head = git(top, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").stdout.strip()
    return head.split("/", 1)[1] if "/" in head else "master"


def guard(top: Path, trunk: str = "") -> str:
    name = branch(top)
    if name in ("master", "main", trunk or base(top)):
        raise Stop(f"on the base branch {name!r}: ship works on a session branch only")
    return name


# ---------------------------------------------------------------- steps

def gate(top: Path) -> None:
    command = settings(top).get("gate")
    if not command:
        say("gate     none set (.claude/ship.json \"gate\"), skipped")
        return
    tree = hookkit.work_tree(top)      # the files the gate proves: recorded after only if they are still these
    done = subprocess.run(command, shell=True, cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    tail = (done.stdout + done.stderr).strip().splitlines()[-15:]
    if done.returncode:
        for line in tail:
            print("    " + line)
        raise Stop(f"the gate failed (`{command}`, exit {done.returncode}): fix what it names, then ship again")
    say(f"gate     passed ({tail[-1] if tail else command})")
    if tree and hookkit.work_tree(top) == tree:     # a file changed while it ran: that tree was not proved
        hookkit.prove(top, command)   # the local proof look reads where GitHub runs no check (no Actions, 2026-12-31)
    else:
        say("gate     passed, but the files changed while it ran: no proof recorded (run the gate again)")


def save(top: Path, files: list, message: str = "", trailers: tuple = ()) -> None:
    guard(top)
    if not files:
        raise Stop("save needs the files to commit, by name (nothing is added by -A)")
    missing = [f for f in files if not (top / f).exists() and not git(top, "ls-files", "--error-unmatch", f).returncode == 0]
    if missing:
        raise Stop(f"no such file: {', '.join(missing)}")
    git(top, "add", "--", *files, check=True)
    if not git(top, "diff", "--cached", "--name-only").stdout.strip():
        say("save     nothing staged changed; no commit")
        return
    if not message:
        diff = git(top, "diff", "--cached", "--stat").stdout + git(top, "diff", "--cached").stdout[:6000]
        message = (ask(diff, SUBJECT) or "").strip().strip("`").strip()
        if not message:
            names = git(top, "diff", "--cached", "--name-only").stdout.split()
            message = f"Update {', '.join(Path(n).name for n in names[:4])}" + (" and more" * (len(names) > 4))
    trailers = list(trailers) + list(settings(top).get("trailers") or [])
    if trailers:
        message = message.rstrip() + "\n\n" + "\n".join(trailers)
    git(top, "commit", "-q", "-m", message, check=True)
    say(f"save     {git(top, 'log', '-1', '--format=%h %s').stdout.strip()}")


def regen_merge(top: Path, theirs: str) -> None:
    """Merge `theirs` in. Conflicts only in generated files (ship.json "regen") are settled by taking `theirs`
    side and rerunning their commands; any other conflict aborts the merge and stops."""
    done = git(top, "merge", "--no-edit", theirs)
    if done.returncode == 0:
        return
    conflicted = git(top, "diff", "--name-only", "--diff-filter=U").stdout.split()
    if not conflicted:
        git(top, "merge", "--abort")
        raise Stop(f"merging {theirs} failed: {(done.stderr or done.stdout).strip()[-300:]}")
    regen = settings(top).get("regen") or {}
    hand = [f for f in conflicted if f not in regen]
    if hand:
        git(top, "merge", "--abort")
        raise Stop(f"merging {theirs} conflicts in {', '.join(hand)}: settle these by hand, then ship again")
    for f in conflicted:
        git(top, "checkout", "--theirs", "--", f, check=True)
    for command in dict.fromkeys(regen[f] for f in conflicted):
        made = subprocess.run(command, shell=True, cwd=str(top), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if made.returncode:
            git(top, "merge", "--abort")
            raise Stop(f"`{command}` failed while settling a generated file: {made.stderr.strip()[-300:]}")
    git(top, "add", "--", *conflicted, check=True)
    git(top, "commit", "-q", "--no-edit", check=True)
    say(f"merge    {theirs}: regenerated {', '.join(conflicted)}")


def sync(top: Path) -> bool:
    """Merge the base branch in when behind. True when something was merged (so the gate must run again)."""
    guard(top)
    target = base(top)
    # Both must answer, or this stops: a fetch that failed left a count that failed too, read as 0, and sync said
    # "up to date" with origin one commit ahead (2026-12-26). The gate then ran on a stale base.
    git(top, "fetch", "-q", "origin", target, check=True)
    # What the fetch brought is FETCH_HEAD. A clone that follows every branch has the same commit as origin/<target>,
    # and that name is used, as before, in the merge commit and in what is said. A clone that follows one branch
    # (--single-branch) has no such name, or an old one: sync stopped there with the fetch done, or counted against
    # the old one and said "up to date".
    theirs = f"origin/{target}"
    if git(top, "rev-parse", "-q", "--verify", theirs).stdout != git(top, "rev-parse", "FETCH_HEAD", check=True).stdout:
        theirs = "FETCH_HEAD"
    behind = git(top, "rev-list", "--count", f"HEAD..{theirs}", check=True).stdout.strip() or "0"
    if behind == "0":
        say(f"sync     up to date with {target}")
        return False
    regen_merge(top, theirs)
    say(f"sync     merged {behind} commit(s) of {target}")
    return True


def push(top: Path, trunk: str = "") -> None:
    """trunk: the base branch, when the caller knows it; then GitHub is not asked for it."""
    name = guard(top, trunk)
    for wait in (0, 2, 4, 8, 16):
        sleep(wait)
        done = git(top, "push", "-u", "origin", name)
        text = done.stderr + done.stdout
        if done.returncode == 0:
            say(f"push     {name} -> origin")
            return
        if "rejected" in text or "fetch first" in text or "non-fast-forward" in text:
            git(top, "fetch", "-q", "origin", name, check=True)
            regen_merge(top, "FETCH_HEAD")
            say(f"push     origin/{name} had commits this checkout lacked: merged them, pushing again")
            continue
        # An HTTP 403 is the server's answer, not a network error, though git words it "unable to access": it was tried
        # five times over 30 s and git's own line was dropped (2026-12-26). The same for a 401 with nobody to ask for
        # a name: git says "could not read Username". (A 404 reads "repository not found": refused by the words below.)
        low = text.lower()
        if re.search(r"error: 403\b|could not read (username|password)", low) or not any(
                word in low for word in ("could not", "timed out", "connection", "unable", "rpc", "reset")):
            raise Stop(f"push refused: {text.strip()[-300:]}")
    raise Stop(f"push failed 5 times on network errors: {text.strip()[-300:]}")


def pr(top: Path, title: str = "", body: str = "") -> dict:
    name = guard(top)
    owner, repo = slug(top)
    open_ = api(f"repos/{owner}/{repo}/pulls?head={owner}:{name}&state=open")
    if open_:
        say(f"pr       #{open_[0]['number']} already open: {open_[0]['html_url']}")
        return open_[0]
    log = git(top, "log", "--format=%s", f"origin/{base(top)}..HEAD").stdout.splitlines()
    title = title or (log[-1] if log else name)
    body = body or "\n".join(f"- {line}" for line in reversed(log[:30]))
    made = api(f"repos/{owner}/{repo}/pulls", "-f", f"title={title}", "-f", f"head={name}", "-f",
               f"base={base(top)}", "-f", f"body={body}", method="POST")
    if not made or "number" not in made:
        raise Stop("GitHub did not open the PR (gh missing, no access, or nothing to compare)")
    say(f"pr       #{made['number']} opened, ready for review: {made['html_url']}")
    return made


def judge(owner: str, repo: str, run: dict) -> str:
    job = re.search(r"/job/(\d+)", run.get("details_url") or "")
    log = gh(["api", f"repos/{owner}/{repo}/actions/jobs/{job.group(1)}/logs"]) if job else ""
    answer = (ask(log[-4000:] or run.get("name", ""), JUDGE) or "").strip() if log else ""
    return answer.splitlines()[0] if answer else ""


def live(runs: list) -> list:
    """The check runs that still count: a cancelled run drops out once a newer check suite has run the same job to
    another end (the draft run GitHub cancels when a PR is marked ready; queue_status.py's rule, the same job name
    whatever its matrix)."""
    suite = lambda r: (r.get("check_suite") or {}).get("id") or 0                                   # noqa: E731
    job = lambda r: (r.get("name") or "").split(" (")[0]                                            # noqa: E731
    return [r for r in runs if not (r.get("conclusion") == "cancelled" and any(
        job(o) == job(r) and suite(o) > suite(r) and o.get("conclusion") not in ("cancelled", "skipped") for o in runs))]


def unrun(runs: list) -> list:
    """The completed check runs that neither passed nor failed: cancelled, action_required, stale, or a conclusion
    GitHub adds later. Not green, and not a failure a log can explain."""
    return [r for r in runs if r.get("status") == "completed" and r.get("conclusion") not in GREEN + FAILED]


def missed(runs: list) -> str:
    """The words for the unrun checks: how many of how many, and which. Empty when there are none."""
    odd = unrun(runs)
    names = ", ".join(f"{r.get('name', 'a check')}: {r.get('conclusion') or 'no conclusion'}" for r in odd[:4])
    return f"{len(odd)} of {len(runs)} checks {UNRUN} ({names}{', ...' if len(odd) > 4 else ''})" if odd else ""


def unmanned(owner: str, repo: str, run: dict) -> str:
    """The workflow run id of a cancelled Actions job that no runner ever took (no runner name, no step): the one kind
    of unrun check a re-run can settle. Empty for any other, and when GitHub does not say."""
    ids = re.search(r"/actions/runs/(\d+)/job/(\d+)", run.get("details_url") or "")
    if not ids or run.get("conclusion") != "cancelled" or (run.get("app") or {}).get("slug") != "github-actions":
        return ""
    job = api(f"repos/{owner}/{repo}/actions/jobs/{ids.group(2)}")
    return "" if not isinstance(job, dict) or job.get("runner_name") or job.get("steps") else ids.group(1)


def look(top: Path, rerun: bool = True) -> tuple[str, str]:
    """One look at the PR's checks. Returns (READY|WAITING|STOP, text). rerun=False: the caller knows the one re-run
    for this head is spent (the factory's ledger outlives this checkout's memory), so a flake or an unassigned job stops."""
    name = guard(top)
    owner, repo = slug(top)
    open_ = api(f"repos/{owner}/{repo}/pulls?head={owner}:{name}&state=open")
    if not open_:
        return "STOP", "no open PR for this branch: run `ship.py pr`"
    url, sha = open_[0]["html_url"], open_[0]["head"]["sha"]
    if git(top, "rev-parse", "HEAD").stdout.strip() != sha:
        return "WAITING", f"GitHub's PR head is {sha[:8]}, not this checkout's HEAD: push first, or wait for it"
    runs = live((api(f"repos/{owner}/{repo}/commits/{sha}/check-runs?per_page=100") or {}).get("check_runs") or [])
    if not runs:                    # GitHub Actions runs nothing (2026-12-31): the local gate is the proof
        if hookkit.proved(top, sha):
            return "READY", f"no GitHub checks; the local gate passed on exactly these files ({sha[:8]}): {url}"
        if not settings(top).get("gate"):
            return "WAITING", f"no checks on {sha[:8]} yet ({url}), and no gate in .claude/ship.json to prove it here"
        return "STOP", (f"no GitHub checks on {sha[:8]} and the local gate has not passed on these files: run "
                        f"`ship.py gate` (it records the proof), then look again ({url})")
    pending = [r["name"] for r in runs if r.get("status") != "completed"]
    failed = [r for r in runs if r.get("conclusion") in FAILED]
    odd, miss = unrun(runs), missed(runs)
    if not failed and pending:      # GitHub refuses to re-run a run that still has a job going: the unrun ones wait too
        return "WAITING", f"{len(pending)} of {len(runs)} checks still running ({', '.join(pending[:4])})" + f"; {miss}" * bool(odd)
    if not failed and not odd:
        skipped = sum(r.get("conclusion") == "skipped" for r in runs)
        text = f"{len(runs) - skipped} checks green" + (f", {skipped} skipped" if skipped else "")
        if skipped and open_[0].get("draft"):
            return "WAITING", f"{text}: the full check runs once the draft is marked ready for review: {url}"
        if skipped == len(runs):
            return "WAITING", f"no checks ran on {sha[:8]}: all {skipped} were skipped ({url})"     # "no checks": factory.land reads it
        return "READY", f"{text}: {url}"
    memo = hookkit.load(top, STATE, {})
    reruns = memo.setdefault("reruns", [])
    for bad in failed:
        verdict = judge(owner, repo, bad)
        say(f"red      {bad['name']}: {verdict or 'no log or no model to judge it'}")
        run_id = re.search(r"/actions/runs/(\d+)", bad.get("details_url") or "")
        if not verdict.startswith("FLAKE") or not run_id or (bad.get("app") or {}).get("slug") != "github-actions":
            return "STOP", f"{bad['name']} failed and is not a known flake: read {bad.get('details_url') or url}"
        if run_id.group(1) in reruns or not rerun:
            return "STOP", f"{bad['name']} failed again after one re-run: treat it as real ({bad.get('details_url')})"
        # Only a re-run GitHub took is said and remembered: a refused one was written down as spent, and the next look
        # called a run that never ran again "failed again after one re-run" (2026-12-26).
        if not post(f"repos/{owner}/{repo}/actions/runs/{run_id.group(1)}/rerun-failed-jobs"):
            if pending:         # the refusal GitHub gives while another job of the run is going: nothing is spent
                return "WAITING", (f"{bad['name']} looks like a flake, but GitHub re-runs nothing while a job is still "
                                   f"running ({', '.join(pending[:4])}): look again later ({url})")
            return "STOP", (f"GitHub did not take the re-run of run {run_id.group(1)} ({bad['name']}): re-run it by "
                            f"hand, or look again ({bad.get('details_url') or url})")
        reruns.append(run_id.group(1))
        hookkit.save(top, STATE, memo)
        say(f"rerun    run {run_id.group(1)} (once; a second failure stops)")
    if failed:
        return "WAITING", f"flaky job(s) re-run once: look again later ({url})"
    stalled: list = []                           # the workflow runs whose job no runner ever took
    for idle in odd:
        run_id = unmanned(owner, repo, idle)
        if not run_id:
            return "STOP", f"{miss}: not green, and no re-run of ship's will settle it; re-run it or decide by hand ({url})"
        if run_id in reruns or not rerun:
            return "STOP", f"{miss}: no runner took it, again after one re-run; a person decides ({url})"
        stalled += [run_id] * (run_id not in stalled)
    for run_id in stalled:
        if not post(f"repos/{owner}/{repo}/actions/runs/{run_id}/rerun-failed-jobs"):
            hookkit.save(top, STATE, memo)       # the re-runs GitHub did take stay remembered; this one is not spent
            return "STOP", f"{miss}: no runner took it, and GitHub did not take the re-run of run {run_id}; re-run it by hand ({url})"
        reruns.append(run_id)
        say(f"rerun    run {run_id} (once; no runner took its job)")
    hookkit.save(top, STATE, memo)
    return "WAITING", f"{miss}: no runner took it, re-run once: look again later ({url})"


def merge_watchers() -> set:
    """PR numbers that a running `queue_status.py ... --merge` loop is waiting on (Linux /proc; elsewhere none)."""
    found: set = set()
    for cmd in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            words = cmd.read_bytes().decode("utf-8", "replace").split("\0")
        except OSError:
            continue
        if any(w.endswith("queue_status.py") for w in words) and "--merge" in words:
            found |= {int(w) for w in words if w.isdigit()}
    return found


def ci_nudge(top: Path, hook: dict, watchers=merge_watchers) -> str:
    """Stop hook (`ship.py --stop`): the reason to send the session back, or "" to let it stop.
    Max, 2026-12-14: "We have to make using tools to get this stuff checked always, not just when I have to beg".
    A non-draft open PR of this branch whose CI is red, or is running, green or short of a check that did not run with
    no merge loop on it, sends the session back once per PR head and state. Drafts are work in progress: silent.
    Never on a turn already sent back."""
    if hook.get("stop_hook_active"):
        return ""
    try:
        name = branch(top)
        owner, repo = slug(top)
    except Stop:
        return ""
    if name in ("master", "main"):
        return ""
    open_ = api(f"repos/{owner}/{repo}/pulls?head={owner}:{name}&state=open") or []
    if not open_ or open_[0].get("draft"):
        return ""
    n, sha = open_[0]["number"], open_[0]["head"]["sha"]
    runs = live((api(f"repos/{owner}/{repo}/commits/{sha}/check-runs?per_page=100") or {}).get("check_runs") or [])
    failed = [r for r in runs if r.get("conclusion") in FAILED]
    state = ("red" if failed else "running" if any(r.get("status") != "completed" for r in runs)
             else "unrun" if unrun(runs) else "green" if runs or hookkit.proved(top, sha) else "unproved")
    memo = hookkit.load(top, STATE, {})
    key = f"{n}:{sha}:{state}"
    if key in memo.get("nudged", []) or (state != "red" and n in watchers()):
        return ""
    memo["nudged"] = (memo.get("nudged", []) + [key])[-50:]
    hookkit.save(top, STATE, memo)
    loop = (f"python -B .claude/skills/merge-queue/queue_status.py {owner}/{repo} {n} --merge"
            if (top / ".claude" / "skills" / "merge-queue" / "queue_status.py").is_file() else "")
    start = (f"start `{loop}` as a BACKGROUND task (it merges on READY and wakes you on red), then go on"
             if loop else "merge it when every check is green")
    if state == "red":
        return (f"PR #{n}: {', '.join(r['name'] for r in failed[:3])} failed on {sha[:8]}. Read the job log "
                f"({failed[0].get('details_url') or open_[0]['html_url']}), fix the root cause, push, then {start}.")
    if state == "unrun":        # the merge loop re-runs an unassigned job itself; with none on it, look does, once
        return (f"PR #{n}: {missed(runs)} on {sha[:8]}, so its CI is not green. Run `python .claude/bin/ship.py look`: it "
                f"re-runs a job no runner took, once, and says STOP for one a person must settle ({open_[0]['html_url']}).")
    if state == "unproved":     # no GitHub check runs at all (no Actions): the local gate is the proof
        return (f"PR #{n} has no checks on GitHub and the local gate has not passed on {sha[:8]}'s files: run "
                f"`python .claude/bin/ship.py gate` (it records the proof), then {start}.")
    return f"PR #{n} is ready and its CI is {state}, but nothing is merging it: {start}."


def everything(top: Path, files: list, message: str, trailers: tuple) -> tuple[str, str]:
    if files:
        save(top, files, message, trailers)   # a local commit only: nothing leaves the checkout before the gate
    sync(top)
    gate(top)            # once, after the merge, so it sees the base's code too (gate-then-merge missed 86 commits
    push(top)            # live on 2026-12-13, and gating twice cost a second ~1.5 min run)
    pr(top)
    return look(top)


# ---------------------------------------------------------------- command line

def main(argv: list) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv == ["--selftest"]:
        return selftest()
    if argv == ["--stop"]:
        try:
            hook = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            hook = {}
        top = Path(git(Path(hook.get("cwd") or Path.cwd()), "rev-parse", "--show-toplevel").stdout.strip() or ".")
        why = ci_nudge(top, hook if isinstance(hook, dict) else {})
        if why:
            print(json.dumps(hookkit.block(why)))
        return 0
    verb, rest = argv[0], argv[1:]
    message, title, body, trailers, files = "", "", "", [], []
    while rest:
        word = rest.pop(0)
        if word in ("-m", "--title", "--body", "--trailer") and rest:
            value = rest.pop(0)
            if word == "-m":
                message = value
            elif word == "--title":
                title = value
            elif word == "--body":
                body = value
            else:
                trailers.append(value)
        else:
            files.append(word)
    top = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip() or ".")
    try:
        if verb == "all":
            state, text = everything(top, files, message, tuple(trailers))
        elif verb == "look":
            state, text = look(top)
        else:
            steps = {"gate": lambda: gate(top), "save": lambda: save(top, files, message, tuple(trailers)),
                     "sync": lambda: sync(top), "push": lambda: push(top), "pr": lambda: pr(top, title, body)}
            if verb not in steps:
                print(__doc__)
                return 2
            steps[verb]()
            return 0
    except Stop as why:
        state, text = "STOP", str(why)
    print(f"SHIP {state}: {text}")
    return 2 if state == "STOP" else 0


# ---------------------------------------------------------------- selftest

def selftest() -> int:
    import os
    import tempfile
    global gh, ask, sleep, git, origin_url
    bad: list = []
    bad += [f"origin_slug misread {u!r}" for u, want in (("git@github.com:me/proj.git", ("me", "proj")),
                                                       ("https://github.com/me/proj", ("me", "proj")),
                                                       ("ssh://git@github.com:22/me/proj.git", ("me", "proj")),
                                                       ("work:me/proj.git", ("me", "proj")),
                                                       ("http://127.0.0.1:4100/git/me/proj", ("me", "proj")),
                                                       ("/tmp/x/line/origin.git", None), ("../line/origin.git", None),
                                                       ("line/origin", None), ("file:///tmp/line/origin.git", None),
                                                       ("C:\\T\\o\\me\\proj.git", None), ("C:/T/me/proj.git", None),
                                                       ("\\\\pc\\share\\me\\proj", None), ("proj", None), ("", None))
            if origin_slug(u) != want]
    sleep = lambda s: None                                              # noqa: E731
    keep = os.getcwd()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        remote, top, other = t / "o" / "me" / "proj.git", t / "work", t / "other"
        remote.parent.mkdir(parents=True)
        git(t, "init", "-q", "--bare", "-b", "master", str(remote))
        seed = hookkit.sandbox()
        git(seed, "branch", "-M", "master")
        git(seed, "remote", "add", "origin", str(remote))
        git(seed, "push", "-q", "origin", "master")
        for where in (top, other):
            git(t, "clone", "-q", str(remote), str(where))
            for key, value in (("user.email", "t@t"), ("user.name", "t"), ("commit.gpgsign", "false")):
                git(where, "config", key, value)
        calls: list = []
        took = "HTTP/2.0 201 Created\n"         # what gh prints first when GitHub takes a re-run; "" when it refuses
        replies: dict = {"repos/me/proj": {"default_branch": "master"}, "repos/me/proj/actions/runs": took}

        def fake_gh(args):
            calls.append(args)
            path = next((a for a in args if a.startswith("repos/")), "")
            got = next((v for k, v in replies.items() if path.startswith(k) and k != "repos/me/proj"), None)
            got = replies["repos/me/proj"] if path == "repos/me/proj" else got
            return got if isinstance(got, str) else json.dumps(got) if got is not None else ""
        gh, real_url = fake_gh, origin_url
        origin_url = lambda top: "https://github.com/me/proj.git"       # noqa: E731  the bare repo stands in for GitHub

        def stopped(fn) -> str:
            try:
                fn()
            except Stop as why:
                return str(why)
            return ""

        def expect(what, fn, want_stop=False):
            try:
                fn()
                if want_stop:
                    bad.append(f"{what}: did not stop")
            except Stop as why:
                if not want_stop:
                    bad.append(f"{what}: stopped: {why}")

        expect("save on master", lambda: save(top, ["README.md"], "x"), want_stop=True)
        git(top, "checkout", "-q", "-b", "claude/x")
        (top / "a.py").write_text("print(1)\n")
        (top / "stray.txt").write_text("not mine\n")
        os.environ["GHM_ASK_STUB"] = "Add a.py"
        ask = hookkit.ask
        expect("save named file", lambda: save(top, ["a.py"], "", ("Co-Authored-By: t",)))
        msg = git(top, "log", "-1", "--format=%B").stdout
        bad += [f"model message not used: {msg!r}"] * ("Add a.py" not in msg or "Co-Authored-By: t" not in msg)
        bad += ["save took a file it was not named"] * ("stray.txt" in git(top, "show", "--name-only", "HEAD").stdout)
        expect("save with no files", lambda: save(top, [], "x"), want_stop=True)
        # push, then the remote branch moves on, then push merges it
        expect("first push", lambda: push(top))
        git(other, "fetch", "-q", "origin", "claude/x")
        git(other, "checkout", "-q", "-b", "claude/x", "origin/claude/x")
        (other / "b.py").write_text("print(2)\n")
        git(other, "add", "b.py")
        git(other, "commit", "-q", "-m", "b")
        git(other, "push", "-q", "origin", "claude/x")
        (top / "c.py").write_text("print(3)\n")
        expect("save c", lambda: save(top, ["c.py"], "c"))
        expect("push after the remote moved", lambda: push(top))
        bad += ["the remote's commit was not merged in"] * (not (top / "b.py").is_file())
        # the same repo seen as what it is, a folder: it is pushed to and synced with, and GitHub is not asked about it
        fake_url, origin_url, before = origin_url, real_url, len(calls)
        expect("push to a folder", lambda: push(top))
        expect("sync with a folder", lambda: sync(top))
        expect("a PR in a folder", lambda: pr(top), want_stop=True)
        bad += [f"GitHub was asked about an origin that is a folder: {calls[before:]}"] * (len(calls) != before)
        origin_url, before = fake_url, len(calls)
        expect("push with the trunk named", lambda: push(top, "master"))
        bad += ["push asked GitHub for a trunk its caller named"] * (len(calls) != before)
        # base moves with a conflict in a generated file: regenerated, not stopped
        (top / ".claude").mkdir(exist_ok=True)
        (top / ".claude" / "ship.json").write_text(json.dumps(
            {"regen": {"MAP.md": "python -c \"open('MAP.md','w').write('regenerated\\n')\""}}))
        git(other, "checkout", "-q", "master")
        (other / "MAP.md").write_text("base side\n")
        git(other, "add", "MAP.md")
        git(other, "commit", "-q", "-m", "map on master")
        git(other, "push", "-q", "origin", "master")
        (top / "MAP.md").write_text("branch side\n")
        expect("save map", lambda: save(top, ["MAP.md", ".claude/ship.json"], "map"))
        expect("sync with a generated-file conflict", lambda: sync(top))
        bad += ["the generated file was not regenerated"] * ((top / "MAP.md").read_text() != "regenerated\n")
        # sync's fetch and its count must both answer (2026-12-26: with origin out of reach it said "up to date")
        home = git(top, "remote", "get-url", "origin").stdout.strip()
        git(top, "remote", "set-url", "origin", str(t / "gone" / "me" / "proj.git"))
        why = stopped(lambda: sync(top))
        bad += [f"sync with origin out of reach did not stop on the fetch: {why!r}"] * ("fetch" not in why)
        git(top, "remote", "set-url", "origin", home)
        # a clone that follows one branch only: the fetch works and leaves origin/master as it was (old) or absent.
        # What was fetched is counted and merged: no "up to date" against the old name, no stop for the missing one.
        git(top, "config", "remote.origin.fetch", "+refs/heads/claude/*:refs/remotes/origin/claude/*")
        (other / "late.py").write_text("print(4)\n")
        git(other, "add", "late.py")
        git(other, "commit", "-q", "-m", "late")
        git(other, "push", "-q", "origin", "master")
        why = stopped(lambda: sync(top))
        bad += [f"sync counted against an old origin/master: {why!r}"] * (bool(why) or not (top / "late.py").is_file())
        git(top, "update-ref", "-d", "refs/remotes/origin/master")
        why = stopped(lambda: sync(top))
        bad += [f"sync with no origin/master stopped, the fetch done: {why!r}"] * bool(why)
        git(top, "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        git(top, "fetch", "-q", "origin")
        # push: an HTTP 403 is a refusal, said at once with git's own line; a host out of reach is tried five times and
        # the last line keeps git's text (2026-12-26: a 403 took five tries and 30 s, and read "network errors")
        real_git, tries = git, []
        told = ["fatal: unable to access 'https://github.com/me/proj.git/': The requested URL returned error: 403\n"]

        def no_push(where, *args, check=False):
            if args[:1] != ("push",):
                return real_git(where, *args, check=check)
            tries.append(args)
            return subprocess.CompletedProcess(args, 128, "", told[0])
        git = no_push
        why = stopped(lambda: push(top))
        bad += [f"a 403 was not a refused push, said once: {len(tries)} tries, {why!r}"] * (
            len(tries) != 1 or not why.startswith("push refused") or "error: 403" not in why)
        del tries[:]
        told[0] = "fatal: could not read Username for 'https://github.com': No such device or address\n"     # git's 401
        why = stopped(lambda: push(top))
        bad += [f"a 401 was not a refused push, said once: {len(tries)} tries, {why!r}"] * (
            len(tries) != 1 or not why.startswith("push refused") or "Username" not in why)
        del tries[:]
        told[0] = "fatal: unable to access 'https://github.com/me/proj.git/': Could not resolve host: github.com\n"
        why = stopped(lambda: push(top))
        bad += [f"a host out of reach: {len(tries)} tries, {why!r}"] * (len(tries) != 5 or "Could not resolve host" not in why)
        git = real_git
        # a conflict in a hand-written file stops and leaves no merge half done
        (other / "a.py").write_text("print('master')\n")
        git(other, "add", "a.py")
        git(other, "commit", "-q", "-m", "a on master")
        git(other, "push", "-q", "origin", "master")
        (top / "a.py").write_text("print('branch')\n")
        expect("save a", lambda: save(top, ["a.py"], "a"))
        expect("sync with a real conflict", lambda: sync(top), want_stop=True)
        bad += ["a stopped merge was left half done"] * bool(git(top, "diff", "--name-only", "--diff-filter=U").stdout)
        # pr: opens once, ready for review (Max, 2026-12-14: never as a draft)
        replies["repos/me/proj/pulls?head"] = []
        replies["repos/me/proj/pulls"] = {"number": 7, "html_url": "u/7"}
        expect("pr opens", lambda: pr(top))
        bad += ["the PR was opened as a draft"] * any("draft=true" in a for c in calls for a in c)
        # look: green, waiting, flake re-run once, real stops
        head = git(top, "rev-parse", "HEAD").stdout.strip()
        replies["repos/me/proj/pulls?head"] = [{"number": 7, "html_url": "u/7", "head": {"sha": head}}]
        job = {"name": "ci", "status": "completed", "app": {"slug": "github-actions"},
               "details_url": "https://github.com/me/proj/actions/runs/55/job/66"}
        cases = [([{**job, "conclusion": "success"}], "READY"),
                 ([{**job, "status": "in_progress", "conclusion": None}], "WAITING"),
                 ([{**job, "conclusion": "failure"}], "WAITING"),        # flake: re-run once
                 ([{**job, "conclusion": "failure"}], "STOP")]           # same run again: stop
        replies["repos/me/proj/actions/jobs"] = "...\nError: The runner has received a shutdown signal\n"
        os.environ["GHM_ASK_STUB"] = "FLAKE: runner shut down"
        for runs, want in cases:
            replies["repos/me/proj/commits"] = {"check_runs": runs}
            got = look(top)[0]
            bad += [f"look gave {got}, wanted {want}"] * (got != want)
        # a skipped check is no green one: a draft skips most jobs, so count the green ones alone
        won, skip = {**job, "conclusion": "success"}, {**job, "conclusion": "skipped"}
        for draft, runs, want in ((True, [won] + [skip] * 4, ("WAITING", "1 checks green, 4 skipped: the full")),
                                  (False, [won] + [skip] * 4, ("READY", "1 checks green, 4 skipped: u/7")),
                                  (False, [skip] * 3, ("WAITING", "no checks ran on")), (True, [won], ("READY", "1 checks green: u/7"))):
            replies["repos/me/proj/pulls?head"][0]["draft"], replies["repos/me/proj/commits"] = draft, {"check_runs": runs}
            got = look(top)
            bad += [f"look, draft {draft}, {len(runs)} checks: {got}"] * (got[0] != want[0] or not got[1].startswith(want[1]))
        replies["repos/me/proj/pulls?head"][0]["draft"] = False
        bad += ["the flake was not re-run"] * (not any("rerun-failed-jobs" in a for c in calls for a in c))
        # no GitHub checks at all (no Actions): the local gate's record of these files decides
        replies["repos/me/proj/commits"] = {"check_runs": []}
        bad += [f"no checks and no gate set: {look(top)}"] * (look(top)[0] != "WAITING")
        shipped = json.loads((top / ".claude" / "ship.json").read_text())
        (top / ".claude" / "ship.json").write_text(json.dumps({**shipped, "gate": "git --version"}))
        expect("save the gate setting", lambda: save(top, [".claude/ship.json"], "gate"))
        head = git(top, "rev-parse", "HEAD").stdout.strip()
        replies["repos/me/proj/pulls?head"][0]["head"]["sha"] = head
        bad += [f"no checks and no local proof: {look(top)}"] * (look(top)[0] != "STOP" or "ship.py gate" not in look(top)[1])
        expect("gate", lambda: gate(top))
        bad += [f"no checks, the gate passed on these files: {look(top)}"] * (look(top)[0] != "READY")
        hookkit.save(top, STATE, {})
        os.environ["GHM_ASK_STUB"] = "REAL: test_x failed"
        replies["repos/me/proj/commits"] = {"check_runs": [{**job, "conclusion": "failure"}]}
        bad += ["a real failure did not stop"] * (look(top)[0] != "STOP")
        del os.environ["GHM_ASK_STUB"]
        # a check that ended without passing or failing is not green (2026-12-25, PR 577: 14 passed, 1 cancelled with
        # no runner, and look said "15 checks green"). Never got a runner: re-run once. Any other: a person's.
        hookkit.save(top, STATE, {})
        fine = {**job, "name": "lint", "conclusion": "success"}
        mac = {**job, "name": "hooks (macos)", "conclusion": "cancelled",
               "details_url": "https://github.com/me/proj/actions/runs/77/job/88"}
        idle, taken = {"runner_name": None, "steps": []}, {"runner_name": "mac-3", "steps": [{"name": "Set up job"}]}
        reruns = lambda: sum(1 for c in calls if any("runs/77/rerun-failed-jobs" in a for a in c))   # noqa: E731
        for what, runs, its_job, again, want, words, posts in (
                ("never got a runner", [fine, mac], idle, True, "WAITING",
                 ("1 of 2 checks did not run", "hooks (macos): cancelled", "re-run once"), 1),
                ("never got a runner, twice", [fine, mac], idle, True, "STOP", ("1 of 2 checks did not run", "hooks (macos)"), 1),
                ("cancelled after a runner took it", [fine, {**mac, "details_url": mac["details_url"].replace("77", "78")}],
                 taken, True, "STOP", ("1 of 2 checks did not run", "hooks (macos): cancelled"), 1),
                ("needs an approval", [fine, {**mac, "name": "deploy", "conclusion": "action_required"}], idle, True, "STOP",
                 ("1 of 2 checks did not run", "deploy: action_required"), 1),
                ("stale", [fine, {**mac, "name": "old", "conclusion": "stale"}], idle, True, "STOP", ("old: stale",), 1),
                ("cancelled beside one still running", [{**fine, "status": "in_progress", "conclusion": None}, mac], idle, True,
                 "WAITING", ("1 of 2 checks still running", "1 of 2 checks did not run", "hooks (macos)"), 1),
                ("cancelled, then run again by a newer suite", [{**mac, "check_suite": {"id": 1}},
                                                                 {**mac, "conclusion": "success", "check_suite": {"id": 2}}],
                 idle, True, "READY", ("1 checks green",), 1),
                ("neutral and skipped", [fine, {**fine, "conclusion": "neutral"}, {**fine, "conclusion": "skipped"}], idle,
                 True, "READY", ("2 checks green, 1 skipped",), 1)):
            replies["repos/me/proj/commits"], replies["repos/me/proj/actions/jobs"] = {"check_runs": runs}, its_job
            got, text = look(top, rerun=again)
            bad += [f"look, {what}: {got}: {text}"] * (got != want or not all(w in text for w in words))
            bad += [f"look, {what}: {reruns()} re-runs asked, wanted {posts}"] * (reruns() != posts)
        hookkit.save(top, STATE, {})                # the caller holds the memory of the one re-run (the factory's ledger)
        replies["repos/me/proj/commits"], replies["repos/me/proj/actions/jobs"] = {"check_runs": [fine, mac]}, idle
        got, text = look(top, rerun=False)
        bad += [f"look re-ran a job its caller said was re-run already: {got}: {text}"] * (got != "STOP" or UNRUN not in text or reruns() != 1)
        replies["repos/me/proj/actions/jobs"] = "...\nError: The runner has received a shutdown signal\n"
        os.environ["GHM_ASK_STUB"] = "FLAKE: runner shut down"
        replies["repos/me/proj/commits"] = {"check_runs": [{**job, "conclusion": "failure"}]}
        asked = sum(1 for c in calls if any("runs/55/rerun-failed-jobs" in a for a in c))
        bad += ["look re-ran a flake its caller said was re-run already"] * (
            look(top, rerun=False)[0] != "STOP" or sum(1 for c in calls if any("runs/55/rerun-failed-jobs" in a for a in c)) != asked)
        # a re-run GitHub refuses is not said as done and not spent (2026-12-26: "rerun run 123" after a refused POST,
        # then "failed again after one re-run" about a run that never ran again)
        hookkit.save(top, STATE, {})
        replies["repos/me/proj/actions/runs"] = ""
        spent = lambda: hookkit.load(top, STATE, {}).get("reruns") or []                            # noqa: E731
        got, text = look(top)
        bad += [f"look, a flake's re-run refused: {got}: {text}; spent {spent()}"] * (
            got != "STOP" or "did not take the re-run of run 55" not in text or spent() != [])
        replies["repos/me/proj/commits"] = {"check_runs": [{**job, "conclusion": "failure"},
                                                           {**fine, "status": "in_progress", "conclusion": None}]}
        got, text = look(top)
        bad += [f"look, a flake's re-run refused while a job is going: {got}: {text}; spent {spent()}"] * (
            got != "WAITING" or "while a job is still running (lint)" not in text or spent() != [])
        del os.environ["GHM_ASK_STUB"]
        replies["repos/me/proj/commits"], replies["repos/me/proj/actions/jobs"] = {"check_runs": [fine, mac]}, idle
        got, text = look(top)
        bad += [f"look, an unassigned job's re-run refused: {got}: {text}; spent {spent()}"] * (
            got != "STOP" or "did not take the re-run of run 77" not in text or UNRUN not in text or spent() != [])
        replies["repos/me/proj/actions/runs"] = took
        got, text = look(top)
        bad += [f"look, the same re-run taken on the next look: {got}: {text}; spent {spent()}"] * (got != "WAITING" or spent() != ["77"])
        # ci_nudge (the --stop hook): red always nudges, once per head; running nudges only with no merge loop
        ready = {"number": 7, "draft": False, "html_url": "u/7", "head": {"sha": head}}
        running = [{**job, "status": "in_progress", "conclusion": None}]
        red = [{**job, "conclusion": "failure"}]
        for name, prs, runs, loops, hook, want in (
                ("red", [ready], red, {7}, {}, "failed"), ("running, no loop", [ready], running, set(), {}, "nothing is merging it"),
                ("running, loop", [ready], running, {7}, {}, ""), ("draft", [{**ready, "draft": True}], red, set(), {}, ""),
                ("a check did not run", [ready], [fine, mac], set(), {}, "1 of 2 checks did not run"),
                ("a check did not run, loop", [ready], [fine, mac], {7}, {}, ""),
                ("no checks, proved here", [ready], [], set(), {}, "nothing is merging it"),
                ("no PR", [], red, set(), {}, ""), ("sent back already", [ready], red, set(), {"stop_hook_active": 1}, "")):
            hookkit.save(top, STATE, {})
            replies["repos/me/proj/pulls?head"], replies["repos/me/proj/commits"] = prs, {"check_runs": runs}
            got = ci_nudge(top, hook, lambda loops=loops: loops)
            bad += [f"ci_nudge {name}: {got!r}"] * (not (want in got and got) if want else got != "")
        first = ci_nudge(top, {}, lambda: set())
        bad += ["ci_nudge said red twice for one head"] * (not first or bool(ci_nudge(top, {}, lambda: set())))
    os.chdir(keep)
    return hookkit.report("SHIP", bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
