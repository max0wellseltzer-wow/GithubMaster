"""flow - flow blocks: small steps of Claude's own work, stacked into flows the way stacks list pieces.

    python flow.py list                          every block and flow, one line each
    python flow.py show NAME                     one block or flow, whole
    python flow.py check [FLOW]                  blocks there, loops bounded, decide exits real, no use cycles; exit 1 names each fault
                                                 (a decide step may end the run early: `search-first stop=exists`)
    python flow.py compose NAME a b ... [--loop "x y gate" --max 5 --until gate:pass] [--then "p q"] [--goal TEXT]
    python flow.py run FLOW [--goal TEXT] [--dry] start a run (or with --dry only show the plan); print the first block
    python flow.py next | status | log           the current block / where the run is / what was done
    python flow.py done [--exit E] [--note TEXT] record the current block and move on
    python flow.py drive FLOW --model haiku [--max-usd N] [--goal TEXT] [--allow 'RULE;RULE'] [--resume]   run each block headless
                                                 with claude -p (the flow's own commands are allowed; --allow adds more; --resume goes on with a stopped run)
    python flow.py --selftest

Blocks: blocks/<name>.md beside this file, then <repo>/.claude/flow/blocks/ (the owner's; same name wins).
Flows: flows/<name>.flow, then <repo>/.claude/flow/flows/. Runs: <repo>/.flow/<run-id>/state.json and log.jsonl;
.flow/ holds a .gitignore that ignores it. <repo> is the folder you run from. The file formats are in the
flow-blocks skill (flow-blocks.base/SKILL.md). Standard library only, Python 3.9+.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = {"think", "do", "check", "decide", "play", "carry"}
FIELDS = {"name", "kind", "does", "in", "out", "exits", "cost"}
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ME = f"python {HERE.as_posix()}/flow.py"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def found(repo: Path, what: str) -> dict:
    """name -> path for every block (what='blocks') or flow ('flows'); the owner's folder is read last and wins."""
    ext, hits = (".md" if what == "blocks" else ".flow"), {}
    for folder in (HERE / what, Path(repo) / ".claude" / "flow" / what):
        for path in sorted(folder.glob("*" + ext)):
            hits[path.stem] = path
    return hits


def block(repo: Path, name: str) -> dict | None:
    path = found(repo, "blocks").get(name)
    if not path:
        return None
    text = read(path)
    head = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    fields = {}
    for line in head.group(1).splitlines() if head else []:
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    for key in ("in", "out", "exits"):
        fields[key] = [x.strip() for x in fields.get(key, "").split(",") if x.strip()]
    fields.update(body=text[head.end():].strip() if head else text.strip(), path=path, file=path.stem)
    return fields


def block_faults(b: dict) -> list[str]:
    bad, name = [], b["file"]
    bad += [f"block {name}: name: says {b.get('name')!r}"] * (b.get("name") != name)
    bad += [f"block {name}: kind must be one of {', '.join(sorted(KINDS))}"] * (b.get("kind") not in KINDS)
    bad += [f"block {name}: no does: line"] * (not b.get("does"))
    bad += [f"block {name}: a decide block needs exits: (e.g. pass, fail, drop)"] * (b.get("kind") == "decide" and not b["exits"])
    bad += [f"block {name}: only a decide block has exits:"] * (b.get("kind") != "decide" and bool(b["exits"]))
    extra = set(b) - FIELDS - {"body", "path", "file"}
    bad += [f"block {name}: unknown header lines {sorted(extra)}"] * bool(extra)
    return bad


def split(text: str, windows: bool | None = None) -> list:
    """A step's line as words. On Windows a backslash is part of a path, not an escape: C:\\repos\\app stays whole."""
    windows = sys.platform == "win32" if windows is None else windows
    words = shlex.shlex(text, posix=True, punctuation_chars=False)
    words.whitespace_split, words.commenters, words.escape = True, "", "" if windows else "\\"
    return list(words)


def parse(repo: Path, name: str, seen: tuple = ()) -> tuple[dict, list, list]:
    """(header, steps, faults). A step is ("block", name, args, where) or ("loop", {max, until, body, where})."""
    path = found(repo, "flows").get(name)
    if name in seen:
        return {}, [], ["use cycle: " + " -> ".join(seen + (name,))]
    if not path:
        return {}, [], [f"no flow named {name}"]
    head, bad, root = {}, [], []
    stack = [(-1, root)]
    for number, raw in enumerate(read(path).splitlines(), 1):
        text, where = raw.strip(), f"{path.name}:{number}"
        if not text or text.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        pair = re.match(r"^(goal|budget):\s*(.*)$", text)
        if pair and indent == 0:
            head[pair.group(1)] = pair.group(2)
            continue
        while indent <= stack[-1][0]:
            stack.pop()
        steps = stack[-1][1]
        try:
            words = split(text)
        except ValueError as why:
            bad.append(f"{where}: {why}")
            continue
        if words[0] == "use":
            if len(words) != 2:
                bad.append(f"{where}: use takes one flow name")
                continue
            _, more, why = parse(repo, words[1], seen + (name,))
            bad += [f"{where}: {w}" for w in why]
            steps.extend(more)
        elif words[0] == "loop":
            opts = dict(w.split("=", 1) for w in words[1:] if "=" in w)
            loop = {"max": opts.get("max", ""), "until": opts.get("until", ""), "body": [], "where": where}
            steps.append(("loop", loop))
            stack.append((indent, loop["body"]))
        else:
            args = dict(w.split("=", 1) for w in words[1:] if "=" in w)
            bad += [f"{where}: argument {w!r} is not key=value" for w in words[1:] if "=" not in w]
            steps.append(("block", words[0], args, where))
    return head, root, bad


def names_in(steps: list) -> set:
    return {s[1] for s in steps if s[0] == "block"} | {n for s in steps if s[0] == "loop" for n in names_in(s[1]["body"])}


def budget(head: dict) -> dict:
    return dict(w.split("=", 1) for w in head.get("budget", "").split() if "=" in w)


def faults(repo: Path, name: str) -> list[str]:
    head, steps, bad = parse(repo, name)
    bad += [f"{name}: no steps"] * (not steps and not bad)
    for key, value in budget(head).items():
        if key not in ("steps", "usd") or not re.match(r"^\d+(\.\d+)?$", value):
            bad.append(f"{name}: budget takes steps=N and usd=X, not {key}={value}")

    def walk(steps: list) -> None:
        for step in steps:
            if step[0] == "block":
                b = block(repo, step[1])
                bad.extend(block_faults(b) if b else [f"{step[3]}: no block named {step[1]}"])
                stops = [e for e in step[2].get("stop", "").split("|") if e]
                if b and stops and b.get("kind") != "decide":
                    bad.append(f"{step[3]}: stop= is for decide blocks; {step[1]} is {b.get('kind')}")
                elif b and stops:
                    bad.extend(f"{step[3]}: {step[1]} has no exit {e} to stop on (it has: {', '.join(b['exits'])})"
                               for e in stops if e not in b["exits"])
                continue
            loop, where = step[1], step[1]["where"]
            if not loop["max"].isdigit() or int(loop["max"]) < 1:
                bad.append(f"{where}: loop without max=N")
            gate, _, exits = loop["until"].partition(":")
            if not gate or not exits:
                bad.append(f"{where}: loop without until=<block>:<exit>")
            elif gate not in names_in(loop["body"]):
                bad.append(f"{where}: until block {gate} is not inside the loop, so it can never end early")
            elif block(repo, gate):
                b = block(repo, gate)
                if b.get("kind") != "decide":
                    bad.append(f"{where}: until block {gate} is not a decide block")
                bad.extend(f"{where}: {gate} has no exit {e} (it has: {', '.join(b['exits'])})"
                           for e in exits.split("|") if b.get("kind") == "decide" and b["exits"] and e not in b["exits"])
            bad.extend([f"{where}: a loop with no body"] * (not loop["body"]))
            walk(loop["body"])
    walk(steps)
    return list(dict.fromkeys(bad))


def flatten(steps: list, prog: list | None = None) -> list:
    prog = [] if prog is None else prog
    for step in steps:
        if step[0] == "block":
            prog.append({"op": "block", "name": step[1], "args": step[2]})
            continue
        start = len(prog)
        prog.append({"op": "loop", "max": int(step[1]["max"]), "until": step[1]["until"]})
        flatten(step[1]["body"], prog)
        prog[start]["end"] = len(prog)
        prog.append({"op": "end", "start": start})
    return prog


def price(repo: Path, steps: list) -> int:
    turns = 0
    for step in steps:
        if step[0] == "block":
            cost = (block(repo, step[1]) or {}).get("cost", "1")
            turns += int(cost) if str(cost).isdigit() else 1
        else:
            turns += int(step[1]["max"]) * price(repo, step[1]["body"])
    return turns


# ---- runs -------------------------------------------------------------------------------------------------

def runs(repo: Path) -> Path:
    folder = Path(repo) / ".flow"
    folder.mkdir(exist_ok=True)
    (folder / ".gitignore").write_text("*\n", encoding="utf-8")
    return folder


def load(repo: Path) -> dict:
    current = Path(repo) / ".flow" / "current"
    if not current.is_file():
        raise SystemExit("no run here: start one with `flow.py run FLOW`")
    return json.loads(read(Path(repo) / ".flow" / read(current).strip() / "state.json"))


def save(repo: Path, state: dict) -> None:
    (Path(repo) / ".flow" / state["id"] / "state.json").write_text(json.dumps(state, indent=1), encoding="utf-8")


def log_add(repo: Path, state: dict, line: dict) -> None:
    with open(Path(repo) / ".flow" / state["id"] / "log.jsonl", "a", encoding="utf-8") as out:
        out.write(json.dumps(dict(line, time=time.strftime("%Y-%m-%dT%H:%M:%S")), ensure_ascii=False) + "\n")


def history(repo: Path, state: dict) -> list[dict]:
    path = Path(repo) / ".flow" / state["id"] / "log.jsonl"
    return [json.loads(x) for x in read(path).split("\n") if x.strip()] if path.is_file() else []


def round_of(state: dict) -> tuple[int, int]:
    inner = [int(k) for k in state["rounds"]]
    return (state["rounds"][str(max(inner))], state["prog"][max(inner)]["max"]) if inner else (0, 0)


def settle(repo: Path, state: dict) -> None:
    """Move pc past loop heads and ends: enter a loop, go round again, or leave it at max."""
    prog = state["prog"]
    while state["pc"] < len(prog) and prog[state["pc"]]["op"] != "block":
        op = prog[state["pc"]]
        if op["op"] == "loop":
            state["rounds"][str(state["pc"])] = 1
            state["pc"] += 1
            continue
        key, head = str(op["start"]), prog[op["start"]]
        if state["rounds"][key] < head["max"]:
            state["rounds"][key] += 1
            state["pc"] = op["start"] + 1
        else:
            del state["rounds"][key]
            state["pc"] += 1
            log_add(repo, state, {"block": "loop", "exit": "max", "note": f"max={head['max']} reached without {head['until']}"})
    if state["pc"] >= len(prog) and state["status"] == "running":
        state["status"] = "done"


def start(repo: Path, name: str, goal: str, dry: bool = False) -> dict:
    bad = faults(repo, name)
    if bad:
        raise SystemExit("REFUSED: the flow does not pass check:\n" + "\n".join(bad))
    head, steps, _ = parse(repo, name)
    stamp = time.strftime("%Y%m%d-%H%M%S") + "-" + name
    state = {"id": stamp, "flow": name, "goal": goal or head.get("goal", ""), "budget": budget(head),
             "prog": flatten(steps), "pc": 0, "rounds": {}, "steps": 0, "usd": 0.0, "status": "running", "session": ""}
    if dry:
        state["id"] = "(dry run: nothing written)"
        state["pc"] = next(i for i, op in enumerate(state["prog"]) if op["op"] == "block")
        state["rounds"] = {str(i): 1 for i, op in enumerate(state["prog"][:state["pc"]]) if op["op"] == "loop"}
        return state
    folder, n = runs(repo), 1
    while (folder / state["id"]).exists():
        n += 1
        state["id"] = f"{stamp}-{n}"
    (folder / state["id"]).mkdir()
    (folder / "current").write_text(state["id"], encoding="utf-8")
    settle(repo, state)
    save(repo, state)
    return state


def instructions(repo: Path, state: dict) -> str:
    if state["status"] != "running":
        return f"run {state['id']}: {state['status']}. `flow.py log` shows what was done."
    op = state["prog"][state["pc"]]
    b = block(repo, op["name"])
    now, most = round_of(state)
    last = (history(repo, state) or [{}])[-1] if not state["id"].startswith("(") else {}
    values = {"goal": state["goal"] or "(no goal given)", "round": str(now or 1),
              "last": f"{last.get('block')} -> {last.get('exit')}: {last.get('note', '')}" if last else "(nothing yet)",
              "dir": f".flow/{state['id']}", **op["args"]}
    body = b["body"].replace("{{GHM}}", HERE.parents[3].as_posix())
    for key, value in values.items():
        body = body.replace("{" + key + "}", value)
    top = f"== step {state['steps'] + 1}: {op['name']} ({b['kind']})" + (f"  round {now}/{most}" if most else "")
    top += "".join(f"  {k}={v}" for k, v in op["args"].items())
    end = f"--exit <{'|'.join(b['exits'])}> " if b["exits"] else ""
    return f"{top}\n{body}\n-- when finished: {ME} done {end}--note \"<one line: what happened>\""


def record(repo: Path, state: dict, exit: str, note: str, usd: float = 0.0) -> None:
    """Log the current block, then move on: leave a loop on its until exit, go round, or end the run."""
    if state["status"] != "running":
        raise SystemExit(f"REFUSED: run {state['id']} is {state['status']}")
    pc, prog = state["pc"], state["prog"]
    b = block(repo, prog[pc]["name"])
    if b["exits"] and exit not in b["exits"]:
        raise SystemExit(f"REFUSED: {b['file']} is a decide block: --exit one of {', '.join(b['exits'])}")
    exit = exit or "done"
    folder = Path(repo) / ".flow" / state["id"]
    outs = [o.replace("{round}", str(round_of(state)[0] or 1)) for o in b["out"]]
    missing = [o for o in outs if not (folder / o).exists()]
    if missing:
        print(f"note: {b['file']} should leave {', '.join(missing)} in {folder.as_posix()}; logged as missing")
    log_add(repo, state, {"block": b["file"], "exit": exit, "round": round_of(state)[0], "outputs": outs,
                          "missing": missing, "note": note, "usd": round(usd, 4)})
    state["steps"], state["usd"] = state["steps"] + 1, state["usd"] + usd
    loops = sorted((i for i, op in enumerate(prog) if op["op"] == "loop" and i < pc < op["end"]), reverse=True)
    state["pc"] = pc + 1
    for i in loops:
        gate, _, exits = prog[i]["until"].partition(":")
        if gate == b["file"]:
            if exit in exits.split("|"):
                state["pc"] = prog[i]["end"] + 1
                state["rounds"] = {k: v for k, v in state["rounds"].items() if not i <= int(k) < prog[i]["end"]}
            break
    settle(repo, state)
    if exit in prog[pc]["args"].get("stop", "").split("|"):
        state["status"] = f"ended: {b['file']} -> {exit} (stop={prog[pc]['args']['stop']})"
    cap = state["budget"]
    if state["status"] == "running" and "steps" in cap and state["steps"] >= float(cap["steps"]):
        state["status"] = f"stopped: budget steps={cap['steps']} used"
    if state["status"] == "running" and "usd" in cap and state["usd"] >= float(cap["usd"]):
        state["status"] = f"stopped: budget usd={cap['usd']} used"
    save(repo, state)


def drive_command(prompt: str, model: str, usd: float, session: str, allow: str = "") -> list:
    """One block's `claude -p`. Unattended, so the flow's own commands and helpers are allowed up front: the live run
    of 2026-12-13 stopped at the first burst because `flow_split.py --brief next` asked for an approval nobody gave.
    `allow` adds the owner's rules, `;` between them (a block's check command, e.g. `Bash(python3 -m unittest:*)`)."""
    ghm = HERE.parents[3].as_posix()
    rules = [f"Bash(python -B {ghm}/loadout/kits/guide/flow/flow.split/flow_split.py:*)",
             f"Bash(python {HERE.as_posix()}/flow.py:*)", "Agent", "Task"]
    rules += [r.strip() for r in allow.split(";") if r.strip()]
    # `noflow` first: a step's text is long, and flow.split's gate would read it as a new big ask, open a split and
    # refuse every burst helper with "Split first" (live run 2026-12-13: B2 failed three rounds so). The run's own
    # split block writes the plan.
    command = ["claude", "-p", "noflow (a step of a flow run, sent by flow.py drive)\n\n" + prompt, "--model", model, "--output-format", "json", "--permission-mode", "acceptEdits",
               "--max-budget-usd", f"{usd:.2f}", "--allowedTools", *rules]
    return command + (["--resume", session] if session else [])


def one_driver(repo: Path, state: dict):
    """The run's driver.lock, held open while this process drives it: a second driver is refused, not run beside the
    first (each kept its own count: six paid calls, one on the books). The system lets go of it when the driver dies."""
    seat = open(Path(repo) / ".flow" / state["id"] / "driver.lock", "a+", encoding="utf-8")
    try:
        if sys.platform == "win32":
            import msvcrt
            seat.seek(0)
            msvcrt.locking(seat.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(seat, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, PermissionError):
        seat.close()
        raise SystemExit(f"REFUSED: run {state['id']} has a driver at work; `flow.py log` shows how far it is")
    except (ImportError, OSError):          # a disk that has no locks: go on as before
        pass
    return seat


def drive(repo: Path, name: str, goal: str, model: str, max_usd: float, allow: str = "", again: bool = False) -> int:
    """Each block in its own `claude -p` turn on one session; a decide block ends its reply with EXIT: <name>.
    `again` (--resume) goes on with this repo's current run where it stopped, on its own session, its $ counted."""
    if again:
        state = load(repo)
        if state["flow"] != name:
            raise SystemExit(f"REFUSED: the current run is {state['flow']}, not {name}")
        seat = one_driver(repo, state)
        state = load(repo)                   # as the last driver left it
        if state["status"] == "done":
            raise SystemExit(f"REFUSED: run {state['id']} is done already")
        state["status"] = "running"
    else:
        state = start(repo, name, goal)
        seat = one_driver(repo, state)
    cap = max_usd or float(state["budget"].get("usd", 0))
    if not cap:
        raise SystemExit("REFUSED: drive needs a $ cap: --max-usd N or budget: usd=N in the flow")
    print(f"drive {state['id']}: model {model}, cap ${cap}")
    while state["status"] == "running":
        b = block(repo, state["prog"][state["pc"]]["name"])
        prompt = instructions(repo, state).rsplit("\n-- when finished", 1)[0]
        prompt += f"\n\nYou run unattended in {Path(repo).resolve().as_posix()}. Do this step now, then stop."
        if b["exits"]:
            prompt += f"\nEnd your reply with one last line: EXIT: <one of {', '.join(b['exits'])}>"
        command = drive_command(prompt, model, max(cap - state["usd"], 0.01), state["session"], allow)
        usd, text, exit = 0.0, "", ""
        for ask in range(2):                     # a decide block that forgot its EXIT line is asked once more for it
            done = subprocess.run(command, cwd=repo, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", stdin=subprocess.DEVNULL, timeout=1800)
            try:
                reply = json.loads(done.stdout)
            except ValueError:
                reply = None
                break
            state["session"] = reply.get("session_id") or state["session"]
            usd += float(reply.get("total_cost_usd") or 0)
            text = str(reply.get("result", "")).strip()
            exits = re.findall(r"^\W*EXIT:\s*([\w-]+)", text, re.M)
            exit = exits[-1] if exits else ""
            if not b["exits"] or exit in b["exits"] or ask:
                break
            command = drive_command(f"Your last reply had no EXIT line. Reply with only the one line: EXIT: <one of "
                                    f"{', '.join(b['exits'])}>, the one your step's work came to.", model,
                                    max(cap - state["usd"] - usd, 0.01), state["session"], allow)
        if reply is None or b["exits"] and exit not in b["exits"]:
            state["usd"] += usd              # record() is not reached: what the step cost is counted here
        if reply is None:
            state["status"] = "stopped: claude -p gave no JSON: " + (done.stdout + done.stderr).strip()[-200:]
            break
        if b["exits"] and exit not in b["exits"]:
            state["status"] = f"stopped: {b['file']} gave no EXIT line naming one of {', '.join(b['exits'])}"
            break
        said = [x.strip() for x in text.splitlines() if x.strip() and not re.match(r"^\W*EXIT:", x.strip())]
        note = (said or [""])[-1][:200]
        record(repo, state, exit, note, usd)
        print(f"  {b['file']} -> {exit or 'done'}  ${state['usd']:.4f}  {note[:80]}")
        if state["status"] == "running" and state["usd"] >= cap:
            state["status"] = f"stopped: ${cap} cap reached"
    save(repo, state)
    seat.close()
    print(f"drive {state['id']}: {state['status']}, ${state['usd']:.4f}, {state['steps']} steps")
    return 0 if state["status"] == "done" else 1


# ---- commands -----------------------------------------------------------------------------------------------

def opt(argv: list, flag: str, default: str = "") -> str:
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def compose(repo: Path, name: str, before: list, loop: str, most: str, until: str, then: str, goal: str) -> Path:
    if not NAME.match(name):
        raise SystemExit(f"REFUSED: {name!r} is not a kebab-case name")
    path = Path(repo) / ".claude" / "flow" / "flows" / f"{name}.flow"
    if path.exists():
        raise SystemExit(f"REFUSED: {path.as_posix()} is there already; change it by hand or remove it first")
    lines = [f"# {name}: made by flow.py compose"] + [f"goal: {goal}"] * bool(goal)
    lines += [("use " + w[4:]) if w.startswith("use:") else w for w in before]
    if loop:
        lines += [f"loop max={most} until={until}"] + [f"  {w}" for w in loop.split()]
    lines += then.split()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main(argv: list, repo: Path | None = None) -> int:
    repo = Path(repo or Path.cwd())
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    command, rest = argv[0], argv[1:]
    if command == "--selftest":
        return selftest()
    if command == "list":
        for name, path in found(repo, "blocks").items():
            b, mine = block(repo, name), "lib" if HERE in path.parents else "own"
            print(f"block {mine} {name:<16} {b.get('kind', '?'):<6} {b.get('cost', '?'):>2}t  {b.get('does', '')[:80]}")
        for name, path in found(repo, "flows").items():
            mine = "lib" if HERE in path.parents else "own"
            print(f"flow  {mine} {name:<16} {parse(repo, name)[0].get('goal', '')[:90]}")
        return 0
    if command == "show" and rest:
        path = found(repo, "blocks").get(rest[0]) or found(repo, "flows").get(rest[0])
        print(f"# {path.as_posix()}\n{read(path)}" if path else f"no block or flow named {rest[0]}")
        return 0 if path else 1
    if command == "check":
        names = rest[:1] or list(found(repo, "flows"))
        bad = [f for n in names for f in faults(repo, n)]
        bad += [f for n in ([] if rest else found(repo, "blocks")) for f in block_faults(block(repo, n))]
        bad = list(dict.fromkeys(bad))
        print("\n".join(bad) or f"check: ok ({', '.join(names)})")
        return 1 if bad else 0
    if command == "compose" and rest:
        words = [w for i, w in enumerate(rest[1:]) if not w.startswith("--") and not rest[i].startswith("--")]
        path = compose(repo, rest[0], words, opt(rest, "--loop"), opt(rest, "--max", "5"),
                       opt(rest, "--until"), opt(rest, "--then"), opt(rest, "--goal"))
        bad = faults(repo, rest[0])
        print(f"wrote {path.as_posix()}" + ("\n" + "\n".join(bad) if bad else "; check: ok"))
        return 1 if bad else 0
    if command == "run" and rest:
        state = start(repo, rest[0], opt(rest, "--goal"), "--dry" in rest)
        if "--dry" in rest:
            head, steps, _ = parse(repo, rest[0])

            def plan(steps: list, pad: str) -> None:
                for s in steps:
                    if s[0] == "block":
                        b = block(repo, s[1])
                        print(f"{pad}{s[1]} ({b['kind']}, {b.get('cost', '1')}t)" + "".join(f" {k}={v}" for k, v in s[2].items()))
                    else:
                        print(f"{pad}loop max={s[1]['max']} until {s[1]['until']}")
                        plan(s[1]["body"], pad + "  ")
            print(f"plan: {rest[0]}  goal: {state['goal'] or '(none)'}  budget: {head.get('budget', '(none)')}")
            plan(steps, "  ")
            print(f"price: at most {price(repo, steps)} turns (every loop to its max)\n")
        else:
            print(f"run {state['id']} started in {(repo / '.flow' / state['id']).as_posix()}\n")
        print(instructions(repo, state))
        return 0
    if command == "next":
        print(instructions(repo, load(repo)))
        return 0
    if command == "done":
        state = load(repo)
        record(repo, state, opt(rest, "--exit"), opt(rest, "--note"))
        print(instructions(repo, state))
        return 0
    if command == "status":
        s = load(repo)
        now, most = round_of(s)
        where = s["prog"][s["pc"]]["name"] if s["status"] == "running" else "-"
        print(f"run {s['id']}  flow {s['flow']}  {s['status']}  at {where}" + (f" round {now}/{most}" if most else "")
              + f"  steps {s['steps']}{'/' + s['budget']['steps'] if 'steps' in s['budget'] else ''}  ${s['usd']:.4f}")
        return 0
    if command == "log":
        for line in history(repo, load(repo)):
            print(f"{line['time']}  {line['block']:<12} {line['exit']:<6} r{line.get('round', 0)}  {line.get('note', '')}"
                  + (f"  MISSING {', '.join(line['missing'])}" if line.get("missing") else ""))
        return 0
    if command == "drive" and rest:
        return drive(repo, rest[0], opt(rest, "--goal"), opt(rest, "--model", "haiku"), float(opt(rest, "--max-usd", "0")),
                     opt(rest, "--allow"), "--resume" in rest)
    print(__doc__)
    return 2


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp(prefix="flow test "))

    def call(*argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                code = main(list(argv), repo)
            except SystemExit as stop:
                print(stop)
                code = 1
        return code, out.getvalue()

    own = repo / ".claude" / "flow"
    (own / "blocks").mkdir(parents=True)
    (own / "flows").mkdir(parents=True)
    code, out = call("compose", "t", "inspire", "--loop", "work save-gate", "--max", "3", "--until", "save-gate:pass")
    bad += [f"compose: {out}"] * (code != 0)
    bad += ["check of the composed flow failed"] * (call("check", "t")[0] != 0)
    (own / "blocks" / "judge.md").write_text("---\nname: judge\nkind: decide\ndoes: x\n---\nbody\n", encoding="utf-8")
    cases = {"missing": ("inspire\nno-such-block\n", "no block named no-such-block"),
             "nomax": ("loop until=save-gate:pass\r\n  work\r\n  save-gate\r\n", "loop without max"),
             "cyc-a": ("use cyc-b\n", "use cycle"), "cyc-b": ("use cyc-a\n", "use cycle"),
             "noexits": ("loop max=2 until=judge:pass\n  work\n  judge\n", "needs exits"),
             "outside": ("save-gate\nloop max=2 until=save-gate:pass\n  work\n", "not inside the loop"),
             "stopdo": ("work stop=done\n", "stop= is for decide blocks"),
             "stopexit": ("save-gate stop=maybe\n", "no exit maybe to stop on")}
    for name, (text, _) in cases.items():
        (own / "flows" / f"{name}.flow").write_text(text, encoding="utf-8")
    for name, (_, reason) in cases.items():
        code, out = call("check", name)
        bad += [f"check {name}: wanted exit 1 naming {reason!r}, got {code}: {out.strip()}"] * (code != 1 or reason not in out)
    bad += [f"library flow {n}: {f}" for n in found(HERE, "flows") for f in faults(repo, n)]
    code, out = call("run", "t", "--goal", "x", "--dry")
    bad += [f"dry run: {out}"] * (code != 0 or "step 1: inspire" not in out or (repo / ".flow").exists())
    call("run", "t", "--goal", "x")
    bad += ["run: .flow/.gitignore not written"] * (not (repo / ".flow" / ".gitignore").is_file())
    call("done", "--note", "one move")
    call("done")
    bad += ["a decide block took no --exit"] * (call("done")[0] == 0 or call("done", "--exit", "maybe")[0] == 0)
    call("done", "--exit", "fail")
    for _ in range(2):
        call("done")
        call("done", "--exit", "fail")
    state = load(repo)
    lines = history(repo, state)
    bad += [f"loop to max: status {state['status']}, {len(lines)} log lines (want done, 8)"] * (
        state["status"] != "done" or len(lines) != 8 or lines[-1]["exit"] != "max")
    bad += ["log lines lack block/exit/time/note"] * any({"block", "exit", "time", "note"} - set(x) for x in lines)
    call("run", "t", "--goal", "x")
    call("done")
    call("done")
    code, out = call("done", "--exit", "pass")
    state = load(repo)
    bad += [f"early pass: status {state['status']}, {len(history(repo, state))} lines (want done, 3)"] * (
        state["status"] != "done" or len(history(repo, state)) != 3)
    log_add(repo, state, {"block": "work", "note": "one\u2028two"})
    bad += ["a line break inside a note broke the run's history"] * (history(repo, state)[-1]["note"] != "one\u2028two")
    bad += ["a Windows path lost its backslashes"] * (split(r"ghm check C:\repos\app 'a b'", True) != ["ghm", "check", r"C:\repos\app", "a b"])
    bad += ["a line is read otherwise than the shell reads it"] * (split("a\\ b 'c d' e=\"f g\"", False) != ["a b", "c d", "e=f g"])
    (own / "flows" / "st.flow").write_text("save-gate stop=drop|fail\nwork\n", encoding="utf-8")
    bad += ["check of a good stop= flow failed"] * (call("check", "st")[0] != 0)
    call("run", "st", "--goal", "x")
    call("done", "--exit", "drop")
    state = load(repo)
    bad += [f"stop=drop did not end the run: {state['status']}"] * (not state["status"].startswith("ended: save-gate -> drop"))
    call("run", "st", "--goal", "x")
    call("done", "--exit", "pass")
    bad += [f"stop= ended a run on an exit it does not name: {load(repo)['status']}"] * (load(repo)["status"] != "running")
    (own / "blocks" / "inspire.md").write_text("---\nname: inspire\nkind: think\ndoes: mine\n---\nOWN {goal}\n", encoding="utf-8")
    call("run", "t", "--goal", "shadow")
    bad += ["the owner's block does not shadow the library's"] * ("OWN shadow" not in call("next")[1])
    index = read(HERE / "flow-blocks.base" / "SKILL.md")
    bad += [f"block {n} is not in the flow-blocks SKILL.md index" for n in found(HERE, "blocks") if f"`{n}`" not in index]
    shutil.rmtree(repo, ignore_errors=True)
    fake = [json.dumps({"session_id": "s1", "total_cost_usd": 0.01, "result": "judged; forgot the line"}),
            json.dumps({"session_id": "s1", "total_cost_usd": 0.01, "result": "EXIT: pass"})]
    real_run, asked = subprocess.run, []

    def claude(command, **kw):
        asked.append(command)
        return subprocess.CompletedProcess(command, 0, fake.pop(0) if fake else "", "")
    call("compose", "drive-t", "blind-judge")
    subprocess.run = claude
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            code = drive(repo, "drive-t", "g", "haiku", 1)
            state = load(repo)
            bad += ["drive: a forgotten EXIT line was not asked for once"] * (code != 0 or len(asked) != 2
                                                                            or state["status"] != "done")
            bad += ["drive: the second ask's $ was not counted"] * (abs(state["usd"] - 0.02) > 1e-9)
            state["status"], state["pc"] = "stopped: test", state["pc"] - 1
            save(repo, state)
            fake[:] = [json.dumps({"session_id": "s1", "total_cost_usd": 0.01, "result": "EXIT: fail"})]
            drive(repo, "drive-t", "", "haiku", 1, again=True)
            after = load(repo)
            bad += ["drive --resume did not go on with the same run"] * (after["id"] != state["id"] or "--resume" not in asked[-1]
                                                                        or abs(after["usd"] - 0.03) > 1e-9)
            # a step that ends without its EXIT line was paid for too
            after["status"], after["pc"] = "stopped: test", after["pc"] - 1
            save(repo, after)
            fake[:] = [json.dumps({"session_id": "s1", "total_cost_usd": 0.01, "result": "no line"})] * 2
            drive(repo, "drive-t", "", "haiku", 1, again=True)
            bad += [f"drive: a step without its EXIT line cost nothing: {load(repo)['usd']}"] * (abs(load(repo)["usd"] - 0.05) > 1e-9)
            # one driver per run: while the first is at work, a second --resume from another process is refused and pays nothing
            second, script = [], Path(repo) / "second.py"
            script.write_text("import subprocess, sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nimport flow\n"
                              "flow.subprocess = type('P', (), {'DEVNULL': 0, 'run': staticmethod(lambda *a, **k: "
                              "subprocess.CompletedProcess(a, 0, '', ''))})\nflow.drive(Path(sys.argv[2]), 'drive-t', '', 'haiku', 1, again=True)\n",
                              encoding="utf-8")

            def first(command, **kw):
                second.append(real_run([sys.executable, "-B", str(script), str(HERE), str(repo)], capture_output=True, text=True))
                return subprocess.CompletedProcess(command, 0, json.dumps({"session_id": "s1", "total_cost_usd": 0.01, "result": "EXIT: pass"}), "")
            subprocess.run = first
            bad += ["drive: the first driver did not finish"] * (drive(repo, "drive-t", "", "haiku", 1, again=True) != 0)
            bad += [f"drive: a second driver ran beside the first: {second[0].stdout}{second[0].stderr[-300:]}"] * (
                "has a driver at work" not in second[0].stderr or second[0].returncode == 0)
    except SystemExit as stop:
        bad.append(f"drive test stopped: {stop}")
    finally:
        subprocess.run = real_run
    told = " ".join(drive_command("go", "haiku", 1, "", "Bash(python3 -m unittest:*)"))   # live run 2026-12-13
    bad += ["drive: a child cannot run flow_split.py unasked"] * ("flow.split/flow_split.py:*)" not in told)
    bad += ["drive: a child cannot run flow.py unasked"] * ("flow-blocks/flow.py:*)" not in told)
    bad += ["drive: a child cannot start a burst helper"] * (" Agent " not in told)
    bad += ["drive: a step would reopen the split gate"] * (not drive_command("go", "haiku", 1, "")[2].startswith("noflow"))
    bad += ["drive: --allow was dropped"] * ("Bash(python3 -m unittest:*)" not in told)
    print("\n".join(bad) or f"FLOW OK ({len(found(HERE, 'blocks'))} blocks, {len(found(HERE, 'flows'))} flows)")
    return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
