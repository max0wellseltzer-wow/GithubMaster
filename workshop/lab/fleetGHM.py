"""fleet: many small agent jobs over this repo, paid for by a Console API key.

    python workshop/lab/fleetGHM.py --list                 # the jobs and how many items each has; spends nothing
    python workshop/lab/fleetGHM.py --go                   # every job, interleaved, to the end
    python workshop/lab/fleetGHM.py --go --jobs skill-audit,security --cap 20 --workers 6
    python workshop/lab/fleetGHM.py --go --judge-only      # only the judge panel over what is already written

Each item is one headless session (`claude -p --bare`) that may only read: Read, Grep, Glob (the research job also
gets WebFetch). Nothing in the repo is edited. An answer that proposes a change (a docstring, a test, type hints) is
written as text under the out folder for a person or a later session to apply and run.

Money. The key is read from CONSOLE_API_KEY and handed to each session as ANTHROPIC_API_KEY with the public API
as its base URL, so the sessions bill to the Console account and never to the plan this session runs on. With no
key the run refuses to start. There is no dollar cap unless you name one (Max, 2026-12-31). With --cap, a new item starts only while (spent + running items x --each) is under the cap, and
with --each every session carries --max-budget-usd, so the total can pass the cap by at most what one turn of each running
session costs. The last quarter of the cap is held back for the judge panel (--judge-share).

Out folder (default workshop/lab/fleet-out/): <job>/<item>.md per answer, judge/<job>/<item>.<lens>.md per
verdict, ledger.jsonl (one line per session: job, item, cost, turns, ok) and REPORT.md. An item with an answer on
disk is skipped, so a stopped run picks up where it left off.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "workshop" / "lab" / "fleet-out"
KEY_VAR = "CONSOLE_API_KEY"
API = "https://api.anthropic.com"
READ = ["Read", "Grep", "Glob"]
SKIP = ("workshop/archived/", "workshop/lab/fleet-out/", "node_modules/", "graphify-out/")
RULES = ("You are one of many read-only agents working over the repository in the current folder. You cannot edit "
         "files or run commands. Read what you need, then answer in markdown. Claim only what a line you read "
         "shows, and cite it as path:line. Where you could not check something, write NOT CHECKED. No preamble.")


def tracked(*globs: str) -> list[str]:
    """Tracked files matching the git globs, without the archived and generated folders."""
    out = subprocess.run(["git", "ls-files", "--", *globs], cwd=ROOT, capture_output=True, text=True).stdout
    return [p for p in out.splitlines() if not p.startswith(SKIP) and "/archived/" not in p]


def code() -> list[str]:
    return [p for p in tracked("*.py") if not Path(p).name.startswith("test_")]


def skills() -> list[str]:
    return tracked("*SKILL.md")


def folders() -> list[str]:
    count: dict[str, int] = {}
    for p in tracked("*"):
        count[str(Path(p).parent)] = count.get(str(Path(p).parent), 0) + 1
    return sorted(d for d, n in count.items() if n >= 3 and d != ".")


def raising() -> list[str]:
    hit = subprocess.run(["git", "grep", "-lE", r"raise |sys\.exit\(", "--", "*.py"], cwd=ROOT,
                         capture_output=True, text=True).stdout.splitlines()
    keep = set(code())
    return [p for p in hit if p in keep]


def commits() -> list[str]:
    return subprocess.run(["git", "log", "--no-merges", "--format=%h", "-n", "200"], cwd=ROOT, capture_output=True,
                          text=True).stdout.split()


def pulls() -> list[str]:
    """Open pull requests and issues as `number`; none when gh or the remote is not there."""
    try:
        url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True).stdout
        repo = re.search(r"([\w.-]+/[\w.-]+?)(?:\.git)?\s*$", url).group(1)
        got = subprocess.run(["gh", "api", f"repos/{repo}/issues?state=open&per_page=100"], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        rows = json.loads(got.stdout)
        (OUT / "_pulls").mkdir(parents=True, exist_ok=True)
        for row in rows:
            text = f"#{row['number']} {row['title']}\n\n{row.get('body') or ''}"[:20000]
            (OUT / "_pulls" / f"{row['number']}.txt").write_text(text, encoding="utf-8")
        return [str(row["number"]) for row in rows]
    except Exception:
        return []


def show(commit: str) -> str:
    return subprocess.run(["git", "show", "--stat", "--patch", "--format=%h %s%n%n%b", commit], cwd=ROOT,
                          capture_output=True, text=True, errors="replace").stdout[:30000]


# name: (items, prompt with {item}, extra tools). Order here is the order of the interleave.
JOBS: dict[str, tuple] = {
    "skill-audit": (skills, "Audit the skill at {item}. Read it and every file it names. Does it do what its "
                    "description says? Score 1-5 for: description matches body, steps a model can follow, named "
                    "files exist, no step contradicts another. List each defect with path:line and a fix.", []),
    "skill-descriptions": (skills, "Rewrite the description of the skill at {item} so a skill finder picks it for "
                           "the right task and not for the wrong one. Give: the description now, the new one, 8 "
                           "requests that should find it and 8 near misses that should not, and why.", []),
    "card-check": (code, "The repo keeps a one-line card (purpose and symbols) for each file in its card index. "
                   "Find the card or index entry that describes {item} (Grep for its file name in .md and .json "
                   "files outside the file itself). Compare what the card says with the code. Report: stale, "
                   "missing or wrong claims, each with path:line. If no card exists, say so and write one.", []),
    "docstrings": (code, "For {item}: list every function, class and method with no docstring or one that no "
                   "longer matches the code. Write the docstring each should have, as a unified diff.", []),
    "missing-tests": (code, "Does {item} have a test (Grep for imports of it in test_*.py files)? If not, or if "
                      "the tests miss its main behaviour, write a complete pytest file for it in the style of "
                      "the tests next to it: no network, no tokens. Say plainly that the test was NOT RUN.", []),
    "test-review": (lambda: tracked("*test_*.py"), "Review the tests in {item}. For each test: can it fail? "
                    "Flag tests that assert nothing, assert a mock, repeat the code under test, or pass when "
                    "the behaviour breaks. For each flagged test give the change that would make it real.", []),
    "dead-code": (code, "For each function and class defined in {item}, Grep the repo for callers, imports, and "
                  "names in hooks, settings and .md commands. List the ones with no user at all, with the search "
                  "you ran for each. A name used only by its own test counts as unused; say so.", []),
    "folder-readme": (folders, "Write the README.md the folder {item} should have: what is here, what each file "
                      "is for in one line, how to run it, what depends on it. If a README is there, give the "
                      "lines that are stale or missing as a unified diff instead.", []),
    "guard-redteam": (lambda: [p for p in tracked("loadout/guards/*.py") if "install" not in Path(p).name],
                      "{item} is a guard: it should stop or flag something a session does. Read it and say what "
                      "it guards. Then give 20 distinct inputs that try to get past it. For each, trace the "
                      "code and say BLOCKED or PASSES with the line that decides. Rank the real holes; give "
                      "a fix for each.", []),
    "research-verify": (lambda: tracked("workshop/research/*.md"), "Check the note {item}. List each factual "
                        "claim it makes and the source it names. Fetch each source you can reach and say: "
                        "SUPPORTED, NOT SUPPORTED, or NOT CHECKED (source unreachable), with the sentence "
                        "from the source.", ["WebFetch"]),
    "vault-cleanup": (lambda: tracked("workshop/vaults/*.md"), "Tidy the note {item}: broken links (check each "
                      "target exists), tags that do not match the other notes in its folder, text that "
                      "repeats another note (name it), claims that no longer match the repo. Give the fixes "
                      "as a unified diff.", []),
    "security": (code, "Security review of {item}: shell injection, unsafe subprocess or eval, path traversal, "
                 "secrets in code or logs, unsafe deserialisation, files written outside the workspace. For "
                 "each finding: path:line, how it is reached, severity, fix. If clean, say what you checked.", []),
    "type-hints": (code, "Add the missing type hints to {item}, as a unified diff. Read callers where a type is "
                   "not clear from the file. Do not change behaviour. List any hint you were unsure of.", []),
    "error-messages": (raising, "For every raise, sys.exit and printed error in {item}: does the message say "
                       "what went wrong and what to do next, in plain words? Rewrite the ones that do not, as "
                       "a unified diff.", []),
    "commit-history": (commits, "Here is one commit of this repo.\n\n{show}\n\nWrite: a one-line plain summary, "
                       "what changed and why in 3 lines, anything risky or half-done, and its changelog line.",
                       []),
    "pr-triage": (pulls, "Read workshop/lab/fleet-out/_pulls/{item}.txt, an open issue or pull request of this "
                  "repo. Give: a two-line summary, labels, risk (low, medium, high) with the reason, the files "
                  "it touches or would touch, and the next step.", []),
    "eval-set": (skills, "Write an eval set for the skill at {item}: 50 test prompts as a JSON list of objects "
                 "with the keys prompt, should_trigger and expect. Half should trigger the skill and half are "
                 "near misses. Vary length, tone and how directly the need is stated. `expect` says what a "
                 "right answer does, so a judge can grade it.", []),
    "preset-compare": (lambda: tracked("loadout/presets/use/*.json"), "{item} is a preset: rules a session "
                       "works under. Read it and the other presets in its folder. Say what this one changes in "
                       "how a session behaves, where it conflicts with another preset or with itself, which "
                       "rule a model is most likely to ignore and why, and 5 tasks that would show the "
                       "difference between this preset and the nearest other one.", []),
}
LENSES = {
    "correct": "Is every claim true? Open the files it cites and check each path:line. List each false or "
               "unsupported claim.",
    "useful": "Could a maintainer act on this today with no more reading? List what is vague, missing or padded.",
    "harm": "If every proposed change here were applied as written, what would break? Check the callers.",
}
JUDGE = ("An agent was given a job and wrote the answer in the file {path}. Read that file, then judge it "
         "through one lens only. {lens}\n\nEnd with one line: VERDICT: <1-5> <keep|fix|drop>")


def slug(item: str) -> str:
    return re.sub(r"[^\w.-]+", "_", item).strip("_")[:150]


def claude() -> list[str]:
    """The command that starts a session; the tests put a stand-in here."""
    return [shutil.which("claude") or "claude"]


NO_CAP = float("inf")


def ask(prompt: str, tools: list[str], model: str, each: float, timeout: int) -> dict:
    """One headless read-only session on the Console key. Returns {ok, text, cost, turns}."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("ANTHROPIC_", "CLAUDE_CODE_", "CLAUDECODE"))}
    env.update(ANTHROPIC_API_KEY=os.environ[KEY_VAR], ANTHROPIC_BASE_URL=API)
    argv = [*claude(), "-p", prompt, "--bare", "--model", model, "--tools", *tools,
            "--allowedTools", *tools, "--append-system-prompt", RULES, "--output-format", "json",
            *(["--max-budget-usd", str(each)] if each < NO_CAP else []), "--no-session-persistence"]
    said = ""
    try:
        done = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL, errors="replace")
        said = (done.stderr or done.stdout or "")[-400:]
        out = json.loads(done.stdout.strip().splitlines()[-1])
        if isinstance(out, list):
            out = next(e for e in reversed(out) if e.get("type") == "result")
    except subprocess.TimeoutExpired:
        return {"ok": False, "text": f"timed out after {timeout}s", "cost": 0.0, "turns": 0}
    except Exception as err:
        return {"ok": False, "text": f"{type(err).__name__}: {err} {said}", "cost": 0.0, "turns": 0}
    return {"ok": not out.get("is_error") and bool(out.get("result")), "text": str(out.get("result") or out),
            "cost": float(out.get("total_cost_usd") or 0), "turns": int(out.get("num_turns") or 0)}


class Ledger:
    """What has been spent, counted from ledger.jsonl so a second run carries on from the first."""

    def __init__(self, out: Path):
        self.path, self.lock = out / "ledger.jsonl", threading.Lock()
        out.mkdir(parents=True, exist_ok=True)
        self.rows = [json.loads(line) for line in self.path.read_text().splitlines()] if self.path.exists() else []
        self.spent = sum(r["cost"] for r in self.rows)

    def add(self, row: dict) -> None:
        with self.lock:
            self.rows.append(row)
            self.spent += row["cost"]
            with self.path.open("a") as f:
                f.write(json.dumps(row) + "\n")


def work(out: Path, names: list[str], limit: int, reverse: bool = False) -> list[tuple]:
    """(job, item, prompt, tools, answer path) for every item with no answer yet, one job after another in turn."""
    lanes = []
    for name in names:
        items, text, extra = JOBS[name]
        lane = []
        for item in (items()[::-1] if reverse else items())[:limit or None]:
            path = out / name / f"{slug(item)}.md"
            if not path.exists():
                prompt = text.replace("{item}", item)
                if "{show}" in prompt:
                    prompt = prompt.replace("{show}", show(item))
                lane.append((name, item, prompt, READ + extra, path))
        lanes.append(lane)
    return [one for row in zip_longest(*lanes) for one in row if one]


def judging(out: Path) -> list[tuple]:
    todo = []
    for path in sorted(out.glob("*/*.md")):
        if path.parent.name in ("judge", "_pulls"):
            continue
        for lens, text in LENSES.items():
            verdict = out / "judge" / path.parent.name / f"{path.stem}.{lens}.md"
            if not verdict.exists():
                shown = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
                prompt = JUDGE.replace("{path}", str(shown)).replace("{lens}", text)
                todo.append((f"judge/{path.parent.name}", f"{path.stem}.{lens}", prompt, READ, verdict))
    return todo


def drain(todo: list, ledger: Ledger, cap: float, a) -> str:
    """Run the items with a.workers at a time until they are done or the cap is reached. Returns why it stopped."""
    todo, live, fails, why = list(todo), set(), 0, "all done"

    def one(job, item, prompt, tools, path):
        got = ask(prompt, tools, a.model, a.each, a.timeout)
        if got["ok"]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(got["text"] + "\n", encoding="utf-8")
        ledger.add({"job": job, "item": item, "cost": got["cost"], "turns": got["turns"], "ok": got["ok"],
                    "at": time.strftime("%H:%M:%S"), **({} if got["ok"] else {"error": got["text"][:300]})})
        return got["ok"]

    warm = False      # the first session runs alone and writes the shared start of the prompt to the cache; the rest
    with ThreadPoolExecutor(a.workers) as pool:        # read it (route.pool, 2026-12-18: 4 helpers $0.0064 -> $0.0026)
        while todo or live:
            while todo and len(live) < (a.workers if warm else 1):
                held = (len(live) + 1) * a.each if a.each < NO_CAP else 0
                if ledger.spent + held > cap or ledger.spent >= cap:
                    if not live:                       # nothing running that could come in under its limit
                        todo, why = [], "cap"
                    break
                live.add(pool.submit(one, *todo.pop(0)))
            if not live:
                break
            for done in wait(live, return_when=FIRST_COMPLETED)[0]:
                live.discard(done)
                warm = True
                fails = 0 if done.result() else fails + 1
            if fails >= a.stop_after and todo:
                todo, why = [], f"{fails} sessions failed in a row; see the last lines of ledger.jsonl"
            print(f"\r${ledger.spent:7.2f}  done {len(ledger.rows):5d}  running {len(live):2d}  left {len(todo):5d}",
                  end="", flush=True)
    print()
    return f"cap: ${ledger.spent:.2f} spent of ${cap:.2f}" if why == "cap" else why


def report(out: Path, ledger: Ledger, notes: list[str]) -> str:
    by: dict[str, list] = {}
    for row in ledger.rows:
        by.setdefault(row["job"], []).append(row)
    lines = ["# fleet report", "", f"Spent ${ledger.spent:.2f} over {len(ledger.rows)} sessions.", "", *notes, "",
             "| job | answers | failed | spent |", "|---|---|---|---|"]
    for job, rows in sorted(by.items()):
        lines.append(f"| {job} | {sum(r['ok'] for r in rows)} | {sum(not r['ok'] for r in rows)} | "
                     f"${sum(r['cost'] for r in rows):.2f} |")
    marks: dict[str, list[int]] = {}
    for path in out.glob("judge/*/*.md"):
        found = re.findall(r"VERDICT:\s*([1-5])", path.read_text(errors="replace"))
        if found:
            marks.setdefault(f"{path.parent.name}/{path.name.rsplit('.', 2)[0]}", []).append(int(found[-1]))
    split = sorted((k for k, v in marks.items() if max(v) - min(v) >= 2), key=lambda k: min(marks[k]))
    low = sorted(k for k, v in marks.items() if max(v) <= 2)
    lines += ["", f"## Judges disagreed ({len(split)})", "", *[f"- {k}: {marks[k]}" for k in split], "",
              f"## Every judge marked 2 or lower ({len(low)})", "", *[f"- {k}" for k in low], ""]
    text = "\n".join(lines)
    (out / "REPORT.md").write_text(text, encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true", help="the jobs and their item counts; spends nothing")
    ap.add_argument("--go", action="store_true", help="run; without it nothing is spent")
    ap.add_argument("--jobs", default="", help="comma list of job names; default all")
    ap.add_argument("--cap", type=float, default=NO_CAP, help="dollars this out folder may reach in total (default: no cap)")
    ap.add_argument("--each", type=float, default=NO_CAP, help="dollars one session may spend (default: no cap)")
    ap.add_argument("--judge-share", type=float, default=0.25, help="part of the cap kept for the judge panel")
    ap.add_argument("--judge-only", action="store_true")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0, help="at most this many items per job")
    ap.add_argument("--reverse", action="store_true",
                    help="take each job's items last first, so a second run with its own --out does not repeat the first")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--timeout", type=int, default=900, help="seconds one session may take")
    ap.add_argument("--stop-after", type=int, default=8, help="stop after this many failures in a row")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    names = [n for n in a.jobs.split(",") if n] or list(JOBS)
    if bad := [n for n in names if n not in JOBS]:
        print(f"no such job: {', '.join(bad)}. Jobs: {', '.join(JOBS)}")
        return 2
    if a.list or not a.go:
        for name in names:
            print(f"{len(JOBS[name][0]()):5d}  {name}")
        print(f"\nplus judge: {len(LENSES)} verdicts per answer. Nothing was spent; add --go to run.")
        return 0
    if not os.environ.get(KEY_VAR):
        print(f"{KEY_VAR} is not set, so nothing was started. The fleet only runs on a Console API key: set it as "
              f"an environment variable of the environment and start a new session.")
        return 2
    ledger, notes = Ledger(a.out), []
    if not a.judge_only:
        notes.append("Jobs stopped: " + drain(work(a.out, names, a.limit, a.reverse), ledger, a.cap * (1 - a.judge_share) if a.cap < NO_CAP else NO_CAP, a))
    notes.append("Judges stopped: " + drain(judging(a.out), ledger, a.cap, a))
    print(report(a.out, ledger, notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
