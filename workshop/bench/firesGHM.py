#!/usr/bin/env python3
"""firesGHM: many red runs, how many causes? And what is every pull request waiting for?

    python -B workshop/bench/firesGHM.py [OWNER/REPO] [--runs 300]    causes, biggest first, the queue, one thing to do now
    python -B workshop/bench/firesGHM.py [OWNER/REPO] --mine BRANCH   is this branch's red its own, or was it burning already?
    python -B workshop/bench/firesGHM.py [OWNER/REPO] --json FILE     the same as data
    python -B workshop/bench/firesGHM.py --selftest

OWNER/REPO is the origin of the folder you stand in when you leave it out. The test that shows up in the most red runs is
one cause; the runs it is in are explained; then the rest are looked at again. A run whose every job was green and one
never got a machine is counted as that, not as a broken test.
Measured 2026-12-24: 121 red runs of the last 300 had 14 causes; in 78 every test that ran was green and no Mac had come.
It reads GitHub through `gh api` (GET only) and changes nothing there. For runs that wait although a newer commit has
replaced them it prints the commands that would cancel them and never runs those: ci.yml keeps every master run on
purpose, so cancelling is the owner's choice. Finished logs are kept in ~/.cache/ghm/fires/, because they never change.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

CACHE = Path.home() / ".cache/ghm/fires"
FAILED = re.compile(r"^(?:\S+Z )?FAILED  (\S.*?)\s*$", re.M)
RED = {"failure", "timed_out"}


def gh(path: str, raw: bool = False):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=not raw, errors=None if raw else "replace")
    if r.returncode: return None
    return r.stdout.decode("utf-8", "replace") if raw else json.loads(r.stdout or "null")


def when(s: str) -> datetime: return datetime.fromisoformat(s.replace("Z", "+00:00"))
def mins(a: str, b: str) -> float: return (when(b) - when(a)).total_seconds() / 60


def kept(name: str, make):
    f = CACHE / name
    try: return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError): pass
    got = make()
    if got is not None: f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(got), encoding="utf-8")
    return got


def tests_in(log: str) -> list[str]:
    return sorted({m for m in FAILED.findall(log) if not m.startswith("(")})


def fetch(repo: str, want: int) -> tuple[list, dict]:
    runs = []
    for p in range(1, (want + 99) // 100 + 1):
        got = gh(f"repos/{repo}/actions/runs?per_page=100&page={p}")
        if not got or not got["workflow_runs"]: break
        runs += [{k: r[k] for k in ("id", "event", "status", "conclusion", "head_branch", "head_sha", "created_at", "updated_at", "path", "run_attempt")} | {"title": r["display_title"]} for r in got["workflow_runs"]]
    runs = runs[:want]
    def jobs(r):
        def ask():
            out = []
            for p in (1, 2):
                got = gh(f"repos/{repo}/actions/runs/{r['id']}/jobs?per_page=100&page={p}")
                if got is None: return None
                out += [{"id": j["id"], "name": j["name"], "status": j["status"], "conclusion": j["conclusion"], "on": ",".join(j["labels"]), "from": j["started_at"], "to": j["completed_at"], "made": j["created_at"], "step": next((s["name"] for s in j.get("steps") or [] if s["conclusion"] in RED), "")} for j in got["jobs"]]
                if len(got["jobs"]) < 100: break
            return out
        slug = repo.replace("/", "_")
        got = kept(f"{slug}/jobs/{r['id']}-{r['run_attempt']}.json", ask) if r["status"] == "completed" else ask()
        for j in got or []:
            if j["conclusion"] in RED:
                j["tests"] = kept(f"{slug}/logs/{j['id']}.json", lambda: (lambda t: None if t is None else tests_in(t))(gh(f"repos/{repo}/actions/jobs/{j['id']}/logs", True))) or []
        return got or []
    need = [r for n, r in enumerate(runs) if r["status"] != "completed" or r["conclusion"] in RED or n < 60 and r["conclusion"] == "success"]
    with ThreadPoolExecutor(8) as pool: got = dict(zip([r["id"] for r in need], pool.map(jobs, need)))
    return runs, got


def causes(runs: list, jobs: dict) -> list[dict]:
    """The test that shows up in the most red runs is a cause; the runs it is in are explained; look again at the rest."""
    red = {}
    for r in runs:
        names = defaultdict(set)
        for j in jobs.get(r["id"], []):
            if j["conclusion"] in RED:
                for t in j["tests"] or [f"step: {j['step'] or j['name']}"]: names[t].add(j["name"])
        if not names and r["conclusion"] in RED:      # every job that ran was green, but some never got a machine
            for j in jobs.get(r["id"], []):
                if j["conclusion"] == "cancelled": names[f"no machine came: {j['on']}"].add(j["name"])
        if names: red[r["id"]] = names
    by, out, left = {r["id"]: r for r in runs}, [], set(red)
    while left:
        n = Counter(t for i in left for t in red[i]); top = min(n, key=lambda t: (-n[t], t)); mine = [i for i in left if top in red[i]]
        with_ = Counter(t for i in mine for t in red[i] if t != top); rs = sorted((by[i] for i in mine), key=lambda r: r["created_at"])
        places = sorted({p for i in mine for p in red[i][top]})
        out.append({"test": top, "runs": len(mine), "also": [t for t, c in with_.items() if c >= .8 * len(mine) and len(mine) > 1], "where": places, "branches": sorted({r["head_branch"] for r in rs}), "first": rs[0]["created_at"], "last": rs[-1]["created_at"], "waited": round(sum(mins(r["created_at"], r["updated_at"]) for r in rs)), "ids": mine})
        left -= set(mine)
    done = [r for r in runs if r["status"] == "completed" and r["conclusion"] in ({"success"} | RED)]
    def went_well(run, places):                     # a draft's run has no Mac job: it says nothing about a Mac's trouble
        return run["id"] not in jobs or any(j["name"] in places and j["conclusion"] == "success" for j in jobs[run["id"]])
    for c in out:   # still burning, unless at least 3 runs since did the same job and it went well
        c["since"] = sum(1 for r in done if r["created_at"] > c["last"] and r["id"] not in c["ids"] and went_well(r, c["where"]))
        stuck = {j["on"] for js in jobs.values() for j in js if j["status"] == "queued"}
        c["out"] = c["since"] >= 3 and not (c["test"].startswith("no machine came: ") and c["test"][17:] in stuck)
    return out


def queue(runs: list, jobs: dict, now: datetime) -> dict:
    wait, busy = defaultdict(list), Counter()
    for r in runs:
        for j in jobs.get(r["id"], []):
            if j["status"] == "queued": wait[j["on"]].append((j["made"], r["id"]))
            elif j["status"] == "in_progress": busy[j["on"]] += 1
    newest = {}
    for r in runs: newest.setdefault((r["head_branch"], r["event"], r["path"]), r["id"])      # newest first, as GitHub lists them
    old = [r for r in runs if r["status"] != "completed" and newest[(r["head_branch"], r["event"], r["path"])] != r["id"]]
    idle = [r for r in old if all(j["status"] in ("completed", "queued") for j in jobs.get(r["id"], [])) and all(j["conclusion"] in (None, "", "success", "skipped") for j in jobs.get(r["id"], []))]
    return {"waiting": [{"on": k, "jobs": len(v), "oldest_h": round((now - when(min(v)[0])).total_seconds() / 3600, 1), "running": busy[k], "replaced": sum(1 for _, i in v if i in {r["id"] for r in idle})} for k, v in sorted(wait.items(), key=lambda x: -len(x[1]))],
            "replaced": [{"id": r["id"], "branch": r["head_branch"], "sha": r["head_sha"][:9], "title": r["title"], "at": r["created_at"], "waits_for": sorted({j["on"] for j in jobs.get(r["id"], []) if j["status"] == "queued"})} for r in idle]}


def report(repo: str, runs: list, jobs: dict, now: datetime) -> dict:
    cs = causes(runs, jobs); ended = [r for r in runs if r["conclusion"] in ({"success"} | RED)]
    q = queue(runs, jobs, now); red = [r for r in ended if r["conclusion"] in RED]
    burning = [c for c in cs if not c["out"]]
    if q["waiting"] and q["waiting"][0]["replaced"] * 2 >= q["waiting"][0]["jobs"] and q["waiting"][0]["jobs"] >= 6: w = q["waiting"][0]; do = f"Clear the line for {w['on']}: {w['replaced']} of its {w['jobs']} waiting jobs belong to commits a newer one has already replaced."
    elif burning: do = f"Look at “{burning[0]['test']}” first: it is behind {burning[0]['runs']} red runs on {len(burning[0]['branches'])} branches."
    else: do = "Nothing is burning and nothing is stuck."
    return {"repo": repo, "at": now.isoformat(timespec="minutes"), "from": runs[-1]["created_at"] if runs else "", "runs": len(runs), "ended": len(ended), "red": len(red), "causes": cs, "queue": q, "do": do}


def say(rep: dict) -> None:
    print(f"{rep['repo']}: {rep['red']} of {rep['ended']} finished runs were red. {len(rep['causes'])} causes.\n")
    for c in rep["causes"][:8]:
        print(f"  {c['runs']:3} runs  {c['test']}" + (f"  (with {', '.join(c['also'])})" if c["also"] else "")); state = f"quiet for {c['since']} runs" if c["out"] else "STILL BURNING"; print(f"            {state}, last seen {c['last'][:16]}, {len(c['branches'])} branches, only on {', '.join(c['where'][:3])}")
    for w in rep["queue"]["waiting"]: print(f"\n  {w['jobs']} jobs wait for {w['on']} ({w['running']} running, the oldest since {w['oldest_h']} h). {w['replaced']} are for replaced commits.")
    print(f"\nDo now: {rep['do']}")
    if rep["queue"]["replaced"]:
        print("These would cancel the replaced runs (this never does it for you, and each cancelled commit loses its own Mac proof):")
        for r in rep["queue"]["replaced"]: print(f"  gh api -X POST repos/{rep['repo']}/actions/runs/{r['id']}/cancel   # {r['branch']} {r['sha']} {r['title'][:50]}")


def mine(rep: dict, branch: str) -> int:
    got = [c for c in rep["causes"] if branch in c["branches"]]
    if not got: print(f"No red run on {branch} in the last {rep['runs']} runs."); return 0
    for c in got: print(f"{c['test']}: " + (f"NOT YOURS. Also red on {len(c['branches']) - 1} other branches, first seen {c['first'][:16]}." if len(c["branches"]) > 1 else "YOURS. No other branch has it."))
    return 1


def selftest() -> int:
    run = lambda i, b, c, at, s="completed": {"id": i, "event": "push" if b == "master" else "pull_request", "status": s, "conclusion": c, "head_branch": b, "head_sha": "a" * 40, "created_at": f"2026-01-01T{at:02}:00:00Z", "updated_at": f"2026-01-01T{at:02}:30:00Z", "path": "ci", "title": "t", "run_attempt": 1}  # noqa: E731
    job = lambda n, c, tests=(), s="completed", on="mac": {"id": 1, "name": n, "status": s, "conclusion": c, "on": on, "from": None, "to": None, "made": "2026-01-01T01:00:00Z", "step": "x", "tests": list(tests)}  # noqa: E731
    runs = [run(9, "master", None, 9, "queued"), run(8, "master", None, 8, "queued"), run(7, "c", "success", 7), run(6, "c", "success", 6), run(5, "c", "success", 5), run(4, "a", "failure", 4), run(3, "b", "failure", 3), run(2, "a", "failure", 2)]
    jobs = {4: [job("mac", "failure", ["own"])], 3: [job("mac", "failure", ["shared", "twin"])], 2: [job("mac", "failure", ["shared", "twin"])], 9: [job("mac", None, s="queued")], 8: [job("mac", None, s="queued"), job("linux", "success", on="linux")]}
    cs = causes(runs, jobs); assert [(c["test"], c["runs"], c["also"]) for c in cs] == [("shared", 2, ["twin"]), ("own", 1, [])], cs
    assert cs[0]["out"] and cs[0]["branches"] == ["a", "b"] and cs[0]["waited"] == 60
    q = queue(runs, jobs, when("2026-01-01T11:00:00Z")); assert [r["id"] for r in q["replaced"]] == [8] and q["waiting"] == [{"on": "mac", "jobs": 2, "oldest_h": 10.0, "running": 0, "replaced": 1}], q
    assert causes([run(1, "a", "failure", 1)], {1: [job("m", "cancelled"), job("l", "success", on="linux")]})[0]["test"] == "no machine came: mac"
    jobs[8][1]["conclusion"] = "failure"; assert not queue(runs, jobs, when("2026-01-01T11:00:00Z"))["replaced"], "a replaced run that is red still has something to say"
    jobs[8][1]["conclusion"] = "success"; now, said = when("2026-01-01T11:00:00Z"), io.StringIO(); rep = report("o/r", runs, jobs, now); assert (rep["red"], rep["ended"], rep["do"]) == (3, 6, "Nothing is burning and nothing is stuck."), rep
    with contextlib.redirect_stdout(said): say(rep); codes = [mine(rep, b) for b in ("a", "b", "nosuch")]
    for want in ("3 of 6 finished runs were red. 2 causes.", "  2 runs  shared  (with twin)", "quiet for 3 runs", "2 jobs wait for mac (0 running, the oldest since 10.0 h)", "shared: NOT YOURS. Also red on 1 other", "own: YOURS.", "No red run on nosuch"): assert want in said.getvalue(), (want, said.getvalue())
    assert codes == [1, 1, 0] and said.getvalue().count("/cancel") == 1, codes
    late = [run(20 + i, "z", "failure", 10) for i in range(2)] + runs; hot = report("o/r", late, {**jobs, 20: [job("l", "failure", ["hot"])], 21: [job("l", "failure", ["hot"])]}, now); assert hot["do"].startswith("Look at “hot” first: it is behind 2 red runs on 1 branches"), hot["do"]
    draft = [run(40 + i, "d", "success", 10) for i in range(4)] + [run(1, "a", "failure", 1)]; nomac = {40 + i: [job("linux", "success", on="linux")] for i in range(4)}
    assert not causes(draft, {**nomac, 1: [job("mac", "failure", ["t"])]})[0]["out"], "runs with no such job do not put it out"
    line = [run(30 + i, "master", None, 10, "queued") for i in range(6)]; full = report("o/r", line, {r["id"]: [job("mac", None, s="queued")] for r in line}, now); assert full["do"].startswith("Clear the line for mac: 5 of its 6"), full["do"]
    with contextlib.redirect_stdout(io.StringIO()) as said: say(full)
    assert said.getvalue().count("/cancel") == 5
    stuck = causes([run(9, "q", None, 9, "queued"), *[run(i, "c", "success", i) for i in (8, 7, 6)], run(1, "a", "failure", 1)], {1: [job("m", "cancelled")], 9: [job("m", None, s="queued")]}); assert not stuck[0]["out"], "a machine still waited for is still burning, however many went green since"
    assert tests_in("2026-12-19T01:00:00.1Z FAILED  kits/a.py\nFAILED (1 of 2): kits/a.py\nok  b\n") == ["kits/a.py"]
    print("firesGHM selftest OK"); return 0


def origin() -> str:
    url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
    got = re.search(r"([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url.replace(":", "/"))
    return got.group(1) if got else ""


def main(argv: list[str]) -> int:
    if "--selftest" in argv: return selftest()
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv[:-1] else d  # noqa: E731
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); print("next: python -B workshop/bench/firesGHM.py --runs 300"); return 2
    repo = argv[0] if not argv[0].startswith("--") else origin()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo): print(f"No GitHub repo to read ({repo or 'this folder has no origin'}): name it, OWNER/REPO"); return 2
    rep = report(repo, *fetch(repo, int(opt("--runs", 300))), datetime.now(timezone.utc))
    if not rep["runs"]: print("No runs could be read. Is `gh` signed in, and does the repo use Actions?"); return 2
    if opt("--mine"): return mine(rep, opt("--mine"))
    if opt("--json"): Path(opt("--json")).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    say(rep); return 0


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:]); sys.stdout.flush()
    except BrokenPipeError:                              # piped into `head`, which had enough
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno()); code = 0
    raise SystemExit(code)
