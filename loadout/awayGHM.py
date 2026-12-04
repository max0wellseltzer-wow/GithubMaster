"""awayGHM - work while you sleep. A headless `claude -p` run on one task, capped, on its own branch, ending in a stub.

    ghm away "<task>" [--repo <folder>] [--max-usd 5] [--max-tokens 2000000] [--max-minutes 120] [--plan-stop 0.9]
    python <GithubMaster>/loadout/awayGHM.py "<task>" ...
    python <GithubMaster>/loadout/awayGHM.py --selftest

What it does. Makes a git worktree of the repo (beside it, in <repo>.away/<slug>) on a new branch
away/<date>-<slug>, cut from master (else HEAD), and runs `claude -p` there. It never pushes and never merges: the
run is told so, `git push` and `git merge` are denied to it, and master's commit is checked before and after.
Caps, each ends the run: dollars (also passed to claude as --max-budget-usd), tokens (read off the stream), wall
minutes, and the weekly plan (--plan-stop: the bench's plan_held, workshop/bench/benchGHM.py, read before the start
and again on each rate-limit event of the stream).
The end (done, capped or failed) writes a stub into the repo's own git folder, <git dir>/ghm-shutdown/, in the format
and place shutdown.stub uses, so its SessionStart reader (kits/remember/shutdown/shutdown.stub/shutdown_stub.py)
shows it once at the next fresh session: Done (the branch's commits), Next, Needs Max. No second reader.
Set AWAY_CLAUDE to another claude (a command line) for tests. Exit 0 done, 3 capped or held, 1 failed.
"""

from __future__ import annotations

import argparse
import importlib.util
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
RULES = ("You are an unattended overnight run on a git branch. Commit your work on this branch in small commits. "
         "Never push, never merge, never touch master. Stop when done or stuck. Your last lines must be "
         "'Next: <what is next>' and 'Needs Max: <what only he can decide or do>' (or 'Needs Max: nothing').")
DENY = ["Bash(git push:*)", "Bash(git merge:*)", "Bash(git checkout master:*)", "Bash(git switch master:*)"]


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


def run(task: str, repo: Path, max_usd: float = 5.0, max_tokens: int = 2_000_000, max_minutes: float = 120.0,
        plan_stop: float = 0.9, claude: list[str] | None = None, plan_check=None, now=time.time) -> dict:
    repo = repo.resolve()
    claude = claude or shlex.split(os.environ.get("AWAY_CLAUDE", "claude"))
    shut = load(G / "kits/remember/shutdown/shutdown.stub/shutdown_stub.py", "away_shutdown_stub")
    bench = None
    if plan_check is None:
        bench = load(G.parent / "workshop/bench/benchGHM.py", "away_bench")
        plan_check = bench.plan_held
    base = "master" if git(repo, "rev-parse", "--verify", "-q", "master")[0] == 0 else "HEAD"
    master_before = git(repo, "rev-parse", base)[1]
    branch = f"away/{time.strftime('%Y-%m-%d')}-{slug(task)}"
    tree = repo.parent / f"{repo.name}.away" / branch.split("/", 1)[1]
    result = {"branch": branch, "worktree": tree, "state": "failed", "why": "", "text": "", "cost": 0.0, "tokens": 0}
    held = plan_check(plan_stop)
    if held:
        result.update(state="capped", why=held)
    else:
        code, out = git(repo, "worktree", "add", "-b", branch, str(tree), base)
        if code:
            result["why"] = f"git worktree add failed: {out}"
        else:
            drive(task, tree, result, max_usd, max_tokens, max_minutes, plan_stop, claude, plan_check, now)
    result["master_moved"] = git(repo, "rev-parse", base)[1] != master_before
    if not held and (tree / ".git").exists():
        result["commits"] = git(tree, "log", f"{base}..{branch}", "--format=%h %s")[1].splitlines()
        result["left"] = git(tree, "status", "--porcelain")[1].splitlines()
    write_stub(repo, shut, result, base)
    return result


def drive(task, tree, result, max_usd, max_tokens, max_minutes, plan_stop, claude, plan_check, now) -> None:
    cmd = [*claude, "-p", task, "--append-system-prompt", RULES, "--output-format", "stream-json", "--verbose",
           "--max-budget-usd", str(max_usd), "--permission-mode", "acceptEdits",
           "--allowedTools", "Bash", "Read", "Edit", "Write", "Grep", "Glob", "--disallowedTools", *DENY]
    try:
        proc = subprocess.Popen(cmd, cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        result["why"] = f"could not start claude: {error}"
        return
    lines: queue.Queue = queue.Queue()
    threading.Thread(target=lambda: ([lines.put(line) for line in proc.stdout], lines.put(None)), daemon=True).start()
    started, said, tokens, seen = now(), [], 0, set()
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
            result["cost"] = max(result["cost"], float(event.get("total_cost_usd") or 0))
            if not stop and result["cost"] > max_usd:
                stop = f"dollar cap: ${result['cost']:.2f} over ${max_usd:g}"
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
        needs.append(f"{len(left)} file(s) left uncommitted in the worktree")
    if r.get("master_moved"):
        needs.append(f"WARNING: {base} moved during the run")
    needs.append(f"review and merge yourself: `git diff {base}...{r['branch']}`; nothing was pushed or merged")
    out = [f"# Ready to resume: what the away run left ({r['state']}, {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})",
           f"Branch: {r['branch']}   Folder: {Path(r['worktree']).as_posix()}   Spent: ${r['cost']:.2f}, {r['tokens']:,} tokens",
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
    say(type="assistant", message={"id": f"m{i}", "content": [{"type": "text", "text": text}], "usage": {"input_tokens": 10, "output_tokens": n}})
open("work.txt", "a").write("x\n")
subprocess.run(["git", "add", "work.txt"]); subprocess.run(["git", "-c", "user.name=f", "-c", "user.email=f@f", "commit", "-qm", "fake work"])
if mode == "ok":
    asst(1, 100, "did it\nNext: write the tests\nNeeds Max: pick the name")
    say(type="result", subtype="success", is_error=False, total_cost_usd=0.05, result="did it\nNext: write the tests\nNeeds Max: pick the name")
elif mode == "hog":
    for i in range(1000):
        asst(i, 5000); time.sleep(0.01)
    say(type="result", subtype="success", is_error=False, total_cost_usd=0.05, result="never gets here")
elif mode == "plan":
    say(type="rate_limit_event", rate_limit_info={"unifiedWindows": {"seven_day": {"utilization": 0.95}}})
    time.sleep(30)
'''


def selftest() -> int:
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
            before = git(repo, "rev-parse", "master")[1]
            os.environ["FAKE_MODE"] = mode
            r = run("Fix the flaky test", repo, claude=[sys.executable, str(fake)], plan_check=plan, **caps)
            stubs = sorted((repo / ".git" / shut.FOLDER).glob("*_*.md"))
            text = stubs[-1].read_text(encoding="utf-8") if stubs else ""
            return r, repo, text, git(repo, "rev-parse", "master")[1] == before

        r, repo, text, same = trial("ok")
        if not (r["branch"].startswith("away/") and git(repo, "rev-parse", "--verify", "-q", r["branch"])[0] == 0):
            bad.append("branch not made")
        if r["state"] != "done" or len(r["commits"]) != 1:
            bad.append(f"ok run: {r['state']} {r.get('commits')}")
        if not same or r["master_moved"]:
            bad.append("master moved")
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
        r, repo, text, same = trial("plan", plan_stop=0.9)
        if r["state"] != "capped" or "seven_day" not in r["why"]:
            bad.append(f"plan stop did not stop the run: {r['state']} {r['why']}")
        r, repo, text, same = trial("ok", max_minutes=-1)
        if r["state"] != "capped" or "wall time" not in r["why"]:
            bad.append(f"wall cap did not stop the run: {r['state']} {r['why']}")
    for line in bad:
        print("FAIL:", line, file=sys.stderr)
    print("awayGHM selftest " + ("FAILED" if bad else "passed"))
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    ap = argparse.ArgumentParser(prog="ghm away", description="a capped overnight claude run on its own branch")
    ap.add_argument("task")
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--max-usd", type=float, default=5.0)
    ap.add_argument("--max-tokens", type=int, default=2_000_000)
    ap.add_argument("--max-minutes", type=float, default=120.0)
    ap.add_argument("--plan-stop", type=float, default=0.9)
    a = ap.parse_args(argv)
    r = run(a.task, a.repo, a.max_usd, a.max_tokens, a.max_minutes, a.plan_stop)
    print(f"away {r['state']}: {r['branch']} ({r['worktree']}) {r['why']}".rstrip())
    return {"done": 0, "capped": 3}.get(r["state"], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
