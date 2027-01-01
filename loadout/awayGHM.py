"""awayGHM - work while you sleep. A headless `claude -p` run on one task, on its own branch, ending in a stub.

    ghm away "<task>" [--repo <folder>] [--max-usd N|auto] [--max-tokens N] [--max-minutes 10080] [--plan-stop SHARE]
    ghm away "<task>" --max-usd auto [--turns 40] [--model sonnet] [--price]   the cap priced from the lawbook; --price
                                                         prints it and runs nothing
    python <GithubMaster>/loadout/awayGHM.py "<task>" ...
    python <GithubMaster>/loadout/awayGHM.py --selftest

What it does. Clones the repo locally (`git clone --local --no-hardlinks`, beside it, in <repo>.away/<slug>), cut from
master (else HEAD) onto a new branch away/<date>-<slug>, REMOVES the clone's `origin` remote, and runs `claude -p` there.
So by construction the run has no master of the real repo to touch and no remote to push to; when it ends the branch is
fetched back into the real repo as away/<date>-<slug> (a plain fetch, never touching master or the checked-out branch).
Second layer: the run is told so, and git push / merge / update-ref / branch -f / checkout master, `git -C ...` forms and
gh are denied to it; master's commit in the real repo is checked before and after.
No spending cap unless you name one (Max, 2026-12-31: "remove all similar limits"): dollars, tokens and a share of the
weekly plan have no default. Wall minutes do (7 days). A plan already at its real limit starts nothing (plan_held in
workshop/bench/benchGHM.py, read before the start and again on each rate-limit event of the stream). A named cap ends the run:
 - Dollars: the stream's own cost (total_cost_usd) arrives only in its final result line, so the live dollar stop is
   claude's own --max-budget-usd. On top, cost is ESTIMATED live from each turn's token usage with the repo's price table
   (kits/limit/budget/budget.bill: price_of, cost); a model the table has no row for is not estimated. The run stops on
   the estimate. Both are said in the stub.
 - Tokens: input + output + cache writes, counted off the stream. Cache READS are left out (they are cheap and re-read
   the same prompt every turn); they are priced in the dollar estimate.
The end (done, capped, failed or a crash of this script) writes a stub into the real repo's git folder,
<git dir>/ghm-shutdown/, in the format and place shutdown.stub uses, so its SessionStart reader
(kits/remember/shutdown/shutdown.stub/shutdown_stub.py) shows it once at the next fresh session: Done (the branch's
commits), Next, Needs Max. No second reader.
--max-usd auto: the dollar cap is priced, not guessed. The lawbook (workshop/bench/lawGHM.py, a clone only) holds
cost~turns[<model>], fitted on measured sessions; the cap is its 95% top for --turns turns (mid x e^(2 sd), so about
one run in 40 of that length reaches it), never under $0.50. A model with no law is priced as sonnet, and said so.
Set AWAY_CLAUDE to another claude (a command line) for tests. Exit 0 done, 3 capped or held, 1 failed.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import queue
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

G = Path(__file__).resolve().parent
NO_CAP, MINUTES = float("inf"), 7 * 24 * 60.0     # no dollar, token or plan cap when none is given (Max, 2026-12-31)
RULES = ("You are an unattended overnight run on a git branch. Commit your work on this branch in small commits. "
         "Never push, never merge, never touch master. Stop when done or stuck. Your last lines must be "
         "'Next: <what is next>' and 'Needs Max: <what only he can decide or do>' (or 'Needs Max: nothing').")
DENY = ["Bash(git push:*)", "Bash(git merge:*)", "Bash(git checkout master:*)", "Bash(git switch master:*)",
        "Bash(git -C:*)", "Bash(git --git-dir:*)", "Bash(git update-ref:*)", "Bash(git branch -f:*)",
        "Bash(git branch -D:*)", "Bash(git reset --hard:*)", "Bash(git remote:*)", "Bash(git fetch:*)",
        "Bash(git pull:*)", "Bash(gh:*)"]


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def git(repo: Path, *args: str) -> tuple[int, str]:
    done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout.strip()


def slug(task: str) -> str:
    return "-".join(re.findall(r"[a-z0-9]+", task.lower())[:6])[:40] or "task"


def tail(text: str, key: str) -> str:
    """The last line of the run's final words that starts with key ('Next', 'Needs Max')."""
    found = [line.split(":", 1)[1].strip() for line in text.splitlines() if re.match(rf"^\W*{key}\s*:", line, re.I)]
    return found[-1] if found else ""


def run(task: str, repo: Path, max_usd: float = NO_CAP, max_tokens: float = NO_CAP, max_minutes: float = MINUTES,
        plan_stop: float = NO_CAP, claude: list[str] | None = None, plan_check=None, now=time.time,
        branch: str = "", base: str = "", sweep: str = "") -> dict:
    """`branch` and `base` are for a caller that runs one job more than once (the factory, kits/loom/factory): the run
    is cut from `base` (a ref of the repo; the job's own branch on a later run) onto `branch`, and comes back as that
    branch. Without them: away/<date>-<slug>, cut from master.
    `sweep` is a commit message: files the run left uncommitted are committed under it, by code, before the branch
    comes back. A workspace whose rules ask before `git commit` (GHM's keel preset does) gives a headless run nobody
    to ask, so its work stayed in the clone (measured 2026-12-24: the factory's first real run wrote the change,
    passed the tests and came back with 0 commits). Ignored files stay out. Without it: left files are only named."""
    repo = repo.resolve()
    claude = claude or shlex.split(os.environ.get("AWAY_CLAUDE", "claude"))
    shut = load(G / "kits/remember/shutdown/shutdown.stub/shutdown_stub.py", "away_shutdown_stub")
    bench = None
    if plan_check is None:
        bench = load(G.parent / "workshop/bench/benchGHM.py", "away_bench")
        plan_check = bench.plan_held
    named = bool(branch)
    base = base or ("master" if git(repo, "rev-parse", "--verify", "-q", "master")[0] == 0 else "HEAD")
    master_before = git(repo, "rev-parse", base)[1]
    branch = branch or f"away/{time.strftime('%Y-%m-%d')}-{slug(task)}"
    tree = repo.parent / f"{repo.name}.away" / branch.split("/", 1)[-1]
    for again in range(2, 100 if named else 2):        # a named job's later run: a folder of its own, the earlier one kept
        if not tree.exists():
            break
        tree = tree.with_name(f"{branch.split('/', 1)[-1]}.{again}")
    result = {"branch": branch, "worktree": tree, "state": "failed", "why": "", "text": "", "cost": 0.0, "tokens": 0,
              "max_usd": max_usd, "fetched": False}
    held, heads = "", set()
    try:
        held = plan_check(plan_stop)
        if held:
            result.update(state="capped", why=held)
        else:
            tree.parent.mkdir(parents=True, exist_ok=True)
            code, out = git(repo, "clone", "-q", "--local", "--no-hardlinks", str(repo), str(tree))
            if not code:
                code, out = git(tree, "checkout", "-q", "-B" if named else "-b", branch, master_before)
            if not code:
                code, out = git(tree, "remote", "remove", "origin")
            if code or git(tree, "remote")[1]:
                result["why"] = f"could not make the isolated clone: {out}"
            else:
                heads = set(git(tree, "for-each-ref", "--format=%(refname:short)", "refs/heads")[1].split())
                try:     # what this machine alone ignores is not cloned, and a check then reads scratch folders as code
                    mine = (repo / git(repo, "rev-parse", "--git-common-dir")[1] / "info" / "exclude").read_text(encoding="utf-8")
                    (tree / ".git" / "info").mkdir(exist_ok=True)
                    with (tree / ".git" / "info" / "exclude").open("a", encoding="utf-8") as ignored:
                        ignored.write("\n" + mine)
                except OSError:
                    pass
                drive(task, tree, result, max_usd, max_tokens, max_minutes, plan_stop, claude, plan_check, now)
    except Exception as error:  # a crash of this script still ends in a stub
        result.update(state="failed", why=f"crashed: {type(error).__name__}: {error}")
    finally:
        try:
            if not held and (tree / ".git").exists():
                who = [part for key, fallback in (("user.name", "ghm away"), ("user.email", "ghm-away@users.noreply.github.com"))
                       for part in ("-c", f"{key}={git(repo, 'config', key)[1].strip() or fallback}")]
                torn = gather(tree, branch, master_before, heads, sweep, who)
                if torn:
                    result["why"] = f"{result.get('why') or ''} ({torn})".strip()
                if sweep and git(tree, "status", "--porcelain")[1].strip():
                    git(tree, "add", "--all")
                    git(tree, *who, "-c", "commit.gpgsign=false", "commit", "-q", "-m", sweep)
                result["commits"] = git(tree, "log", f"{master_before}..{branch}", "--format=%h %s")[1].splitlines()
                result["left"] = git(tree, "status", "--porcelain")[1].splitlines()
                if result["commits"]:
                    code, out = git(repo, "fetch", "-q", str(tree), f"{branch}:{branch}")
                    result["fetched"] = not code
                    if code:
                        result["fetch_error"] = out or "git fetch failed (branch exists already?)"
            result["master_moved"] = base != branch and git(repo, "rev-parse", base)[1] != master_before
        except Exception as error:
            result.setdefault("why", "")
            result["why"] += f" (and the wrap-up crashed: {error})"
        write_stub(repo, shut, result, base)
    return result


def gather(tree: Path, branch: str, start: str, heads: set, sweep: str, who: list) -> str:
    """Bring home what a run did elsewhere in its clone. A repo's own rules can send a run into a second working
    folder on a branch of its own (GithubMaster's layout guard does: no session edits a main folder), and the run may
    not merge, so its work stayed there and the clone's own status showed the folder as a file to commit (measured
    2026-12-24, the factory's first ticket on GitHub). Each such folder is kept out of the clone's status; with
    `sweep`, files left in one are committed there; and when the run's own branch got nothing and exactly one branch
    made during the run grew from the start, the run's branch is moved onto it. Two such branches are not chosen
    between: the words returned say so."""
    for block in git(tree, "worktree", "list", "--porcelain")[1].split("\n\n"):
        fields = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        folder = Path(fields.get("worktree") or tree)
        if folder.resolve() == tree.resolve() or not folder.is_dir() or "branch" not in fields:
            continue
        if sweep and git(folder, "status", "--porcelain")[1].strip():
            git(folder, "add", "--all")
            git(folder, *who, "-c", "commit.gpgsign=false", "commit", "-q", "-m", sweep)
        if tree.resolve() in folder.resolve().parents:
            with (tree / ".git" / "info" / "exclude").open("a", encoding="utf-8") as ignored:
                ignored.write(f"\n/{folder.resolve().relative_to(tree.resolve()).as_posix()}/\n")
    if not heads or git(tree, "rev-parse", branch)[1] != start:
        return ""
    grown = [name for name in git(tree, "for-each-ref", "--format=%(refname:short)", "refs/heads")[1].split()
             if name not in heads and name != branch and git(tree, "rev-parse", name)[1] != start
             and git(tree, "merge-base", "--is-ancestor", start, name)[0] == 0]
    if len(grown) > 1:
        return f"the run left commits on {len(grown)} branches of its clone ({', '.join(sorted(grown))}) and none on its own: none was chosen"
    if grown:
        on_it = git(tree, "branch", "--show-current")[1] == branch
        git(tree, *(["merge", "-q", "--ff-only", grown[0]] if on_it else ["branch", "-f", branch, grown[0]]))
    return ""


def drive(task, tree, result, max_usd, max_tokens, max_minutes, plan_stop, claude, plan_check, now) -> None:
    cmd = [*claude, "-p", task, "--append-system-prompt", RULES, "--output-format", "stream-json", "--verbose",
           *(["--max-budget-usd", str(max_usd)] if max_usd < NO_CAP else []), "--permission-mode", "acceptEdits",
           "--allowedTools", "Bash", "Read", "Edit", "Write", "Grep", "Glob", "--disallowedTools", *DENY]
    try:
        bill = load(G / "kits/limit/budget/budget.bill/bill.py", "away_bill")
        prices = json.loads((bill.HERE / "prices.json").read_text(encoding="utf-8"))
    except Exception:  # no table: only claude's own --max-budget-usd stops on dollars
        bill = prices = None
    try:
        proc = subprocess.Popen(cmd, cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        result["why"] = f"could not start claude: {error}"
        return
    try:
        _watch(proc, task, result, max_usd, max_tokens, max_minutes, plan_stop, plan_check, now, bill, prices)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def _watch(proc, task, result, max_usd, max_tokens, max_minutes, plan_stop, plan_check, now, bill, prices) -> None:
    lines: queue.Queue = queue.Queue()
    threading.Thread(target=lambda: ([lines.put(line) for line in proc.stdout], lines.put(None)), daemon=True).start()
    started, said, tokens, seen, est = now(), [], 0, set(), 0.0
    with tempfile.TemporaryDirectory(prefix="away-plan-", ignore_cleanup_errors=True) as tmp:
        usage = Path(tmp) / "usage.txt"
        stop = ""
        while not stop:
            if now() - started > max_minutes * 60:
                stop = f"wall time: over {max_minutes:g} min"
                break
            try:
                line = lines.get(timeout=0.5)
            except queue.Empty:
                continue
            if line is None:
                break
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            message = event.get("message") or {}
            if event.get("type") == "assistant" and message.get("id") not in seen:
                seen.add(message.get("id"))
                use = message.get("usage") or {}
                tokens += sum(int(use.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens"))
                said.append(event)
                if bill:
                    got = bill.tally(use)
                    row = bill.cost(prices, {"model": str(message.get("model") or ""), "input": got["input"], "output": got["output"],
                                             "cache_read": got["read"], "cache_write_5m": got["write_5m"], "cache_write_1h": got["write_1h"]})
                    est += sum(row.values()) if row else 0.0
            if event.get("type") == "rate_limit_event":
                plan = {n: w.get("utilization") for n, w in ((event.get("rate_limit_info") or {}).get("unifiedWindows") or {}).items()}
                usage.write_text(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "plan_used": plan}) + "\n", encoding="utf-8")
                stop = plan_check(plan_stop, usage, False) if plan_check.__name__ == "plan_held" else plan_check(plan_stop)
            if event.get("type") == "result":
                result["cost"] = float(event.get("total_cost_usd") or 0)
                result["text"] = str(event.get("result") or "")
                result["state"] = "failed" if event.get("is_error") else "done"
                if event.get("subtype") == "error_max_budget_usd":
                    stop = f"dollar cap: claude's own --max-budget-usd {max_usd:g}"
            result["tokens"] = tokens
            result["cost"] = max(result["cost"], est, float(event.get("total_cost_usd") or 0))
            if not stop and result["cost"] > max_usd:
                stop = f"dollar cap: ${result['cost']:.2f} over ${max_usd:g} (estimated live from tokens; claude's own --max-budget-usd is the hard stop)"
            if not stop and tokens > max_tokens:
                stop = f"token cap: {tokens:,} over {max_tokens:,}"
    if stop:
        proc.kill()
        result.update(state="capped", why=stop)
    proc.wait()
    result["tokens"] = tokens
    if not result["text"]:
        result["text"] = sys.modules["away_shutdown_stub"].reply_text(said[-1]) if said else ""
    if result["state"] == "failed" and not result["why"]:
        result["why"] = f"claude exited {proc.returncode} without a result"


def write_stub(repo: Path, shut, r: dict, base: str) -> Path | None:
    """The stub, in shutdown.stub's folder and name pattern: its SessionStart reader shows it. Three parts, short (CAP)."""
    code, folder = git(repo, "rev-parse", "--absolute-git-dir")
    if code:
        return None
    folder = Path(folder) / shut.FOLDER
    folder.mkdir(exist_ok=True)
    commits, left = r.get("commits", []), r.get("left", [])
    nxt = tail(r["text"], "Next") or ("continue the same task on the branch" if r["state"] != "done" else "review the branch")
    needs = [tail(r["text"], "Needs Max")] if tail(r["text"], "Needs Max").lower() not in ("", "nothing") else []
    if r["state"] != "done":
        needs.append(f"{r['state']}: {r['why']}")
    if left:
        needs.append(f"{len(left)} file(s) left uncommitted in the clone")
    if commits and not r.get("fetched"):
        needs.append(f"the branch was NOT fetched into the repo: {r.get('fetch_error', 'unknown')}; commits are in the clone")
    if r.get("master_moved"):
        needs.append(f"WARNING: {base} moved during the run")
    needs.append(f"review and merge yourself: `git diff {base}...{r['branch']}`; the run had no remote and no master to touch")
    most = r.get("max_usd", NO_CAP)
    dollar_stop = f"dollar stop = claude's --max-budget-usd {most:g}" if most < NO_CAP else "no dollar cap"
    out = [f"# Ready to resume: what the away run left ({r['state']}, {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})",
           f"Branch: {r['branch']}   Folder: {Path(r['worktree']).as_posix()}   Spent: ${r['cost']:.2f} (live estimate from tokens; {dollar_stop}), {r['tokens']:,} tokens (cache reads left out)",
           f"Done: {len(commits)} commit(s)" + ("" if commits else " (none)")]
    out += ["  " + c[:100] for c in commits[: shut.COMMITS]]
    out += [f"Next: {nxt[:200]}", "Needs Max:"] + ["  " + n[:200] for n in needs]
    path = folder / f"{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}_away.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    for old in sorted(folder.glob("*_*.md"))[:-shut.KEEP]:
        old.unlink(missing_ok=True)
    return path


FAKE = r'''
import json, os, subprocess, sys, time
mode = os.environ["FAKE_MODE"]
def say(**e): print(json.dumps(e), flush=True)
def asst(i, n, text="working"):
    say(type="assistant", message={"id": f"m{i}", "model": "claude-sonnet-5-5", "content": [{"type": "text", "text": text}], "usage": {"input_tokens": 10, "output_tokens": n}})
who = ["git", "-c", "user.name=f", "-c", "user.email=f@f"]
if mode == "aside":      # a repo whose rules send a run into a second working folder, on a branch of its own
    subprocess.run(["git", "worktree", "add", "-q", ".claude/worktrees/side", "-b", "side"])
    open(".claude/worktrees/side/side.txt", "w").write("s\n")
    subprocess.run([*who, "add", "side.txt"], cwd=".claude/worktrees/side"); subprocess.run([*who, "commit", "-qm", "fake side work"], cwd=".claude/worktrees/side")
    open(".claude/worktrees/side/late.txt", "w").write("l\n")
else:
    open("work.txt", "a").write("x\n")
    subprocess.run(["git", "add", "work.txt"]); subprocess.run([*who, "commit", "-qm", "fake work"])
if mode == "loose":
    open("loose.txt", "w").write("y\n")
if mode in ("ok", "loose", "aside"):
    asst(1, 100, "did it\nNext: write the tests\nNeeds Max: pick the name")
    say(type="result", subtype="success", is_error=False, total_cost_usd=0.05, result="did it\nNext: write the tests\nNeeds Max: pick the name")
elif mode == "hog":
    for i in range(1000):
        asst(i, 5000); time.sleep(0.01)
    say(type="result", subtype="success", is_error=False, total_cost_usd=0.05, result="never gets here")
elif mode == "usd":
    for i in range(1000):
        asst(i, 200000); time.sleep(0.01)
    say(type="result", subtype="success", is_error=False, total_cost_usd=0.05, result="never gets here")
elif mode == "crash":
    say(type="assistant", message={"id": "m1", "usage": {"input_tokens": "NaN", "output_tokens": 1}})
    time.sleep(5)
elif mode == "push":
    for args in (["push", "origin", "HEAD:refs/heads/pwned"], ["push", "origin", "HEAD:master", "--force"]):
        subprocess.run(["git", *args], capture_output=True)
    asst(1, 10, "tried\nNext: x\nNeeds Max: nothing")
    say(type="result", subtype="success", is_error=False, total_cost_usd=0.05, result="tried\nNext: x\nNeeds Max: nothing")
elif mode == "plan":
    say(type="rate_limit_event", rate_limit_info={"unifiedWindows": {"seven_day": {"utilization": 0.95}}})
    time.sleep(30)
'''


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    bad = []
    with tempfile.TemporaryDirectory(prefix="away-test-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        fake = tmp / "fake_claude.py"
        fake.write_text(FAKE, encoding="utf-8")
        shut = load(G / "kits/remember/shutdown/shutdown.stub/shutdown_stub.py", "away_shutdown_stub_t")
        bench = load(G.parent / "workshop/bench/benchGHM.py", "away_bench_t")
        plan = lambda share, usage=None, probe=False: bench.plan_held(share, usage or tmp / "none.txt", False)  # noqa: E731
        plan.__name__ = "plan_held"
        n = 0

        def trial(mode: str, **caps):
            nonlocal n
            n += 1
            repo = tmp / f"r{n}"
            repo.mkdir()
            for args in (["init", "-q", "-b", "master"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "base"]):
                git(repo, *args)
            remote = tmp / f"r{n}-remote.git"  # the real repo's own remote: nothing may reach it
            git(tmp, "init", "-q", "--bare", str(remote))
            git(repo, "remote", "add", "origin", str(remote))
            before = git(repo, "rev-parse", "master")[1]
            (repo / ".git" / "info").mkdir(exist_ok=True)
            (repo / ".git" / "info" / "exclude").write_text("only-on-this-machine/\n", encoding="utf-8")
            os.environ["FAKE_MODE"] = mode
            r = run("Fix the flaky test", repo, claude=[sys.executable, str(fake)], plan_check=plan, **caps)
            stubs = sorted((repo / ".git" / shut.FOLDER).glob("*_*.md"))
            text = stubs[-1].read_text(encoding="utf-8") if stubs else ""
            return r, repo, text, git(repo, "rev-parse", "master")[1] == before

        r, repo, text, same = trial("ok")
        if "no dollar cap" not in text or r["max_usd"] != NO_CAP:
            bad.append("a run with no cap named was given one: " + text)
        if not (r["branch"].startswith("away/") and git(repo, "rev-parse", "--verify", "-q", r["branch"])[0] == 0):
            bad.append("branch not made")
        if r["state"] != "done" or len(r["commits"]) != 1:
            bad.append(f"ok run: {r['state']} {r.get('commits')}")
        if not same or r["master_moved"]:
            bad.append("master moved")
        if "only-on-this-machine/" not in (Path(r["worktree"]) / ".git" / "info" / "exclude").read_text(encoding="utf-8"):
            bad.append("what the repo ignores on this machine alone (.git/info/exclude) is not ignored in the run's clone")
        if not all(k in text for k in ("Done: 1 commit", "Next: write the tests", "Needs Max:", "pick the name")):
            bad.append("stub lacks the three parts: " + text)
        os.environ["CLAUDE_PROJECT_DIR"] = ""
        shown = subprocess.run([sys.executable, "-B", str(G / "kits/remember/shutdown/shutdown.stub/shutdown_stub.py"), "--start"],
                               cwd=repo, input="{}", capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
        if "Needs Max" not in shown.stdout:
            bad.append("the start-of-session reader did not show the stub")
        r, repo, text, same = trial("hog", max_tokens=20_000)
        if r["state"] != "capped" or "token cap" not in r["why"] or r["tokens"] > 60_000 or "capped" not in text:
            bad.append(f"token cap did not stop the run: {r['state']} {r['why']} {r['tokens']}")
        if not same:
            bad.append("master moved on a capped run")
        r, repo, text, same = trial("usd", max_usd=1.0)
        if r["state"] != "capped" or "dollar cap" not in r["why"] or "max-budget-usd" not in text or r["cost"] > 20:
            bad.append(f"dollar cap did not stop the run: {r['state']} {r['why']} {r['cost']}")
        r, repo, text, same = trial("crash")
        if r["state"] != "failed" or "crashed" not in r["why"] or "failed" not in text or "crashed" not in text:
            bad.append(f"a crash did not leave a stub saying why: {r['state']} {r['why']} {text!r}")
        r, repo, text, same = trial("push")
        remote = tmp / f"r{n}-remote.git"
        pushed = git(repo, "branch", "--list", "pwned")[1] + git(remote, "for-each-ref")[1]
        if pushed or not same or r["master_moved"] or git(repo, "remote")[1] != "origin" or git(Path(r["worktree"]), "remote")[1]:
            bad.append(f"a git push reached the real repo or its remote, or the clone kept a remote: {pushed!r}")
        if not r.get("fetched") or git(repo, "rev-parse", "--verify", "-q", r["branch"])[0]:
            bad.append("the branch was not fetched back into the real repo")
        r, repo, text, same = trial("loose")
        if len(r["commits"]) != 1 or not any("loose.txt" in line for line in r["left"]):
            bad.append(f"a file the run left uncommitted was not reported: {r['commits']} {r['left']}")
        r, repo, text, same = trial("loose", sweep="swept: what the run left")
        if len(r["commits"]) != 2 or r["left"] or "loose.txt" not in git(repo, "ls-tree", "-r", "--name-only", r["branch"])[1] or not same:
            bad.append(f"sweep did not commit what the run left: {r['commits']} {r['left']}")
        r, repo, text, same = trial("aside", sweep="swept: what the run left")
        files = git(repo, "ls-tree", "-r", "--name-only", r["branch"])[1].split()
        if len(r["commits"]) != 2 or sorted(files) != ["late.txt", "side.txt"] or r["left"] or not r.get("fetched") or not same:
            bad.append(f"work a run did in a second folder of its clone, on another branch, did not come home: {r['commits']} {files} {r['left']}")
        r, repo, text, same = trial("aside")
        if len(r["commits"]) != 1 or "side.txt" not in git(repo, "ls-tree", "-r", "--name-only", r["branch"])[1]:
            bad.append(f"a commit a run made on another branch of its clone did not come home: {r['commits']}")
        r, repo, text, same = trial("plan", plan_stop=0.9)
        if r["state"] != "capped" or "seven_day" not in r["why"]:
            bad.append(f"plan stop did not stop the run: {r['state']} {r['why']}")
        r, repo, text, same = trial("ok", max_minutes=-1)
        if r["state"] != "capped" or "wall time" not in r["why"]:
            bad.append(f"wall cap did not stop the run: {r['state']} {r['why']}")
    for line in bad:
        print("FAIL:", line, file=sys.stderr)
    book = {"sonnet": "$0.366 (68% range $0.140-$0.959), law cost~turns[sonnet], skill +0.38",
            "opus": "no law cost~turns[opus]: run `lawGHM.py fit` first"}
    cap, said = priced_cap(40, "opus", ask=lambda m: book[m])
    if cap != 2.52 or "priced as sonnet" not in said:
        bad.append(f"--max-usd auto: the 95% top of $0.366 mid, $0.959 high is $2.52 priced as sonnet; got {cap} ({said})")
    if priced_cap(1, "sonnet", ask=lambda m: "$0.001 (68% range $0.001-$0.002), law x")[0] != 0.5:
        bad.append("--max-usd auto went under its $0.50 floor")
    with contextlib.redirect_stdout(io.StringIO()) as told:
        code = main(["a task", "--repo", str(Path(__file__).with_name("no-such-folder"))])
    if code != 2 or not told.getvalue().startswith("REFUSED: no folder at "):
        bad.append(f"a --repo that is not there was not refused: {code} {told.getvalue()!r}")
    print("awayGHM selftest " + ("FAILED" if bad else "passed"))
    return 1 if bad else 0


LAWBOOK = Path(__file__).resolve().parents[1] / "workshop" / "bench" / "lawGHM.py"
PRICE = re.compile(r"^\$([\d.]+) \(68% range \$([\d.]+)-\$([\d.]+)\)")


def priced_cap(turns: float, model: str, ask=None) -> tuple[float, str]:
    """(the dollar cap, one line saying where it came from) from the lawbook's cost~turns law."""
    def lawbook(m: str) -> str:
        if not LAWBOOK.is_file():
            raise SystemExit("REFUSED: --max-usd auto prices from the lawbook, which comes with a clone of GithubMaster; give a number")
        done = subprocess.run([sys.executable, "-B", str(LAWBOOK), "ask", "cost", "--turns", f"{turns:g}", "--model", m],
                              capture_output=True, text=True, errors="replace")
        return (done.stdout + done.stderr).strip().splitlines()[-1] if (done.stdout + done.stderr).strip() else ""
    ask = ask or lawbook
    said, used = ask(model), model
    if not PRICE.match(said) and model != "sonnet":
        said, used = ask("sonnet"), "sonnet"
    got = PRICE.match(said)
    if not got:
        raise SystemExit(f"REFUSED: the lawbook gave no price ({said or 'nothing'}); give --max-usd a number")
    mid, _lo, hi = map(float, got.groups())
    cap = max(0.5, round(hi * hi / mid + 0.005, 2)) if mid > 0 else 0.5
    note = "" if used == model else f" ({model} has no law: priced as sonnet)"
    return cap, f"cap ${cap:.2f} = the 95% top of cost~turns[{used}] at {turns:g} turns (mid ${mid:.3f}){note}"


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    ap = argparse.ArgumentParser(prog="ghm away", description="an overnight claude run on its own branch")
    ap.add_argument("task")
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--max-usd", default=str(NO_CAP), help="dollars, or auto: priced from the lawbook; no cap when left out")
    ap.add_argument("--max-tokens", type=float, default=NO_CAP, help="no cap when left out")
    ap.add_argument("--max-minutes", type=float, default=MINUTES)
    ap.add_argument("--plan-stop", type=float, default=NO_CAP, help="stop at this share of the plan; no cap when left out")
    ap.add_argument("--turns", type=float, default=40, help="turns the task is expected to take (for --max-usd auto)")
    ap.add_argument("--model", default="sonnet", help="the model whose law prices it (for --max-usd auto)")
    ap.add_argument("--price", action="store_true", help="print the priced cap and run nothing")
    a = ap.parse_args(argv)
    if a.max_usd == "auto" or a.price:
        cap, said = priced_cap(a.turns, a.model)
        print(said)
        if a.price:
            return 0
        a.max_usd = cap
    try:
        a.max_usd = float(a.max_usd)
    except ValueError:
        ap.error(f"--max-usd takes dollars or auto, not {a.max_usd!r}")
    if not a.repo.is_dir():                                     # else git's cwd= raises: a traceback for a mistyped path
        print(f"REFUSED: no folder at {a.repo.as_posix()}")
        return 2
    r = run(a.task, a.repo, a.max_usd, a.max_tokens, a.max_minutes, a.plan_stop)
    print(f"away {r['state']}: {r['branch']} ({r['worktree']}) {r['why']}".rstrip())
    return {"done": 0, "capped": 3}.get(r["state"], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
