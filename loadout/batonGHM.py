"""batonGHM: GithubMaster carries the work and its proof; a runner that keeps state (fab0) holds it when it must wait.

    python -B loadout/batonGHM.py list                     the lines: what each is for
    python -B loadout/batonGHM.py start LINE [args]        code walks every step code can do, and stops at the first it cannot
    python -B loadout/batonGHM.py say WORD "what you saw" [--proof "command"]    your answer to the step it stopped at, and on
    python -B loadout/batonGHM.py go                       the same step again, after a tool broke
    python -B loadout/batonGHM.py hand                     give the baton up here: another session goes on from this step
    python -B loadout/batonGHM.py take ENVELOPE.json|-     go on from a fab0 step's envelope, on any machine with the branch
    python -B loadout/batonGHM.py recheck ENVELOPE.json|-  run every code step of the trail again at its own commit
    python -B loadout/batonGHM.py show LINE | check | stations | pipeline LOGIN | ci OWNER/NAME
    python -B loadout/batonGHM.py run STATION [args]       one tool, one typed answer: {verdict, say, count, exit, seconds, receipt}
      options: --ws DIR (default: here)   --repo OWNER/NAME   --yes (a step that spends)   --limit SECONDS   --here (see hand)
    python -B loadout/batonGHM.py --selftest

Why (2026-12-24): 44 ways to run GHM on fab0 were saved there and 35 of them started. 9 ended at their first check with
nobody to wait for, so a runner gave them nothing; the others stopped where a person, a day or another session had to come
first, which GHM cannot hold: its state dies with the machine. And fab0's own guide says a `done` proves only that the
worker said so, which GHM can mend: it runs the check itself. So each keeps the half it is good at.

GHM's half: the steps. A station (baton/stations.txt) says once how to read a tool, and it answers clear, found or unsure;
a tool that did not run is `broke`, never an answer. Code walks from station to station with no model in between, writes
what each said in the trail, and asks a mind only where the line says `mind`.
fab0's half: the waits. One pipeline (`pipeline LOGIN` prints it) serves every line: a step that must carry a trail, your
yes, no or redo, four clocks, and a record of who said what. A line that never waits never touches it.

A line (baton/lines.txt):

    line NAME: what it is for
      visits N                                               no step runs more often than this (default 5)
      STATE = run STATION [args] -> clear done, found ok     code does it; {*} is what `start` was given; `*` is any answer
      STATE = mind SKILL a|b -> a next, b done               a session does it, with that GHM skill
      STATE = ask 7d "question" -> yes next, no dropped      only the owner's word: yes, no or redo; silence drops it
      STATE = wait 1d -> timeout next, no dropped            a clock (20m, 1h, 1d, 7d); the owner's word may come first

`done` and `dropped` end a line. The baton lies in the checkout's own .git (baton.json), so it is never committed.
Standard library only. It never calls fab0 and never sends the owner's word: it prints what the step is to be completed with.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LINES, STATIONS = HERE / "baton" / "lines.txt", HERE / "baton" / "stations.txt"
DOORS = {"ghm": "loadout/ghmGHM.py", "bench": "workshop/bench/", "load": "loadout/", "build": "workshop/build/"}
VERDICTS, WORDS, CLOCKS = ("clear", "found", "unsure"), ("yes", "no", "redo"), ("20m", "1h", "1d", "7d")
ENDS = ("done", "dropped")
STATE = re.compile(r"^[a-z][a-z0-9_-]{0,62}$")
RULE = re.compile(r"^(?:exit (\d+) (\w+)|(found|clear|unsure|say|count) /(.*)/|(writes|pays|first))$")


def paragraphs(path: Path):
    """(line number, [text]) for each block of lines; comments are left out."""
    block, first = [], 0
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines() + [""], 1):
        text = re.sub(r"(^|\s\s)#.*$", "", raw).rstrip()
        if text:
            first, block = first or number, block + [text]
        elif block and not raw.strip():
            yield first, block
            block, first = [], 0


def stations(path: Path = STATIONS) -> dict:
    out = {}
    for number, (head, *rules) in paragraphs(path):
        name, _, command = head.partition(": ")
        station = {"command": command.split(), "exits": {0: "clear"}, "flags": set(), "where": f"{path.name}:{number}", "bad": []}
        for rule in rules:
            hit = RULE.match(rule.strip())
            if not hit:
                station["bad"].append(f"{path.name}:{number}: {name}: cannot read {rule.strip()!r}")
            elif hit[1]:
                station["exits"][int(hit[1])] = hit[2]
            elif hit[3]:
                station[hit[3]] = re.compile(hit[4])
            else:
                station["flags"].add(hit[5])
        if name in out or not STATE.match(name) or not command:
            station["bad"].append(f"{path.name}:{number}: {name!r}: a second one, or a name or command that does not fit")
        if set(station["exits"].values()) - set(VERDICTS):
            station["bad"].append(f"{path.name}:{number}: {name}: exit codes mean {', '.join(VERDICTS)}")
        out[name] = station
    return out


def argv(station: dict, args: list, ws: str, repo: str, root: Path = ROOT) -> list:
    door, *rest = station["command"]
    if door == "ghm":
        tool = root / DOORS["ghm"]
    else:
        tool, rest = Path(ws) / rest[0] if door == "here" else root / (DOORS[door] + rest[0]), rest[1:]
    words = []
    for word in rest:
        if word == "{*}":
            words += args
            continue
        spot = re.fullmatch(r"\{(\d)\}", word)
        if spot and int(spot[1]) > len(args):
            raise SystemExit(f"REFUSED: {' '.join(station['command'])} needs {spot[1]} argument(s)")
        words.append(args[int(spot[1]) - 1] if spot else word.replace("{ws}", ws).replace("{repo}", repo))
    return [sys.executable, "-B", str(tool.resolve()), *words]


def read_answer(station: dict, exit_code: int, out: str, err: str = "") -> dict:
    """What a tool printed, as an answer. The words win over the exit code, `unsure` wins over all, and a tool that
    fell over (a traceback, or an exit code the station does not know) is `broke`, whatever it printed first."""
    lines = [line.rstrip() for line in out.splitlines() if line.strip()]
    said = lambda key: [hit for line in lines if key in station for hit in [station[key].search(line)] if hit]
    told = said("say")
    verdict = station["exits"].get(exit_code, "broke")
    if verdict != "broke" or said("unsure"):
        verdict = next((v for v in ("unsure", "found", "clear") if said(v)), verdict)
    if "Traceback (most recent call last)" in err:
        verdict = "broke"
    spoke = told[0 if "first" in station["flags"] else -1].string if told else ""
    say = (spoke or (lines or err.strip().splitlines() or ["(it printed nothing)"])[-1]).strip()
    counts = said("count")
    count = (int(counts[-1][1]) if counts[-1].re.groups == 1 and counts[-1][1].isdigit() else len(counts)) if counts else 0
    return {"verdict": verdict, "say": say[:300], "count": count}


def answer_for(argv: list, exit_code: int, out: str, err: str = "") -> dict | None:
    """The answer a `ghm` command just gave, read by the station that wraps it (`ghm --json` asks), or None when no
    station does. The station whose own words are all in the command, and most of them, is the one: `fix --plan` over
    `fix`. A command asked for its help or its own JSON says neither yes nor no, so it has no answer."""
    best = None
    if {"--help", "-h", "--json"} & set(argv):
        return None
    for station in stations().values():
        first, *words = station["command"]
        words = [w for w in words if "{" not in w]
        if first == "ghm" and words[:1] == argv[:1] and set(words) <= set(argv) and (not best or len(words) > best[0]):
            best = (len(words), station)
    return read_answer(best[1], exit_code, out, err) if best else None


def run(name: str, args: list, ws: str = ".", repo: str = "", yes: bool = False, known: dict | None = None,
        limit: float = 900, root: Path = ROOT) -> dict:
    station = (known or stations()).get(name)
    if not station:
        raise SystemExit(f"REFUSED: no station named {name} (batonGHM.py stations)")
    if "pays" in station["flags"] and not yes:
        raise SystemExit(f"REFUSED: {name} spends money: add --yes when the owner said so")
    started = time.time()
    try:
        ran = subprocess.run(argv(station, args, ws, repo, root), capture_output=True, text=True, encoding="utf-8",
                             errors="replace", stdin=subprocess.DEVNULL, cwd=str(root), timeout=limit)
    except subprocess.TimeoutExpired:
        return {"station": name, "verdict": "broke", "say": f"it was still running after {limit:g} s and was stopped",
                "count": 0, "exit": -1, "seconds": round(time.time() - started, 1), "receipt": ""}
    answer = read_answer(station, ran.returncode, ran.stdout, ran.stderr)
    return {"station": name, **answer, "exit": ran.returncode, "seconds": round(time.time() - started, 1),
            "receipt": hashlib.sha256((ran.stdout + ran.stderr).encode()).hexdigest()[:12]}


def ci(repo: str, ws: str = ".") -> int:
    """GitHub's checks on this checkout's commit: all green (0), one red (1), or not all through yet (3). None at all
    (GitHub Actions runs nothing since 2026-12-31): the local gate's record decides, green (0) when verifyGHM or
    ship.py gate proved exactly HEAD's files here (hookkit.proved), else red (1): nothing proved it."""
    sha = git(ws, "rev-parse", "HEAD")
    ran = subprocess.run(["gh", "api", f"repos/{repo}/commits/{sha}/check-runs?per_page=100"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    if ran.returncode:
        print(f"CI UNREAD: {ran.stderr.strip()[:200]}")
        return 2
    runs = json.loads(ran.stdout)["check_runs"]
    red = sorted({r["name"] for r in runs if r["conclusion"] in ("failure", "timed_out", "cancelled", "action_required")})
    open_ = [r for r in runs if r["status"] != "completed"]
    if not runs:
        sys.path.insert(0, str(Path(__file__).resolve().parent / "kits"))
        import hookkit
        proof = hookkit.proved(ws, "HEAD")
        print(f"CI at {sha[:9]}: 0 checks on GitHub; " + (f"the local gate proved these files ({proof.split(' ', 2)[-1]})"
              if proof else "1 red: nothing proved these files here (run python -B workshop/bench/verifyGHM.py)"))
        return 0 if proof else 1
    print(f"CI at {sha[:9]}: {len(runs)} checks, {len(red)} red, {len(open_)} still running" + "".join(f"; {name}" for name in red[:5]))
    return 1 if red else 3 if open_ else 0


# ---- lines -------------------------------------------------------------------------------------------------

def lines(path: Path = LINES) -> dict:
    out = {}
    for number, (head, *body) in paragraphs(path):
        name, _, what = head.removeprefix("line ").partition(": ")
        line = {"name": name, "for": what, "visits": 5, "states": {}, "bad": []}
        if not head.startswith("line ") or name in out or not STATE.match(name) or not what:
            line["bad"].append(f"{path.name}:{number}: starts with `line NAME: what it is for`, each name once")
        for text in (raw.strip() for raw in body):
            state, eq, rule = text.partition(" = ")
            doing, _, arrows = rule.partition(" -> ")
            verb, *args = shlex.split(doing) or [""]
            moves = [one.split(" ") for one in arrows.split(", ")]
            if re.match(r"^visits \d+$", text):
                line["visits"] = int(text.split()[1])
            elif not eq or verb not in ("run", "mind", "ask", "wait") or not args or any(len(m) != 2 for m in moves):
                line["bad"].append(f"{name}: cannot read `{text}`")
            else:
                line["states"][state] = {"verb": verb, "args": args, "moves": dict(moves)}
        out[name] = line
    return out


def told_by(state: dict) -> tuple:
    """Every answer a step can have: only these move the baton."""
    if state["verb"] == "mind":
        return tuple(state["args"][1].split("|")) if len(state["args"]) > 1 else ()
    return VERDICTS if state["verb"] == "run" else (*WORDS, "timeout")


def skills() -> dict:
    """{name: path} of every skill here, by the `name:` line sessions load it by."""
    found = ((p, re.search(r"^name:\s*(.+)$", p.read_text(encoding="utf-8", errors="replace")[:600], re.M))
             for root in (HERE / "skills", ROOT / ".claude" / "skills") for p in root.rglob("SKILL.md"))
    return {hit[1].strip("\"' "): path for path, hit in found if hit}


def faults(line: dict, known: dict, have: dict) -> list:
    """Why this line cannot be walked to an end, before anyone starts it."""
    name, bad, states = line["name"], list(line["bad"]), line["states"]
    for key, state in states.items():
        verb, args, moves = state["verb"], state["args"], state["moves"]
        say = lambda why: bad.append(f"{name}: {key}: {why}")
        for word, to in moves.items():
            if to not in states and to not in ENDS:
                say(f"{word} leads to {to}, which is no step")
            if word not in (*told_by(state), "*"):
                say(f"{word} is no answer of it ({', '.join(told_by(state))})")
        if verb == "run" and args[0] not in known:
            say(f"no station named {args[0]}")
        if verb == "mind" and (args[0] not in have or len(args) < 2):
            say(f"mind takes a GHM skill and its answers a|b; no skill named {args[0]}")
        if verb == "mind" and "*" not in moves and set(told_by(state)) - set(moves):
            say(f"{', '.join(sorted(set(told_by(state)) - set(moves)))} leads nowhere")
        if verb == "ask" and (args[0] != "7d" or not args[1:] or "yes" not in moves):
            say('ask takes 7d, a question in quotes, and where yes leads')
        if verb == "wait" and (args[0] not in CLOCKS or "timeout" not in moves):
            say(f"wait takes one of {', '.join(CLOCKS)}, and where timeout leads")
        if verb == "run" and "pays" in known.get(args[0], {"flags": ()})["flags"] \
                and not any(s["verb"] == "ask" and s["moves"].get("yes") == key for s in states.values()):
            say(f"{args[0]} spends money, and no yes leads to it")
    reached, todo = set(), list(states)[:1]
    while todo:
        now = todo.pop()
        if now not in reached:
            reached.add(now)
            todo += states.get(now, {"moves": {}})["moves"].values()
    bad += [f"{name}: nothing leads to {lost}" for lost in states if lost not in reached]
    return bad if reached & set(ENDS) else [*bad, f"{name}: it never ends"]


def check(every: dict, known: dict, have: dict) -> int:
    bad = [fault for station in known.values() for fault in station["bad"]]
    bad += [f"{s['where']}: {n}: its tool {s['command'][1]} is not here" for n, s in known.items()
            if s["command"][0] in ("bench", "load", "build") and not (ROOT / (DOORS[s["command"][0]] + s["command"][1])).is_file()]
    bad += [fault for line in every.values() for fault in faults(line, known, have)]
    print("\n".join(bad + [f"BATON {f'FAILED: {len(bad)} faults' if bad else 'OK'} ({len(every)} lines, {len(known)} stations)"]))
    return 1 if bad else 0


def draw(line: dict) -> str:
    who = {"run": "code", "mind": "mind", "ask": "you", "wait": "clock"}
    return "\n".join([f"{line['name']}: {line['for']}"] + [
        f"  {who[s['verb']]:6}{key:10} {' '.join(s['args'])}   -> " + ", ".join(f"{w} {to}" for w, to in s["moves"].items())
        for key, s in line["states"].items()])


# ---- the baton ---------------------------------------------------------------------------------------------

def git(ws: str, *words: str) -> str:
    ran = subprocess.run(["git", "-C", str(ws), *words], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if ran.returncode:
        raise SystemExit(f"REFUSED: git {' '.join(words)} in {ws}: {ran.stderr.strip()[:200]}")
    return ran.stdout.strip()


def held(ws: str) -> Path:
    return Path(ws).resolve() / git(ws, "rev-parse", "--git-path", "baton.json")


def stand(ws: str) -> dict:
    """The commit this checkout is on, and `loose` when it holds more than that commit."""
    loose = {"loose": True} if git(ws, "status", "--porcelain", "--untracked-files=no") else {}
    return {"commit": git(ws, "rev-parse", "HEAD"), **loose}


def files(ws: str) -> set:
    """What this checkout holds beside its commit, new files too (what git ignores is left out)."""
    raw = subprocess.run(["git", "-C", ws, "status", "--porcelain", "-z", "--no-renames", "-uall"], capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stdout
    return {row[3:] for row in raw.split("\0") if len(row) > 3}


def unkept(baton: dict, ws: str) -> list:
    """The files a step of this baton wrote that are in no commit yet: until they are, no commit can be said to be mended."""
    return sorted(set(baton.get("wrote") or []) & files(ws))


def step(baton: dict, by: str, verdict: str, say: str, ws: str, **more) -> None:
    """One more row of the trail: which step, who answered (code, mind, owner, clock), what, and on which commit."""
    baton["trail"].append({"state": baton["at"], "by": by, "verdict": verdict, "say": say[:300], **stand(ws), **more})


def pushed(ws: str, commit: str, branch: str) -> bool:
    """Whether another machine can get this commit. A clone of one branch keeps no trace of what it pushed to another, so
    the remote itself is asked (the first real baton was refused its hand-over for that, 2026-12-24)."""
    ask = lambda *words: subprocess.run(["git", "-C", ws, *words], capture_output=True, text=True, encoding="utf-8").stdout
    return bool(ask("branch", "-r", "--contains", commit).strip()) \
        or any(ask("ls-remote", remote, f"refs/heads/{branch}").startswith(commit) for remote in ask("remote").split())


def move(baton: dict, line: dict, word: str) -> None:
    moves = line["states"][baton["at"]]["moves"]
    to = moves.get(word, moves.get("*", "dropped" if word in ("no", "timeout") else ""))
    if not to:
        raise SystemExit(f"REFUSED: {word} leads nowhere from {baton['at']} (it takes {', '.join(moves)})")
    baton["at"] = to


def walk(baton: dict, every: dict, known: dict, ws: str, repo: str, yes: bool = False, limit: float = 1800) -> str:
    """Code goes from step to step until something that is not code must answer. Returns why it stopped:
    done, dropped, mind, ask, wait, broke, visits or keep (a tool wrote files, and they must be committed before anything is
    said of them: a repair that put a new file back was handed over as ALIVE at the commit that lacks it, 2026-12-24)."""
    line = every[baton["line"]]
    while True:
        if unkept(baton, ws):
            return "keep"
        if baton["at"] in ENDS:
            return baton["at"]
        state = line["states"][baton["at"]]
        if state["verb"] != "run":
            return state["verb"]
        if sum(row["state"] == baton["at"] and row["by"] == "code" for row in baton["trail"]) >= line["visits"]:
            return "visits"
        name, *args = state["args"]
        args = [one for arg in args for one in (baton["args"] if arg == "{*}" else [arg])]
        paid = yes or bool(baton["trail"]) and baton["trail"][-1]["by"] == "owner"
        before, had = stand(ws), files(ws)    # a tool may write while it runs: what counts is what it was run on
        got = run(name, args, ws, repo, paid, known, limit)
        print(f"  code  {baton['at']:10} {got['verdict']:7} {got['say'][:110]}  ({got['seconds']} s)", flush=True)
        step(baton, "code", got["verdict"], got["say"], ws, station=name, args=args, exit=got["exit"], receipt=got["receipt"])
        baton["trail"][-1] = {**{k: v for k, v in baton["trail"][-1].items() if k != "loose"}, **before}
        if "writes" in known[name]["flags"]:
            baton["wrote"] = sorted(files(ws) - had)
        if got["verdict"] == "broke":
            return "broke"
        move(baton, line, got["verdict"])


def handover(baton: dict, line: dict, why: str, ws: str, here: bool = False) -> dict:
    """What the fab0 step is completed with. Refused while the work is only on this machine, because whoever takes the
    baton next may stand on another one."""
    commit, branch = git(ws, "rev-parse", "HEAD"), git(ws, "rev-parse", "--abbrev-ref", "HEAD")
    if unkept(baton, ws):
        raise SystemExit(f"REFUSED: {', '.join(unkept(baton, ws)[:5])}: written by a step and in no commit. Commit and push first")
    if not here and why not in ENDS and git(ws, "status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("REFUSED: uncommitted changes. Commit and push them first, or --here when only this machine goes on")
    if not here and why not in ENDS and not pushed(ws, commit, branch):
        raise SystemExit(f"REFUSED: {commit[:9]} is on no remote. Push {branch} first, or --here when only this machine goes on")
    state = line["states"].get(baton["at"], {"args": []})
    last = baton["trail"][-1] if baton["trail"] else {"say": "nothing has run yet"}
    say = state["args"][1] if why == "ask" else f"{baton['at']} {why}: {last['say']}" if why in ("broke", "visits") else last["say"]
    ahead = {"ask": "you", "broke": "you", "visits": "you", "mind": "session"}.get(why) or (f"rest-{state['args'][0]}" if why == "wait" else why)
    return {"next": ahead, "say": say[:300], "line": baton["line"], "at": baton["at"], "args": baton["args"],
            "branch": branch, "commit": commit, "trail": baton["trail"][-60:]}


def told(baton: dict, every: dict, why: str, ws: str, here: bool, have: dict) -> int:
    """Say where the baton lies now, and keep it there."""
    line, state = every[baton["line"]], every[baton["line"]]["states"].get(baton["at"], {"args": ["", ""]})
    place, by_code = held(ws), sum(row["by"] == "code" for row in baton["trail"])
    place.write_text(json.dumps({**baton, "why": why}), encoding="utf-8")
    if why == "mind":
        skill, answers = state["args"][:2]
        print(f"YOURS {baton['at']}: do it with the skill {skill} ({have[skill].relative_to(ROOT).as_posix()})\n"
              f'next: batonGHM.py say {answers} "what you saw" [--proof "command"]')
        return 0
    if why == "keep":
        new = unkept(baton, ws)
        print(f"KEEP {len(new)} files that a step wrote and no commit holds: {', '.join(new[:5])}{' ...' * (len(new) > 5)}\n"
              "next: commit them on the job's branch and push, then batonGHM.py go")
        return 0
    if why == "broke":
        print(f"BROKE {baton['at']}: {baton['trail'][-1]['say']}\nnext: mend it, then batonGHM.py go; or batonGHM.py hand --owner")
        return 2
    if why in ENDS and not baton["fab0"]:
        place.unlink()
        print(f"BATON {why.upper()}: {by_code} steps by code, nothing had to wait, so fab0 was never needed")
        return 0
    try:
        out = handover(baton, line, why, ws, here)
    except SystemExit as no:
        print(f"{no}\nnext: then batonGHM.py hand")
        return 1
    place.unlink()
    print(f"HAND OVER to {out['next']}: {out['say']}\n"
          + ("next: complete the fab0 step you hold with this" if baton["fab0"]
             else "next: start a run of the fab0 pipeline baton, claim its step, and complete it with this") + f"\n{json.dumps(out)}")
    return 0


def carried(envelope: dict) -> tuple:
    """(what the last step was completed with, the word that woke this one) from a fab0 envelope."""
    envelope = envelope.get("envelope", envelope)
    last, entered = (envelope.get("data") or {}).get("carry"), (envelope.get("state") or {}).get("entered") or {}
    if not isinstance(last, dict) or not {"line", "at", "trail", "commit", "branch"} <= set(last):
        raise SystemExit("REFUSED: this envelope carries no baton. A first step starts one: batonGHM.py start LINE")
    return last, entered.get("signal", "")


def take(envelope: dict, every: dict, ws: str) -> dict:
    last, word = carried(envelope)
    if last["line"] not in every:
        raise SystemExit(f"REFUSED: no line named {last['line']} here: this GHM is older than the baton")
    have = subprocess.run(["git", "-C", ws, "merge-base", "--is-ancestor", last["commit"], "HEAD"], capture_output=True).returncode == 0
    if not have:
        raise SystemExit(f"REFUSED: this checkout does not hold {last['commit'][:9]}. "
                         f"Run: git fetch origin {shlex.quote(last['branch'])} && git switch {shlex.quote(last['branch'])}")
    baton = {"line": last["line"], "args": list(last.get("args") or []), "at": last["at"], "trail": list(last["trail"]), "fab0": True}
    line = every[baton["line"]]
    if baton["at"] in ENDS:
        raise SystemExit(f"REFUSED: that baton is {baton['at']}")
    verb = line["states"][baton["at"]]["verb"]
    if word in (*WORDS, "timeout"):
        step(baton, "clock" if word == "timeout" else "owner", word, f"{word}, as fab0 recorded it", ws)
        if verb in ("ask", "wait"):
            move(baton, line, word)
        elif word in ("no", "timeout"):
            baton["at"] = "dropped"           # a step that broke or ran out was put to the owner: yes and redo try it again
        else:
            baton["trail"] = [{**row, "by": "code, before"} if row["state"] == baton["at"] and row["by"] == "code" else row for row in baton["trail"]]
    elif verb in ("ask", "wait"):
        raise SystemExit(f"REFUSED: {baton['at']} waits for {'the owner' if verb == 'ask' else 'a clock'}, and this envelope brings no word")
    return baton


def recheck(envelope: dict, ws: str, repo: str, limit: float, known: dict) -> int:
    """Every code step of a trail, run again on its own commit in a throwaway worktree. A clear that nobody can repeat
    is told: this is what a runner that takes the worker's word cannot do."""
    last, _ = carried(envelope)
    rows = [row for row in last["trail"] if row["by"].startswith("code")]
    bad = skipped = 0
    for commit in dict.fromkeys(row["commit"] for row in rows):
        with tempfile.TemporaryDirectory(prefix="baton-") as tmp:
            tree = Path(tmp) / "tree"
            git(ws, "worktree", "add", "--detach", "--quiet", str(tree), commit)
            try:
                for row in (r for r in rows if r["commit"] == commit):
                    if row.get("loose") or row["station"] == "ci" or {"writes", "pays"} & known[row["station"]]["flags"]:
                        print(f"SKIPPED {row['state']}: " + ("it ran on uncommitted work" if row.get("loose") else "it reaches outside this tree"))
                        skipped += 1
                        continue
                    now = run(row["station"], row["args"], str(tree), repo, known=known, limit=limit,
                              root=tree if (tree / "loadout" / "batonGHM.py").is_file() else ROOT)
                    same = now["verdict"] == row["verdict"]
                    bad += not same
                    print(f"{'HOLDS' if same else 'FALSE'}   {row['state']} at {commit[:9]}: said {row['verdict']}, says {now['verdict']}: {now['say'][:100]}")
            finally:
                subprocess.run(["git", "-C", ws, "worktree", "remove", "--force", str(tree)], capture_output=True)
    print(f"RECHECK {'FALSE' if bad else 'HOLDS'}: {len(rows) - bad - skipped} code steps say the same again, {bad} do not, {skipped} not run")
    return 1 if bad else 0


# ---- fab0 --------------------------------------------------------------------------------------------------

def pipeline(owner: str) -> str:
    """The one pipeline, for every line. It knows nothing of GHM but the shape of a baton."""
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}$", owner):
        raise SystemExit("REFUSED: pipeline LOGIN takes the GitHub login whose word counts")
    rests = "".join(f"  rest-{clock}: {{ timeout: {clock}, on: {{ timeout: carry, {', '.join(f'{w}: {{ to: carry, by: [owner] }}' for w in WORDS)} }} }}\n"
                    for clock in CLOCKS)
    goes = ", ".join(f"{{ where: {{ next: {to} }}, to: {to} }}" for to in ("you", *(f"rest-{c}" for c in CLOCKS), *ENDS))
    return f"""# yaml-language-server: $schema=https://schema.fab0.dev/pipeline.v2.json
version: 2
name: baton
description: GHM carries the work and its proof. fab0 holds it while it waits for you, for a clock or for the next session.
people: {{ owner: [{owner}] }}
executors: {{ ghm: {{ type: manual, by: [owner] }} }}
start: [{{ on: api }}]
limits: {{ visits: 50 }}
states:
  carry:
    run: ghm
    uses: {{ skills: [baton] }}
    timeout: 7d
    retries: 3
    outputs:
      type: object
      required: [next, say, line, at, branch, commit, trail]
      properties:
        next: {{ enum: [{', '.join(['you', 'session', *(f'rest-{c}' for c in CLOCKS), *ENDS])}] }}
        say: {{ type: string, minLength: 1, maxLength: 300 }}
        commit: {{ type: string, pattern: "^[0-9a-f]{{40}}$" }}
        trail:
          type: array
          minItems: 1
          items:
            type: object
            required: [state, by, verdict, say, commit]
            if: {{ properties: {{ by: {{ const: code }} }} }}
            then: {{ required: [station, exit, receipt] }}
    on:
      done: [{goes}, {{ to: carry }}]
      failed: dropped
  you: {{ timeout: 7d, on: {{ {', '.join(f'{w}: {{ to: carry, by: [owner] }}' for w in WORDS)}, timeout: carry }} }}
{rests}  done: {{ end: succeeded }}
  dropped: {{ end: failed }}
"""


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config
    fails = []
    ok = lambda what, held_: held_ or fails.append(what)

    def refused(call, *words) -> str:
        try:
            call(*words)
        except SystemExit as why:
            return str(why)
        return ""
    # one tool, every way it can answer
    known = stations(Path(__file__).parent / "baton" / "stations.txt")
    doctor = known["doctor"]
    broken = "/w: 2 faults\n  x\nNOT ALIVE: 2 faults\nnext: ghm fix /w"
    ok("the verdict is not the hint", read_answer(doctor, 1, broken) == {"verdict": "found", "say": "NOT ALIVE: 2 faults", "count": 2})
    ok("an unknown exit is broke", read_answer(doctor, 7, "ALIVE: 0 faults")["verdict"] == "broke")
    ok("a traceback is broke", read_answer(doctor, 0, "ALIVE: 0 faults", "Traceback (most recent call last):")["verdict"] == "broke")
    ok("ghm --json finds the station", answer_for(["fix", "/w", "--plan"], 0, "/w: 2 faults\nPLAN ONLY: nothing")["verdict"] == "found")
    ok("no station, no answer", answer_for(["where"], 0, "/x") is None and answer_for(["doctor", "--help"], 0, "usage") is None)
    ok("a paid station is refused", "spends money" in refused(lambda: run("away", ["t", "5"], known=known)))
    have = skills()
    with tempfile.TemporaryDirectory(prefix="baton selftest ") as tmp:
        top, there = Path(tmp), Path(tmp) / "there"
        (top / "lines.txt").write_text("""line mend: a fault is found, mended and shown to the owner
  visits 3
  look = run count -> clear review, found fix
  fix = mind prove-then-fix fixed|stuck -> fixed look, stuck dropped
  review = ask 7d "Keep it?" -> yes rest, redo fix, no dropped
  rest = wait 1d -> timeout done

line quiet: nothing to wait for
  look = run count -> clear done, found dropped

line put: a tool puts a file back
  put = run put -> clear look
  look = run count -> clear done, found dropped
""", encoding="utf-8")
        (top / "stations.txt").write_text("count: here count.py\n  exit 1 found\n  say /bugs/\n\nspend: here count.py\n  pays\n\nput: here put.py\n  writes\n", encoding="utf-8")
        every, tools = lines(top / "lines.txt"), stations(top / "stations.txt")
        ok("the test lines pass", not [f for line in every.values() for f in faults(line, tools, have)])
        (top / "bad.txt").write_text("""line bad: every kind of fault
  a = run nothing -> clear b, maybe done
  b = mind no-such-skill x|y -> x done
  c = ask 7d -> yes nowhere
  d = wait 2h -> no done
  e = run spend -> clear done
""", encoding="utf-8")
        said = "\n".join(faults(lines(top / "bad.txt")["bad"], tools, have))
        for want in ("no station named nothing", "maybe is no answer", "no skill named no-such-skill", "y leads nowhere", "nowhere, which is no step",
                     "ask takes 7d", "wait takes one of", "spends money, and no yes", "nothing leads to c"):
            ok(f"the check names: {want}", want in said)
        subprocess.run(["git", "init", "-q", "--bare", str(top / "origin.git")], check=True)
        for words in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@example.invalid"], ["config", "commit.gpgsign", "false"],
                      ["checkout", "-q", "-b", "work"], ["remote", "add", "origin", str(top / "origin.git")]):
            there.mkdir(exist_ok=True)
            git(str(there), *words)
        tool = there / "count.py"

        def save(bugs: int, push: bool) -> None:
            tool.write_text(f"import sys\nprint('{bugs} bugs')\nsys.exit({int(bugs > 0)})\n", encoding="utf-8")
            git(str(there), "add", "count.py")
            git(str(there), "commit", "-q", "--no-verify", "-m", f"{bugs} bugs")
            if push:
                git(str(there), "push", "-q", "--no-verify", "origin", "work")
        save(2, False)
        ws, quiet = str(there), {"line": "quiet", "args": [], "at": "look", "trail": [], "fab0": False}
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as out:
            baton = {"line": "mend", "args": [], "at": "look", "trail": [], "fab0": False}
            ok("code stops where a mind is asked", walk(baton, every, tools, ws, "") == "mind" and baton["at"] == "fix" and len(baton["trail"]) == 1)
            save(0, False)
            step(baton, "mind", "fixed", "both", ws)
            move(baton, every["mend"], "fixed")
            ok("then goes on to the owner", walk(baton, every, tools, ws, "") == "ask" and baton["at"] == "review")
            ok("work only here is not handed over", "on no remote" in refused(handover, baton, every["mend"], "ask", ws))
            git(ws, "push", "-q", "--no-verify", "origin", "work")
            sent = handover(baton, every["mend"], "ask", ws)
            ok("the owner is asked the line's question", sent["next"] == "you" and sent["say"] == "Keep it?" and [r["by"] for r in sent["trail"]] == ["code", "mind", "code"])
            git(ws, "config", "remote.origin.fetch", "+refs/heads/main:refs/remotes/origin/main")
            git(ws, "update-ref", "-d", "refs/remotes/origin/work")
            ok("a push no local ref remembers still counts", handover(baton, every["mend"], "ask", ws) == sent)
            # another machine, which has only the branch
            far = str(top / "far")
            git(ws, "clone", "-q", "--no-local", "-b", "work", str(top / "origin.git"), far)
            envelope = lambda word, last=sent: {"envelope": {"state": {"entered": {"signal": word}}, "data": {"carry": last}}}
            ok("no word, no step past the owner", "waits for the owner" in refused(take, envelope("done"), every, far))
            again = take(envelope("redo"), every, far)
            ok("redo goes back to the mind", again["at"] == "fix" and again["trail"][-1]["by"] == "owner")
            on = take(envelope("yes"), every, far)
            ok("yes goes on to the clock", walk(on, every, tools, far, "") == "wait" and handover(on, every["mend"], "wait", far)["next"] == "rest-1d")
            late = take(envelope("timeout", handover(on, every["mend"], "wait", far)), every, far)
            ok("the clock ends it", walk(late, every, tools, far, "") == "done")
            ok("silence at a question drops it", take(envelope("timeout"), every, far)["at"] == "dropped")
            old = {**sent, "commit": "0" * 40}
            ok("a checkout without the work is told how to get it", "git fetch origin work" in refused(take, envelope("yes", old), every, far))
            ok("an honest trail holds", recheck(envelope("yes"), far, "", 60, tools) == 0)
            lie = {**sent, "trail": [{**sent["trail"][0], "verdict": "clear", "say": "0 bugs"}]}
            ok("a clear nobody can repeat is told", recheck(envelope("yes", lie), far, "", 60, tools) == 1 and "FALSE   look" in out.getvalue())
            ok("a line with nothing to wait for needs no runner", walk(quiet, every, tools, ws, "") == "done" and told(quiet, every, "done", ws, False, have) == 0
               and "never needed" in out.getvalue())
            (there / "put.py").write_text("from pathlib import Path\nPath(__file__).with_name('back.txt').write_text('x')\nprint('put')\n", encoding="utf-8")
            (there / "scratch.txt").write_text("nobody's", encoding="utf-8")
            git(ws, "add", "put.py")
            git(ws, "commit", "-q", "--no-verify", "-m", "put")
            puts = {"line": "put", "args": [], "at": "put", "trail": [], "fab0": True}
            ok("a file a tool wrote must be kept first", walk(puts, every, tools, ws, "") == "keep" and puts["at"] == "look" and unkept(puts, ws) == ["back.txt"])
            ok("no hand-over names a commit without it", "back.txt" in refused(handover, puts, every["put"], "done", ws))
            git(ws, "add", "back.txt")
            git(ws, "commit", "-q", "--no-verify", "-m", "back")
            ok("then the look is at the commit that holds it", walk(puts, every, tools, ws, "") == "done"
               and puts["trail"][-1]["commit"] == handover(puts, every["put"], "done", ws)["commit"] != puts["trail"][0]["commit"])
            save(1, False)
            loop = {"line": "mend", "args": [], "at": "look", "trail": [], "fab0": False}
            for _ in range(3):
                walk(loop, every, tools, ws, "")
                move(loop, every["mend"], "fixed")
            ok("a loop stops at its visits", walk(loop, every, tools, ws, "") == "visits")
            tool.write_text("raise RuntimeError('x')\n", encoding="utf-8")
            fell = {"line": "quiet", "args": [], "at": "look", "trail": [], "fab0": False}
            ok("a tool that fell over is no answer", walk(fell, every, tools, ws, "") == "broke" and fell["at"] == "look" and fell["trail"][0]["loose"])
            ok("uncommitted work is not handed over", "uncommitted" in refused(handover, loop, every["mend"], "visits", ws))
            ok("the shipped lines pass", check(lines(), known, have) == 0)
    text = pipeline("octocat")
    ok("one pipeline, the owner's words only", text.count("by: [owner]") == 1 + len(WORDS) * (1 + len(CLOCKS)) and "{ to: carry }]" in text)
    ok("a login only", "REFUSED" in refused(pipeline, "a: b"))
    print("\n".join(f"FAIL {f}" for f in fails) or f"BATONGHM OK ({len(lines())} lines, {len(known)} stations)")
    return 1 if fails else 0


def main(args: list | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    if args == ["--selftest"]:
        return selftest()
    args, tail = (args[:args.index("--")], args[args.index("--") + 1:]) if "--" in args else (args, [])
    ap = argparse.ArgumentParser(prog="batonGHM.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", nargs="?", choices=["list", "start", "say", "go", "hand", "take", "recheck", "show", "check", "stations",
                                              "pipeline", "run", "ci"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--ws", default=".")
    ap.add_argument("--repo", default="")
    ap.add_argument("--proof", default="", help="a command that must pass before your word counts")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--here", action="store_true", help="hand over work that is only on this machine")
    ap.add_argument("--owner", action="store_true", help="with hand: put a broken step to the owner")
    ap.add_argument("--limit", type=float, default=1800, help="seconds before a tool still running is stopped")
    got = ap.parse_intermixed_args(args)
    names, ws, every, known = got.names + tail, str(Path(got.ws).resolve()), lines(), stations()
    if got.do == "run" and names:
        answer = run(names[0], names[1:], ws, got.repo, got.yes, known, got.limit)
        print(json.dumps(answer, ensure_ascii=False))
        return 2 if answer["verdict"] == "broke" else 0
    if got.do == "stations":
        print("\n".join(f"{n:15} {' '.join(s['command'])}  {' '.join(sorted(s['flags']))}".rstrip() for n, s in known.items()))
        return 0
    if got.do == "check":
        return check(every, known, skills())
    if got.do == "list":
        print("\n".join(f"{n:10} {line['for']}" for n, line in every.items()))
        return 0
    if got.do == "ci" and names:
        return ci(names[0], ws)
    if got.do == "pipeline" and names:
        print(pipeline(names[0]), end="")
        return 0
    if got.do in ("show", "start") and (not names or names[0] not in every):
        print(f"REFUSED: which line? {', '.join(every)}")
        return 1
    if got.do == "show":
        print(draw(every[names[0]]))
        return 0
    if got.do in ("take", "recheck") and names:
        envelope = json.loads(sys.stdin.read() if names[0] == "-" else Path(names[0]).read_text(encoding="utf-8"))
        if got.do == "recheck":
            return recheck(envelope, ws, got.repo, got.limit, known)
        baton = take(envelope, every, ws)
    elif got.do == "start":
        if held(ws).is_file():
            print(f"REFUSED: this checkout already holds a baton: {json.loads(held(ws).read_text(encoding='utf-8'))['line']}. "
                  f"`say`, `go` or `hand` it on, or delete {held(ws)}")
            return 1
        baton = {"line": names[0], "args": names[1:], "at": next(iter(every[names[0]]["states"])), "trail": [], "fab0": False}
        step(baton, "session", "start", " ".join(names), ws)
    elif got.do in ("say", "go", "hand"):
        if not held(ws).is_file():
            print("REFUSED: this checkout holds no baton. batonGHM.py start LINE")
            return 1
        baton = json.loads(held(ws).read_text(encoding="utf-8"))
        why, state = baton.pop("why"), every[baton["line"]]["states"].get(baton["at"], {"verb": "", "args": []})
        if got.do == "hand":
            why = "keep" if unkept(baton, ws) else why
            return told(baton, every, why, ws, got.here, skills()) if why not in ("mind", "broke") else given_up(baton, every, why, ws, got)
        if got.do == "say":
            if state["verb"] != "mind":
                print(f"REFUSED: {baton['at']} is not yours to answer: " + ("only the owner's word moves it" if state["verb"] == "ask" else "nobody asked"))
                return 1
            if len(names) != 2 or names[0] not in told_by(state) or not names[1].strip():
                print(f'REFUSED: {baton["at"]} takes one of {", ".join(told_by(state))}, then what you saw in quotes')
                return 1
            proof = {}
            if got.proof:
                ran = subprocess.run(got.proof, shell=True, cwd=ws, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                     stdin=subprocess.DEVNULL)
                if ran.returncode:
                    print(f"REFUSED: the proof failed (exit {ran.returncode}): {(ran.stdout + ran.stderr).strip()[-300:]}")
                    return 1
                proof = {"proof": got.proof[:300], "receipt": hashlib.sha256((ran.stdout + ran.stderr).encode()).hexdigest()[:12]}
            step(baton, "mind", names[0], names[1], ws, **proof)
            move(baton, every[baton["line"]], names[0])
    else:
        print(__doc__)
        return 0
    why = walk(baton, every, known, ws, got.repo, got.yes, got.limit)
    return told(baton, every, why, ws, got.here, skills())


def given_up(baton: dict, every: dict, why: str, ws: str, got: argparse.Namespace) -> int:
    """A session that stops in the middle: the next session goes on from this step, or a broken one goes to the owner."""
    out = handover(baton, every[baton["line"]], "mind" if why == "broke" and not got.owner else why, ws, got.here)
    held(ws).unlink()
    print(f"HAND OVER to {out['next']}: {out['say']}\n{json.dumps(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
