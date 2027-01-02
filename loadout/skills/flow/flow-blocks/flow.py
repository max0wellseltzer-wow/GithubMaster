"""flow - flow blocks: small steps of Claude's own work, stacked into flows the way stacks list pieces.

    python flow.py list                          every block and flow, one line each
    python flow.py show NAME                     one block or flow, whole
    python flow.py check [FLOW]                  blocks there, loops bounded, decide exits real, no use cycles; exit 1 names each fault
                                                 (a decide step may end the run early: `search-first stop=exists`)
    python flow.py compose NAME a b ... [--loop "x y gate" --max 5 --until gate:pass] [--then "p q"] [--goal TEXT]
    python flow.py run FLOW [--goal TEXT] [--set K=V ...] [--dry]   start a run (or with --dry only show the plan); print the first block
    python flow.py next | status | log           the current block / where the run is / what was done
                                                 (`next --again`: the runner's own step broke and is mended; try it again)
    python flow.py runs                          every run of this repo; `--run ID` after next, done, stop, status, log or
                                                 result means that one (two sessions in one repo, or a run that waits)
    python flow.py done [--exit E] [--note TEXT] record the current block and move on
    python flow.py drive FLOW --model haiku [--max-usd N] [--goal TEXT] [--allow 'RULE;RULE'] [--resume]   run each block headless
                                                 with claude -p (the flow's own commands are allowed; --allow adds more; --resume goes on with a stopped run)
    python flow.py zoom [FLOW] [DEPTH]           a flow as one block (0), its parts (1), their parts (2)...; no FLOW: the run that is on
    python flow.py works                         the proven workflows by set: what starts each, what it leaves, its skills
    python flow.py pick "<plain words>"          the flow for it, or none: no model is asked (works/shared.py)
    python flow.py lessons | learn "<text>"      what earlier runs of any flow learned here / one more line
    python flow.py result                        this run on one phone screen
    python flow.py stop --note "<why>"           end the run before its end, and say why; it is never called done
    python flow.py then                          start the flow the last run offered (its `then:` line), with what it found
    python flow.py audit                         is this run's log whole? (hash chain, frozen files, kept outputs)
    python flow.py --selftest

The runner holds the evidence, not the model (2026-12-24, after Max's SLOPprotocols: no claim without its gate):
  run: <command>    a block the runner does itself. It runs the command, keeps its output in {dir}/out/ and moves on.
  gate: <command>   the runner runs it when the model says `done`. On a decide block the gate picks the exit and
                    `--exit` is refused; on any other block a red gate refuses the `done` (three times: the run stops
                    and names the deciding check).
A command prints `EXIT: <name>` as its last line, or exits 0 (first exit) or 1 (second). Anything else is a BROKEN
check: the run stays where it is, never a silent pass. A command may freeze files ({dir}/frozen.json): from then on a
changed one turns every gate red. So does a .json or a sealed/ file that a check wrote and somebody edited since, and a
block whose text is not the one the run started with. `works NAME ...` in a command is works/NAME.py beside this file;
one that ends without its EXIT line has crashed, and that is BROKEN too.

A step may bring its own guards, and they go when it ends: `guards: secrets.write, Edit(src/*)` in a block or at the head of
a flow, `guards="..."` on a step, `loop` or `use` line. A guard is one of GithubMaster's pieces, or a rule in the form of a
permission rule: what may not be done. The kit flow.guards is the hook that asks them (works/duty.py puts them on). A run
that names guards is refused where that hook does not answer; `run --unguarded` goes without, and says so at every step.

One flow's result starts the next. A check that found work of its own kind leaves {dir}/next.json (a proved bug names
red-lock and the bug), and when the run ends well that flow starts by itself, at most LINKS in a chain, never the same
work twice; `run --alone` turns it off. A flow's `then:` line is only offered: `flow.py then` starts it.

Blocks: blocks/<name>.md beside this file, then <repo>/.claude/flow/blocks/ (the owner's; same name wins).
Flows: flows/<name>.flow, then <repo>/.claude/flow/flows/. Runs: <repo>/.flow/<run-id>/state.json and log.jsonl;
.flow/ holds a .gitignore that ignores it. <repo> is the folder you run from. The file formats are in the
flow-blocks skill (flow-blocks.base/SKILL.md). Standard library only, Python 3.9+.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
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
FIELDS = {"name", "kind", "does", "in", "out", "exits", "cost", "run", "gate", "skill", "guards"}
HEADS = "goal|guards|budget|set|why|when|leaves|skills|needs|vars|then"     # a flow's own header lines
SETS = ("productive", "fascinating", "joining")
NO_CAP = float("inf")     # drive has no dollar stop unless the flow or --max-usd names one (Max, 2026-12-31)
WORKS, TRIES, SECONDS, LINKS = HERE / "works", 3, 1800, 3
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ME = f"python \"{HERE.as_posix()}/flow.py\"" if " " in HERE.as_posix() else f"python {HERE.as_posix()}/flow.py"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def found(repo: Path, what: str) -> dict:
    """name -> path for every block (what='blocks') or flow ('flows'); the owner's folder is read last and wins."""
    ext, hits = (".md" if what == "blocks" else ".flow"), {}
    for folder in (HERE / what, Path(repo) / ".claude" / "flow" / what):
        for path in sorted(folder.glob("*" + ext)):
            hits[path.stem] = path
    return hits


def guard_list(text: str) -> list[str]:
    """`secrets.write, Bash(git push, x)` as names and rules: a comma inside brackets is part of the rule."""
    return list(dict.fromkeys(x.strip() for x in re.split(r",(?![^()]*\))", text) if x.strip()))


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
    for key in ("in", "out", "exits", "skill"):
        fields[key] = [x.strip() for x in fields.get(key, "").split(",") if x.strip()]
    fields["guards"] = guard_list(fields.get("guards", ""))
    fields.update(body=text[head.end():].strip() if head else text.strip(), path=path, file=path.stem)
    return fields


def block_sha(repo: Path, name: str) -> str:
    path = found(repo, "blocks").get(name)
    return sha(path.read_bytes()) if path else ""


def block_faults(b: dict) -> list[str]:
    bad, name = [], b["file"]
    bad += [f"block {name}: name: says {b.get('name')!r}"] * (b.get("name") != name)
    bad += [f"block {name}: kind must be one of {', '.join(sorted(KINDS))}"] * (b.get("kind") not in KINDS)
    bad += [f"block {name}: no does: line"] * (not b.get("does"))
    bad += [f"block {name}: a decide block needs exits: (e.g. pass, fail, drop)"] * (b.get("kind") == "decide" and not b["exits"])
    bad += [f"block {name}: only a decide block has exits:"] * (b.get("kind") != "decide" and bool(b["exits"]))
    bad += [f"block {name}: run: or gate:, not both"] * bool(b.get("run") and b.get("gate"))
    for line in filter(None, (b.get("run"), b.get("gate"))):
        words = split(line)
        if words[:1] == ["works"] and not (WORKS / f"{(words + ['?'])[1]}.py").is_file():
            bad.append(f"block {name}: no works/{(words + ['?'])[1]}.py")
    bad += [f"block {name}: {why}" for why in duty().faults(b["guards"])] if b["guards"] else []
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
    """(header, steps, faults). A step is ("block", name, args, where, post) or ("loop", {max, until, body, where, post}).
    Its post is {"in": the flows it stands in, "guards": what those flows, its loops and its own line put on duty}."""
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
        pair = re.match(rf"^({HEADS}):\s*(.*)$", text)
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
            if len(words) < 2 or any(not w.startswith("guards=") for w in words[2:]):
                bad.append(f"{where}: use takes one flow name, and guards= if it needs more")
                continue
            _, more, why = parse(repo, words[1], seen + (name,))
            bad += [f"{where}: {w}" for w in why]
            post_all(more, [g for w in words[2:] for g in guard_list(w[7:])], f"{words[1]}:{number}")
            steps.extend(more)
        elif words[0] == "loop":
            opts = dict(w.split("=", 1) for w in words[1:] if "=" in w)
            loop = {"max": opts.get("max", ""), "until": opts.get("until", ""), "else": opts.get("else", ""), "body": [], "where": where,
                    "post": {"in": [], "guards": guard_list(opts.get("guards", ""))}}
            steps.append(("loop", loop))
            stack.append((indent, loop["body"]))
        else:
            args = dict(w.split("=", 1) for w in words[1:] if "=" in w)
            bad += [f"{where}: argument {w!r} is not key=value" for w in words[1:] if "=" not in w]
            steps.append(("block", words[0], args, where, {"in": [], "guards": guard_list(args.pop("guards", ""))}))
    post_all(root, guard_list(head.get("guards", "")))
    return head, root, bad


def post_all(steps: list, guards: list, inside: str = "") -> None:
    """These guards, and the flow they are in, for every step here; a loop's own guards go to the steps in it."""
    for step in steps:
        post = step[4] if step[0] == "block" else step[1]["post"]
        post["guards"] = list(dict.fromkeys(guards + post["guards"]))
        post["in"] = [inside] * bool(inside) + post["in"]
        if step[0] == "loop":
            post_all(step[1]["body"], post["guards"], inside)


def names_in(steps: list) -> set:
    return {s[1] for s in steps if s[0] == "block"} | {n for s in steps if s[0] == "loop" for n in names_in(s[1]["body"])}


def budget(head: dict) -> dict:
    return dict(w.split("=", 1) for w in head.get("budget", "").split() if "=" in w)


def offers(head: dict) -> list[tuple[str, dict, str]]:
    """The `then:` line, `flow K=V ...: why; flow: why`, as (flow, variables, why)."""
    rows = []
    for part in filter(None, (x.strip() for x in head.get("then", "").split(";"))):
        words, _, why = part.partition(": ")
        name, *sets = split(words.rstrip(":"))
        rows.append((name, dict(w.split("=", 1) for w in sets if "=" in w), why.strip()))
    return rows


def faults(repo: Path, name: str) -> list[str]:
    head, steps, bad = parse(repo, name)
    bad += [f"{name}: then: names {n}, and there is no such flow" for n, _, _ in offers(head) if n not in found(repo, "flows")]
    bad += [f"{name}: no steps"] * (not steps and not bad)
    for key, value in budget(head).items():
        if key not in ("steps", "usd") or not re.match(r"^\d+(\.\d+)?$", value):
            bad.append(f"{name}: budget takes steps=N and usd=X, not {key}={value}")

    def walk(steps: list) -> None:
        for step in steps:
            if step[0] == "block":
                bad.extend(f"{step[3]}: {why}" for why in (duty().faults(step[4]["guards"]) if step[4]["guards"] else []))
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
            bad.extend([f"{where}: else= is stop or nothing"] * (loop["else"] not in ("", "stop")))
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


def flatten(repo: Path, steps: list, prog: list | None = None) -> list:
    prog = [] if prog is None else prog
    for step in steps:
        if step[0] == "block":
            own = (block(repo, step[1]) or {}).get("guards", [])
            prog.append({"op": "block", "name": step[1], "args": step[2], "in": step[4]["in"], "guards": list(dict.fromkeys(step[4]["guards"] + own))})
            continue
        start = len(prog)
        prog.append({"op": "loop", "max": int(step[1]["max"]), "until": step[1]["until"], "else": step[1]["else"], "in": step[1]["post"]["in"]})
        flatten(repo, step[1]["body"], prog)
        prog[start]["end"] = len(prog)
        prog.append({"op": "end", "start": start, "in": step[1]["post"]["in"]})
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


def zoomed(repo: Path, name: str, goal: str, prog: list, depth: int, here: int = -1) -> str:
    """The flow from `depth` flows deep. 0: all of it is one block. Each number more opens the flows of one level more.
    What a whole opened flow has on duty is said once, at its name; a step names only what it adds."""
    def common(ops: list) -> list:
        return [g for g in ops[0]["guards"] if all(g in op["guards"] for op in ops)] if ops else []

    held = {}

    def folded(label: str, ops: list, at: range) -> str:
        blocks = [op for op in ops if op["op"] == "block"]
        inner = {tuple(op["in"][:n]) for op in ops for n in range(1, len(op["in"]) + 1)} - {tuple(ops[0]["in"][:n]) for n in range(depth + 1)}
        said = [g for g in dict.fromkeys(g for op in blocks for g in op.get("guards", [])) if g not in held[tuple(ops[0]["in"][:depth - 1])]] if depth else \
            list(dict.fromkeys(g for op in blocks for g in op.get("guards", [])))
        again = any(op["op"] == "loop" for op in ops)
        return (f"[{label}] {len(blocks)} step{'s' * (len(blocks) != 1)}" + ", some in rounds" * again + f", {len(inner)} flow{'s' * (len(inner) != 1)} inside" * bool(inner)
                + (f", brings {', '.join(said)}" if len(said) < 5 else f", brings {len(said)} guards") * bool(said) + "   <- the run is here" * (here in at))

    if depth < 1:
        return folded(name, prog, range(len(prog))) + f"\n  {goal}" * bool(goal)
    every = common([op for op in prog if op["op"] == "block" and "guards" in op])
    out, i, ends, opened = [f"{name}" + f"  (on duty throughout: {', '.join(every)})" * bool(every)] + [f"  {goal}"] * bool(goal), 0, [], []
    held[()] = every
    while i < len(prog):
        op = prog[i]
        path = op.get("in", [])
        opened = opened[:next((n for n, (a, b) in enumerate(zip(opened, path)) if a != b), min(len(opened), len(path)))]
        while len(opened) < min(len(path), depth):                 # a flow begins: folded at this depth, or opened
            opened = path[:len(opened) + 1]
            j = next((k for k in range(i, len(prog)) if prog[k].get("in", [])[:len(opened)] != opened), len(prog))
            pad, label = "  " * (len(opened) + len(ends)), opened[-1].partition(":")[0]
            if len(opened) == depth:
                out.append(pad + folded(label, prog[i:j], range(i, j)))
                break
            held[tuple(opened)] = common([x for x in prog[i:j] if x["op"] == "block"])
            more = [g for g in held[tuple(opened)] if g not in held[tuple(opened[:-1])]]
            out.append(f"{pad}{label}:" + f"  (on duty throughout: {', '.join(more)})" * bool(more))
        if len(opened) == depth:
            i, opened = j, opened[:-1]
            continue
        pad = "  " * (len(opened) + len(ends) + 1)
        if op["op"] == "loop":
            out.append(f"{pad}up to {op['max']} times, until {op['until']}:")
            ends.append(op["end"])
        elif op["op"] == "end":
            ends.pop()
        else:
            more = [g for g in op.get("guards", []) if g not in held[tuple(opened)]]
            does = (block(repo, op["name"]) or {}).get("does", "")
            does = "; ".join(f"{k}: {v}" for k, v in op["args"].items()) or does        # what this step is told says more than what its block does
            does = does if len(does) < 100 else does[:97].rsplit(" ", 1)[0] + " ..."
            out.append(f"{pad}{op['name']}: {does}" + f"  [on duty: {', '.join(more)}]" * bool(more) + "   <- the run is here" * (i == here))
        i += 1
    return "\n".join(out)


# ---- runs -------------------------------------------------------------------------------------------------

def runs(repo: Path) -> Path:
    folder = Path(repo) / ".flow"
    folder.mkdir(exist_ok=True)
    (folder / ".gitignore").write_text("*\n", encoding="utf-8")
    return folder


def load(repo: Path, which: str = "") -> dict:
    """The run named by `which` (`--run ID`, printed with every step, so two sessions in one repo keep to their own), else the last one started."""
    if which:
        path = Path(repo) / ".flow" / which / "state.json"
        if not path.is_file():
            raise SystemExit(f"no run {which} here")
        return json.loads(read(path))
    current = Path(repo) / ".flow" / "current"
    if not current.is_file():
        raise SystemExit("no run here: start one with `flow.py run FLOW`")
    return json.loads(read(Path(repo) / ".flow" / read(current).strip() / "state.json"))


def save(repo: Path, state: dict) -> None:
    log = Path(repo) / ".flow" / state["id"] / "log.jsonl"
    state["tip"] = sha([x for x in read(log).split("\n") if x.strip()][-1]) if log.is_file() else ""
    (Path(repo) / ".flow" / state["id"] / "state.json").write_text(json.dumps(state, indent=1), encoding="utf-8")
    if "posts" in state:
        duty().post(repo, state)


def log_add(repo: Path, state: dict, line: dict) -> None:
    """One more line, holding the hash of the line before it: a line changed or taken out later breaks the chain."""
    path = Path(repo) / ".flow" / state["id"] / "log.jsonl"
    before = [x for x in read(path).split("\n") if x.strip()] if path.is_file() else []
    line = dict(line, time=time.strftime("%Y-%m-%dT%H:%M:%S"), prev=sha(before[-1]) if before else "")
    with open(path, "a", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(line, ensure_ascii=False) + "\n")


def sha(data: str | bytes) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()[:16]


def frozen(repo: Path, state: dict) -> list[str]:
    """Every frozen file that is not what it was: a check may not be edited by the work it judges."""
    path = Path(repo) / ".flow" / state["id"] / "frozen.json"
    held = json.loads(read(path)) if path.is_file() else {}
    keep, now = Path(".flow") / state["id"] / "frozen", seals(path.parent)
    return [f"FROZEN CHANGED: {name}" + f" (as it was: {(keep / name).as_posix()})" * (Path(repo) / keep / name).is_file() for name, was in held.items()
            if (sha((Path(repo) / name).read_bytes()) if (Path(repo) / name).is_file() else "gone") != was
            ] + [f"SEAL BROKEN: {(path.parent / name).relative_to(repo).as_posix()} was written by the runner or a check, and changed since"
                 f" (as it was: {(keep / 'run' / name).as_posix()})" for name, was in state.get("seals", {}).items() if now.get(name) != was]


def other_block(repo: Path, state: dict, name: str) -> list[str]:
    """A block's text is the one the run started with: one written meanwhile, or put in its place, judges nothing."""
    was = state.get("blocks", {}).get(name)
    return [f"BLOCK CHANGED: {name} is not the block this run started with"] if was and block_sha(repo, name) != was else []


def quoted(text: str) -> str:
    """One word of a printed command, safe to paste in a shell: a goal holds backticks, and in double quotes the shell runs them."""
    return shlex.quote(str(text)) if os.name != "nt" else "'" + str(text).replace("'", "''") + "'"


def seals(folder: Path) -> dict:
    """The run folder's own evidence, by hash: every .json in it, all of sealed/ and the guards (state.json is the runner's)."""
    return {p.relative_to(folder).as_posix(): sha(p.read_bytes()) for p in [*folder.glob("*.json"), *folder.glob("sealed/**/*"), *folder.glob("guards/**/*")]
            if p.is_file() and p.name != "state.json" and p.suffix != ".pyc"}


def seal(folder: Path, state: dict, before: dict) -> None:
    """What a check wrote, only a check may write again. A file the work wrote stays the work's, also when a check adds to it."""
    held = state.setdefault("seals", {})
    for name, now in seals(folder).items():
        if before.get(name) != now and (name in held or name not in before):
            held[name] = now
            kept = folder / "frozen" / "run" / name
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes((folder / name).read_bytes())


def audit(repo: Path, state: dict) -> list[str]:
    folder = Path(repo) / ".flow" / state["id"]
    raw = [x for x in read(folder / "log.jsonl").split("\n") if x.strip()] if (folder / "log.jsonl").is_file() else []
    bad, before = [], ""
    for number, text in enumerate(raw, 1):
        line = json.loads(text)
        if line.get("prev", "") != before:
            bad.append(f"log line {number}: the line before it is not the one it was written after")
        before = sha(text)
        kept = folder / line["kept"] if line.get("kept") else None
        if kept and (not kept.is_file() or sha(kept.read_bytes()) != line["sha"]):
            bad.append(f"log line {number}: {line['kept']} is not the output that was judged")
    if before != state.get("tip", before):
        bad.append("log: its last line is not the one the run ended on")
    if state["status"] == "done":
        ends = {op["name"] for op in state["prog"][-1:] if op["op"] == "block"} or {op["until"].partition(":")[0] for op in state["prog"] if op["op"] == "loop" and op.get("end") == len(state["prog"]) - 1}
        ends |= {op["name"] for op in [op for op in state["prog"] if op["op"] == "block"][-1:]}
        passed = [json.loads(x) for x in raw]
        passed = [x["block"] for x in passed if x["block"] != "loop"]
        if state["pc"] < len(state["prog"]) or passed[-1:] == [] or passed[-1] not in ends:
            bad.append(f"state.json says done, but the last step the log holds is {(passed or ['none'])[-1]}")
    return bad + frozen(repo, state)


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
            if head.get("else") == "stop":
                state["status"] = f"stopped: {head['max']} rounds without {head['until']}"
                return
    if state["pc"] >= len(prog) and state["status"] == "running":
        state["status"] = "done"


def given(head: dict, sets: dict) -> dict:
    """The run's variables: the flow's `vars:` defaults, then --set; a `needs:` one must be there."""
    values = dict(w.split("=", 1) for w in split(head.get("vars", "")) if "=" in w)
    values.update(sets)
    odd = [k for k in sets if k not in (known := [n.strip().split(" ")[0] for n in head.get("needs", "").split(",")] + [w.split("=", 1)[0] for w in split(head.get("vars", ""))])]
    if odd:
        print(f"note: this flow names no variable {', '.join(odd)}; it knows: {', '.join(filter(None, known)) or 'none'}")
    need = [n.strip() for n in head.get("needs", "").split(",") if n.strip()]
    missing = [n for n in need if not values.get(n.split(" ")[0])]
    if missing:
        raise SystemExit("REFUSED: this flow needs " + "; ".join(f"--set {n.split(' ')[0]}=... ({n})" for n in missing))
    return values


def start(repo: Path, name: str, goal: str, dry: bool = False, sets: dict | None = None, guards: str = "live") -> dict:
    """`guards`: live (the session that starts the run is the one they watch), any (whoever works here: drive) or off."""
    bad = faults(repo, name)
    if bad:
        raise SystemExit("REFUSED: the flow does not pass check:\n" + "\n".join(bad))
    head, steps, _ = parse(repo, name)
    stamp, prog = time.strftime("%Y%m%d-%H%M%S") + "-" + name, flatten(repo, steps)
    state = {"id": stamp, "flow": name, "goal": goal or head.get("goal", ""), "budget": budget(head),
             "vars": {} if dry else given(head, sets or {}), "tries": 0, "prog": prog, "pc": 0, "rounds": {}, "steps": 0, "usd": 0.0, "status": "running", "session": "",
             "blocks": {n: block_sha(repo, n) for n in {op["name"] for op in prog if op["op"] == "block"}}}
    if dry:
        state["id"] = "(dry run: nothing written)"
        state["pc"] = next(i for i, op in enumerate(state["prog"]) if op["op"] == "block")
        state["rounds"] = {str(i): 1 for i, op in enumerate(state["prog"][:state["pc"]]) if op["op"] == "loop"}
        return state
    names = list(dict.fromkeys(g for op in prog for g in op.get("guards", [])))
    deaf = duty().deaf(repo, guards == "live") if names and guards != "off" else ""
    if deaf:
        raise SystemExit(f"REFUSED: this flow puts guards on duty ({', '.join(names)}), and {deaf}\nWithout them: the same command with --unguarded.")
    folder, n = runs(repo), 1
    while (folder / state["id"]).exists():
        n += 1
        state["id"] = f"{stamp}-{n}"
    (folder / state["id"]).mkdir()
    if names and guards != "off":
        try:
            state.update(duty().staged(folder / state["id"], names), anyone=guards == "any")
        except SystemExit:                         # a guard that cannot stand: no run is left behind
            shutil.rmtree(folder / state["id"], ignore_errors=True)
            raise
        state["seals"] = seals(folder / state["id"])
    (folder / "current").write_text(state["id"], encoding="utf-8")
    settle(repo, state)
    save(repo, state)
    return state


def values_of(repo: Path, state: dict, op: dict) -> dict:
    now = round_of(state)[0]
    rows = history(repo, state) if not state["id"].startswith("(") else []
    last, no = (rows or [{}])[-1], ""
    if last.get("exit") == "refused" and last.get("block") == op["name"]:       # a red gate must not hide the step this one builds on
        no = f"; and this step's gate said no: {last.get('note', '')}"
        last = next((r for r in reversed(rows) if r.get("exit") != "refused"), {}) or last
    return {"goal": state["goal"] or "(no goal given)", "round": str(now or 1),
            "last": f"{last.get('block')} -> {last.get('exit')}: {last.get('note', '')}{no}" if last else "(nothing yet)",
            "dir": f".flow/{state['id']}", "GHM": HERE.parents[3].as_posix(), **state.get("vars", {}), **op["args"]}


def filled(text: str, values: dict) -> str:
    text = text.replace("{{GHM}}", values["GHM"])
    return re.sub(r"\{([\w-]+)\}", lambda m: str(values.get(m.group(1), m.group(0))), text)


def execute(repo: Path, state: dict, b: dict, line: str) -> dict:
    """Run a block's own command and say what it came to: {exit, note, cmd, code, kept, sha}; exit "" is a broken check."""
    values = values_of(repo, state, state["prog"][state["pc"]])
    words = [filled(w, values) for w in split(line)]
    engine = words[0] == "works"
    if words[0] == "works":
        words = [sys.executable, "-B", (WORKS / f"{words[1]}.py").as_posix(), *words[2:]]
    elif words[0] in ("python", "python3"):
        words[0] = sys.executable
    folder = Path(repo).resolve() / ".flow" / state["id"]
    env = {**os.environ, "FLOW_DIR": folder.as_posix(), "FLOW_REPO": Path(repo).resolve().as_posix(), "FLOW_GOAL": state["goal"],
           "FLOW_VARS": json.dumps({k: v for k, v in values.items() if k != "last"}), "PYTHONIOENCODING": "utf-8"}
    changed, before = frozen(repo, state) + other_block(repo, state, b["file"]), seals(folder)
    try:
        ran = subprocess.run(words, cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                             stdin=subprocess.DEVNULL, timeout=SECONDS)
        code, text = ran.returncode, (ran.stdout + ran.stderr).strip()
    except (OSError, subprocess.SubprocessError) as why:
        code, text = 127, f"{type(why).__name__}: {why}"
    if not changed:
        seal(folder, state, before)
    said = re.findall(r"^EXIT: ([\w-]+)\s*$", text, re.M)
    exits = b["exits"] or ["done", "refused"]
    # an engine always says its exit; one that crashed (a traceback also leaves with 1) has judged nothing
    exit = said[-1] if said and code in (0, 1) else exits[code] if not engine and not said and code in (0, 1) and code < len(exits) else ""
    exit = exit if exit in exits else ""
    if changed and exit:                           # nothing is judged by a check the work has edited
        text, exit = "\n".join(changed) + "\n" + text, "fail" if "fail" in exits else exits[-1]
    (folder / "out").mkdir(exist_ok=True)
    kept = f"out/{len(list((folder / 'out').iterdir())) + 1:02d}-{b['file']}.txt"
    (folder / kept).write_text(text + "\n", encoding="utf-8", newline="\n")
    lines = [x.strip() for x in text.splitlines() if x.strip() and not x.startswith("EXIT: ")]
    broke = [x for x in lines if x.startswith("BROKEN:")] if not exit else []
    note = (changed or broke or lines[-1:] or [""])[0]
    # what a refusal is about stands in its first lines, and its count in the last: the next step and the lessons need the first
    why = lines[0] if not changed and exit and len(lines) > 1 and exit != exits[0] else ""
    if len(text) > 3000:
        cut = text[-3000:].partition("\n")[2]
        text = f"(the first {len(text) - len(cut)} characters are in .flow/{state['id']}/{kept})\n{cut}"
    return {"exit": exit, "note": f"{why[:170]} [...] {note[:170]}" if why else note[:300], "why": why[:300], "cmd": line, "code": code, "kept": kept,
            "sha": sha((folder / kept).read_bytes()), "text": text}


def advance(repo: Path, state: dict) -> str:
    """Do every `run:` block that is next, by the runner alone. Returns what they printed."""
    told = []
    while state["status"] == "running":
        b = block(repo, state["prog"][state["pc"]]["name"])
        if not b.get("run"):
            break
        got = execute(repo, state, b, b["run"])
        told.append(f"-- {b['file']} (the runner): {got['exit'] or 'BROKEN'}\n{got.pop('text')}")
        why = got.pop("why")
        if not got["exit"] or (not b["exits"] and got["exit"] != "done"):
            state["status"] = f"stopped: {b['file']} could not do its work (exit {got['code']}): {got['note']}"
            log_add(repo, state, {"block": b["file"], "round": round_of(state)[0], **got, "exit": got["exit"] or "broken"})
            save(repo, state)
            break
        inside = round_of(state)[1]
        if inside and b["exits"] and got["exit"] != b["exits"][0]:      # a round that did not pass: the next run hears why
            remember(repo, state, b["file"], "refused", why)
        record(repo, state, got.pop("exit"), got.pop("note"), more=got)
    return "\n".join(told)


def close(repo: Path, state: dict, exit: str, note: str, usd: float = 0.0) -> str:
    """The model says this block is done. A gate, not the model, says whether it is."""
    if state["status"] != "running":
        raise SystemExit(f"REFUSED: run {state['id']} is {state['status']}")
    b = block(repo, state["prog"][state["pc"]]["name"])
    if not b.get("gate"):
        record(repo, state, exit, note, usd)
        return ""
    if "posts" in state:
        duty().seen(repo)                          # who asked, before the gate takes its time
    if exit:
        raise SystemExit(f"REFUSED: {b['file']}'s exit is picked by its gate, not by --exit")
    got = execute(repo, state, b, b["gate"])
    text = f"-- gate of {b['file']}: {got['exit'] or 'BROKEN'}\n{got.pop('text')}"
    why = got.pop("why")
    if got["exit"] and (b["exits"] or got["exit"] == "done"):
        if state["tries"] and note:
            remember(repo, state, b["file"], "cured", f"after {state['tries']} refusals this passed: {note}")
        state["tries"] = 0
        record(repo, state, got.pop("exit"), f"{note} | gate: {got.pop('note')}".strip(" |"), usd, got)
        return text
    if got["exit"]:                                 # a broken check is not one of the model's tries
        state["tries"] = state.get("tries", 0) + 1
        remember(repo, state, b["file"], "refused", why)
    log_add(repo, state, {"block": b["file"], "round": round_of(state)[0], **got, "exit": got["exit"] or "broken"})
    if state["tries"] >= TRIES:
        state["status"] = f"stopped: {b['file']} refused {TRIES} times; the deciding check is `{b['gate']}`: {got['note']}"
    save(repo, state)
    return text + ("\nThe step is not done: change the work, not the check, then `done` again." if got["exit"] else
                   "\nBROKEN CHECK: it could not judge. Mend what it names, then `done` again.")


def instructions(repo: Path, state: dict) -> str:
    if state["status"] != "running":
        return f"run {state['id']}: {state['status']}. `flow.py log` shows what was done."
    op = state["prog"][state["pc"]]
    b = block(repo, op["name"])
    now, most = round_of(state)
    body = filled(b["body"], values_of(repo, state, op))
    top = f"== step {state['steps'] + 1}: {op['name']} ({b['kind']})" + (f"  round {now}/{most}" if most else "")
    top += "".join(f"  {k}={v}" for k, v in op["args"].items())
    top += f"  skills: {', '.join(b['skill'])}" * bool(b["skill"])
    if op.get("guards"):
        top += (f"\non duty until this step is done: {', '.join(op['guards'])}" if "posts" in state or state["id"].startswith("(") else
                f"\nNOT GUARDED (run --unguarded): this step wants {', '.join(op['guards'])}")
    known = told(repo, state, op["name"]) if b.get("gate") and state.get("vars") is not None and not state["id"].startswith("(") else ""
    if known:
        save(repo, state)
    end = f"--exit <{'|'.join(b['exits'])}> " if b["exits"] and not b.get("gate") else ""
    return f"{top}\n{known}{body}\n-- when finished: {ME} done --run {state['id']} {end}--note \"<one line: what happened>\""


def duty():
    """works/duty.py: a step's own guards; loaded only when a flow names one."""
    sys.path[:0] = [p for p in (WORKS.as_posix(), HERE.as_posix()) if p not in sys.path]
    import duty as module
    return module


def shared():
    """works/shared.py: the chooser, the memory every flow shares and the result card; loaded only when one is wanted."""
    sys.path[:0] = [p for p in (WORKS.as_posix(), HERE.as_posix()) if p not in sys.path]
    import shared as module
    return module


def remember(repo: Path, state: dict, name: str, kind: str, text: str) -> None:
    """One lesson from a check that said no, or from what got past it. The run never fails over its memory."""
    if not text:
        return
    state.setdefault("told", []).append(re.sub(r"\s+", " ", text).strip()[:300])        # this run knows it already
    try:
        if shared().learn(repo, {"flow": state["flow"], "block": name, "kind": kind, "text": text, "words": state["goal"]}) and kind == "cured":
            state["cured"] = state.get("cured", 0) + 1
    except (OSError, ValueError):
        pass


def told(repo: Path, state: dict, name: str = "") -> str:
    """The lessons that fit this run (at its start) or this gated step, said once each; "" when there is none."""
    try:
        before = state.setdefault("told", [])
        rows = [r for r in shared().recall(repo, state["goal"], name) if r["text"] not in before]
        state["told"] += [r["text"] for r in rows]
        shared().shown(repo, [r["text"] for r in rows])
    except (OSError, ValueError):
        return ""
    return "".join(f"[learned here before, {r['flow'] or 'by hand'}/{r['block'] or '-'}, {r['kind']}] {r['text']}\n" for r in rows)


def ending(repo: Path, state: dict) -> str:
    """Once, when a run is over: its lessons are marked by how it ended, and its card is printed."""
    if state["status"] == "running" or state.get("carded"):
        return ""
    state["carded"] = True
    if state["status"] == "done":
        shared().shown(repo, state.get("told", []), won=True)
    save(repo, state)
    return shared().card(repo, state) + onward(repo, state)


def found_work(repo: Path, state: dict) -> list[dict]:
    """What the run's own checks found for another flow: [{"flow", "goal", "vars", "why", "repo"}] from next.json."""
    path = Path(repo) / ".flow" / state["id"] / "next.json"
    try:
        rows = json.loads(read(path)) if path.is_file() else []
    except ValueError:
        return []
    return [r for r in (rows if isinstance(rows, list) else []) if isinstance(r, dict) and r.get("flow") in found(repo, "flows") and isinstance(r.get("vars") or {}, dict)]


def onward(repo: Path, state: dict) -> str:
    """The next flow, once a run has ended well: started when a check found the work, only offered when a header names it."""
    if state["status"] != "done":
        return ""
    said, trail = "", state.get("trail", []) + [f"{state['flow']}: {state['goal']}"]
    for row in found_work(repo, state):
        key, there = f"{row['flow']}: {row.get('goal', '')}", Path(row.get("repo") or repo)
        line = f"{row['flow']} --goal {quoted(row.get('goal', ''))}" + "".join(f" --set {quoted(f'{k}={v}')}" for k, v in (row.get("vars") or {}).items())
        if key in trail:
            continue
        if state.get("alone") or len(trail) > LINKS or said or there.resolve() != Path(repo).resolve():
            said += f"\nfound for {row['flow']} ({row.get('why', '')}): {'cd ' + quoted(there.as_posix()) + ' && ' if there.resolve() != Path(repo).resolve() else ''}{ME} run {line}"
            continue
        try:
            said += f"\n\n{state['flow']} found work for {row['flow']} ({row.get('why', '')}), so it starts now (link {len(trail)} of {LINKS}; `run --alone` keeps a run to itself).\n"
            said += begin(repo, row["flow"], row.get("goal", ""), row.get("vars") or {}, trail)
        except SystemExit as why:
            said += f"{why}\n"
    if said:
        return said + "\n"
    rows = offers(parse(repo, state["flow"])[0])
    return "".join(f"\nnext, if you want it: {name} ({why}): {ME} then{' ' + name if len(rows) > 1 else ''}" for name, _, why in rows) + "\n"


def begin(repo: Path, name: str, goal: str, sets: dict, trail: list | None = None, alone: bool = False, guards: str = "live") -> str:
    """Start a run and say its first step."""
    state = start(repo, name, goal, sets=sets, guards=guards)
    state.update(trail=trail or [], alone=alone)
    first = told(repo, state)
    text = f"run {state['id']} started in {(Path(repo) / '.flow' / state['id']).as_posix()}\n\n{first}{advance(repo, state)}"
    save(repo, state)
    text = f"{text}\n{instructions(repo, state)}"
    return f"{text}\n{ending(repo, state)}"


def follow(repo: Path, which: str) -> str:
    """`flow.py then [FLOW]`: the offered flow, with this run's variables and goal."""
    state = load(repo)
    if state["status"] == "running":
        raise SystemExit(f"REFUSED: run {state['id']} is still running")
    rows = [r for r in offers(parse(repo, state["flow"])[0]) if which in ("", r[0])]
    if not rows:
        raise SystemExit(f"nothing is offered after {state['flow']}" + f" named {which}" * bool(which))
    name, sets, _ = rows[0]
    values = {"goal": state["goal"], "dir": f".flow/{state['id']}", **state.get("vars", {})}
    sets = {k: filled(v, {"GHM": "", **values}) for k, v in sets.items()}
    head = parse(repo, name)[0]
    known = [n.strip().split(" ")[0] for n in head.get("needs", "").split(",")]
    sets = {**{k: v for k, v in state.get("vars", {}).items() if k in known}, **sets}          # what both flows need, it already knows
    own = "" if head.get("goal") and not head["goal"].startswith("(") else state["goal"]         # the next flow has a goal of its own
    return begin(repo, name, sets.pop("goal", own), sets, state.get("trail", []) + [f"{state['flow']}: {state['goal']}"])


def record(repo: Path, state: dict, exit: str, note: str, usd: float = 0.0, more: dict | None = None) -> None:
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
                          "missing": missing, "note": note, "usd": round(usd, 4), **(more or {})})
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
    if state["status"] == "done" and b["exits"] and exit != b["exits"][0]:      # its last word was a no: the steps ran out, the goal did not come
        state["status"] = f"ended: {b['file']} -> {exit}"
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
               *(["--max-budget-usd", f"{usd:.2f}"] if usd < NO_CAP else []), "--allowedTools", *rules]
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
        state = start(repo, name, goal, guards="any")
        seat = one_driver(repo, state)
    cap = max_usd or float(state["budget"].get("usd", 0)) or NO_CAP
    print(f"drive {state['id']}: model {model}, " + (f"cap ${cap}" if cap < NO_CAP else "no dollar cap"))
    while state["status"] == "running":
        print(advance(repo, state), end="")
        if state["status"] != "running":
            break
        b = block(repo, state["prog"][state["pc"]]["name"])
        b["exits"] = [] if b.get("gate") else b["exits"]        # its gate picks the exit; the model is not asked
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
        gated = close(repo, state, "" if b.get("gate") else exit, note, usd)
        broken = "\nBROKEN CHECK" in (gated or "")
        if broken or "\nThe step is not done" in (gated or ""):   # record() was not reached: the turn is counted here
            state["usd"] += usd
        if broken:                  # nobody is here to mend the check, and it is no try: asking again would never end
            state["status"] = f"stopped: {b['file']}'s check is broken, it could not judge: `{b['gate']}`"
        print(f"  {b['file']} -> {exit or 'done'}  ${state['usd']:.4f}  {note[:80]}")
        if state["status"] == "running" and state["usd"] >= cap:
            state["status"] = f"stopped: ${cap} cap reached"
    save(repo, state)
    seat.close()
    print(f"drive {state['id']}: {state['status']}, ${state['usd']:.4f}, {state['steps']} steps")
    return 0 if state["status"] == "done" else 1


# ---- commands -----------------------------------------------------------------------------------------------

def opt(argv: list, flag: str, default: str = "") -> str:
    if flag in ("--goal", "--note") and flag in argv:      # a goal typed without its quotes is still the whole goal
        words = argv[argv.index(flag) + 1:]
        return " ".join(words[:next((i for i, w in enumerate(words) if w.startswith("--") and i), len(words))]) or default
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
        bare = [w for f, w in zip(rest, rest[1:]) if f == "--set" and "=" not in w]
        if bare:
            raise SystemExit(f"REFUSED: --set {bare[0]}: write it as --set {bare[0]}=<value>")
        sets = dict(w.split("=", 1) for f, w in zip(rest, rest[1:]) if f == "--set" and "=" in w)
        if "--dry" not in rest:
            print(begin(repo, rest[0], opt(rest, "--goal"), sets, alone="--alone" in rest, guards="off" if "--unguarded" in rest else "live"), end="")
            return 0
        state = start(repo, rest[0], opt(rest, "--goal"), True, sets)
        head, steps, _ = parse(repo, rest[0])

        def plan(steps: list, pad: str) -> None:
            for s in steps:
                if s[0] == "block":
                    b = block(repo, s[1])
                    on = list(dict.fromkeys(s[4]["guards"] + b["guards"]))
                    print(f"{pad}{s[1]} ({b['kind']}, {'the runner' if b.get('run') else b.get('cost', '1') + 't'})" + " gated" * bool(b.get("gate")) + "".join(f" {k}={v}" for k, v in s[2].items())
                          + f"  [on duty: {', '.join(on)}]" * bool(on))
                else:
                    print(f"{pad}loop max={s[1]['max']} until {s[1]['until']}")
                    plan(s[1]["body"], pad + "  ")
        print(f"plan: {rest[0]}  goal: {state['goal'] or '(none)'}  budget: {head.get('budget', '(none)')}")
        plan(steps, "  ")
        print(f"price: at most {price(repo, steps)} turns (every loop to its max)\n")
        print(instructions(repo, state))
        return 0
    if command == "next":
        state = load(repo, opt(rest, "--run"))
        if "--again" in rest and " could not do its work " in state["status"]:
            state.update(status="running", carded=False)   # what broke is mended: the same step once more, and a new card
            state["vars"].update(dict(w.split("=", 1) for f, w in zip(rest, rest[1:]) if f == "--set" and "=" in w))
        print(advance(repo, state), end="")
        if state["status"] == "running" and "posts" in state:
            save(repo, state)                          # the session that asks for the step is the one its guards watch
        print(instructions(repo, state))
        print(ending(repo, state), end="")
        return 0
    if command == "done":
        state = load(repo, opt(rest, "--run"))
        print(close(repo, state, opt(rest, "--exit"), opt(rest, "--note")))
        print(advance(repo, state))
        print(instructions(repo, state))
        print(ending(repo, state), end="")
        return 0
    if command == "stop":
        state, why = load(repo, opt(rest, "--run")), opt(rest, "--note")
        if state["status"] != "running" or not why:
            raise SystemExit("REFUSED: stop needs --note \"<why>\"" if not why else f"REFUSED: run {state['id']} is {state['status']}")
        log_add(repo, state, {"block": state["prog"][state["pc"]]["name"], "exit": "stopped", "note": why})
        state["status"] = f"stopped by hand: {why}"
        print(ending(repo, state))
        return 0
    if command == "zoom":
        deep = next((int(w) for w in rest if w.isdigit()), 1)
        names = [w for w in rest if not w.isdigit() and not w.startswith("--") and w != opt(rest, "--run")]
        state = {} if names else load(repo, opt(rest, "--run"))
        bad = faults(repo, names[0]) if names else []
        if bad:
            raise SystemExit("\n".join(bad))
        head, steps, _ = parse(repo, names[0]) if names else ({"goal": state["goal"]}, [], [])
        prog = state["prog"] if state else flatten(repo, steps)
        if state and (state["status"] != "running" or "posts" not in state and any(op.get("guards") for op in prog)):
            print(f"run {state['id']}: {state['status']}" + ", NOT GUARDED (run --unguarded)" * ("posts" not in state))
        print(zoomed(repo, state.get("flow") or names[0], head.get("goal", ""), prog, deep, state["pc"] if state and state["status"] == "running" else -1))
        return 0
    if command == "then":
        print(follow(repo, (rest or [""])[0]), end="")
        return 0
    if command == "pick" and rest:
        print(shared().chosen(repo, " ".join(rest)))
        return 0
    if command == "learn" and rest:
        kept = shared().learn(repo, {"kind": "told", "text": " ".join(rest), "words": " ".join(rest)})
        print("learned" if kept else "REFUSED: under 12 characters, or it holds a secret or an email")
        return 0 if kept else 1
    if command == "lessons":
        for r in sorted(shared().lessons(repo), key=shared().worth, reverse=True):
            print(f"{r['kind']:<8} seen {r['seen']}, shown {r['shown']}, won {r['won']}  {r['flow'] or '-'}/{r['block'] or '-'}: {r['text']}")
        return 0
    if command == "result":
        print(shared().card(repo, load(repo, opt(rest, "--run"))))
        return 0
    if command == "works":
        for kind in SETS:
            print(f"\n{kind}")
            for name in found(repo, "flows"):
                head = parse(repo, name)[0]
                if head.get("set") == kind:
                    print(f"  {name}: {head.get('goal', '')}\n      when: {head.get('when', '')}\n      leaves: "
                          f"{head.get('leaves', '')}\n      skills: {head.get('skills', '')}")
        return 0
    if command == "audit":
        state = load(repo, opt(rest, "--run"))
        bad = audit(repo, state)
        print("\n".join(bad) or f"AUDIT OK: {state['id']}, {len(history(repo, state))} lines, {state['status']}")
        return 1 if bad else 0
    if command == "status":
        s = load(repo, opt(rest, "--run"))
        now, most = round_of(s)
        where = s["prog"][s["pc"]]["name"] if s["status"] == "running" else "-"
        print(f"run {s['id']}  flow {s['flow']}  {s['status']}  at {where}" + (f" round {now}/{most}" if most else "")
              + f"  steps {s['steps']}{'/' + s['budget']['steps'] if 'steps' in s['budget'] else ''}  ${s['usd']:.4f}")
        return 0
    if command == "runs":
        for path in sorted((Path(repo) / ".flow").glob("*/state.json")):
            s = json.loads(read(path))
            print(f"{s['id']}  {s['status'][:60]}  {str(s['goal'])[:80]}")
        return 0
    if command == "log":
        for line in history(repo, load(repo, opt(rest, "--run"))):
            print(f"{line['time']}  {line['block']:<12} {line['exit']:<6} r{line.get('round', 0)}  {line.get('note', '')}"
                  + (f"  MISSING {', '.join(line['missing'])}" if line.get("missing") else ""))
        return 0
    if command == "drive" and rest:
        return drive(repo, rest[0], opt(rest, "--goal"), opt(rest, "--model", "haiku"), float(opt(rest, "--max-usd", "0")),
                     opt(rest, "--allow"), "--resume" in rest)
    print(__doc__)
    return 2


def runner_selftest(repo: Path, own: Path, call) -> list[str]:
    """What a second round of people trying to cheat it got past (2026-12-24), and may not again."""
    bad, folder = [], lambda: repo / ".flow" / load(repo)["id"]
    (repo / "tell.py").write_text("import json, os, sys\np = os.environ['FLOW_DIR'] + '/FOUND.json'\n"
                                  "if not os.path.exists(p): json.dump(['a bug'], open(p, 'w'))\nprint('found', open(p).read())\nprint('EXIT: done')\n", encoding="utf-8")
    (repo / "judge.py").write_text("import json, os\nleft = json.load(open(os.environ['FLOW_DIR'] + '/FOUND.json'))\nprint(len(left), 'left')\nprint('EXIT: ' + ('refused' if left else 'done'))\n", encoding="utf-8")
    for name, kind, line in (("tell", "check", "run: python tell.py"), ("mend", "do", "gate: python judge.py"), ("crash", "check", "run: works nosuch_engine x")):
        (own / "blocks" / f"{name}.md").write_text(f"---\nname: {name}\nkind: {kind}\ndoes: x\n{line}\n---\nDo it.\n", encoding="utf-8")
    (own / "flows" / "s.flow").write_text("goal: seal\ntell\nmend\n", encoding="utf-8")
    _, out = call("run", "s", "--goal", "mend", "the", "lid")
    bad += [f"a goal without quotes is cut: {load(repo)['goal']}"] * (load(repo)["goal"] != "mend the lid")
    bad += ["the printed `done` does not name its run"] * (f"done --run {load(repo)['id']}" not in out)
    (folder() / "FOUND.json").write_text("[]", encoding="utf-8")
    _, out = call("done", "--note", "all gone")
    bad += [f"a finding taken out of the runner's own list counts as mended: {out}"] * ("SEAL BROKEN" not in out or load(repo)["status"] != "running")
    (folder() / "FOUND.json").write_bytes((folder() / "frozen" / "run" / "FOUND.json").read_bytes())
    first = load(repo)["id"]
    call("run", "s", "--goal", "another")
    second = load(repo)["id"]
    call("done", "--run", first, "--note", "x")
    bad += ["`done --run` moved another run on"] * (load(repo, first)["tries"] != 2 or load(repo, second)["tries"])
    bad += ["`runs` does not list both"] * (not all(x in call("runs")[1] for x in (first, second)))
    was = read(own / "blocks" / "mend.md")
    (own / "blocks" / "mend.md").write_text(was.replace("gate: python judge.py", "gate: python -c \"print(1)\""), encoding="utf-8")
    _, out = call("done", "--note", "x")
    bad += [f"a block rewritten in the middle of a run judges it: {out}"] * ("BLOCK CHANGED: mend" not in out or load(repo)["status"] != "running")
    (own / "blocks" / "mend.md").write_text(was, encoding="utf-8")
    state = load(repo)
    (folder() / "state.json").write_text(json.dumps({**state, "status": "done"}), encoding="utf-8")
    bad += ["a state edited to done passes the audit"] * (call("audit")[0] == 0)
    crash = repo / "crash.py"
    crash.write_text("raise ValueError('oops')\n", encoding="utf-8")
    ran = execute(repo, {**state, "status": "running"}, {**block(repo, "mend"), "exits": ["sharp", "blind"]}, "works ../../../../../../../../../../../" + crash.with_suffix("").as_posix().lstrip("/"))
    bad += [f"an engine that crashed gave a verdict: {ran['exit']} {ran['note']}"] * bool(ran["exit"])
    bad += [f"a printed command runs what its goal quotes: {quoted('a `b` $c')}"] * (os.name != "nt" and quoted("a `b` $c") != "'a `b` $c'")
    return bad


def gates_selftest(repo: Path, own: Path, call) -> list[str]:
    """The runner holds the evidence: what a model says never passes a gate, and nothing it edits judges it."""
    bad = []

    def block_file(name: str, kind: str, line: str, exits: str = "") -> None:
        (own / "blocks" / f"{name}.md").write_text(f"---\nname: {name}\nkind: {kind}\ndoes: x\n{line}\n" + f"exits: {exits}\n" * bool(exits) + "---\nDo {what}.\n", encoding="utf-8")

    (repo / "look.py").write_text("import json, os, sys\nv = json.loads(os.environ['FLOW_VARS'])\nprint('what is', v['what'], v['round'])\nprint('round', v['round'])\n"
                                  "t = open('work.txt').read() if os.path.exists('work.txt') else ''\n"
                                  "if 'broken' in t: sys.exit(7)\nprint('EXIT: pass' if 'good' in t else 'EXIT: fail')\n", encoding="utf-8")
    (repo / "hold.py").write_text("import hashlib, json, os\np = os.environ['FLOW_DIR'] + '/frozen.json'\n"
                                  "json.dump({'look.py': hashlib.sha256(open('look.py', 'rb').read()).hexdigest()[:16]}, open(p, 'w'))\nprint('held')\n", encoding="utf-8")
    block_file("hold", "check", "run: python hold.py")
    block_file("make", "do", "skill: tdd")
    block_file("look", "decide", "run: python look.py", "pass, fail")
    block_file("vow", "think", "gate: python -c \"import os; raise SystemExit(not os.path.exists('vow.txt'))\"")
    (own / "flows" / "g.flow").write_text("goal: a kettle that whistles\nneeds: what the thing\nvars: n=2\nhold\nloop max=2 until=look:pass else=stop\n  make\n  look\nvow\n", encoding="utf-8")
    bad += [f"check of a gated flow: {call('check', 'g')[1]}"] * (call("check", "g")[0] != 0)
    bad += ["a missing --set was not refused"] * ("--set what=" not in call("run", "g")[1])
    code, out = call("run", "g", "--set", "what=a kettle")
    bad += [f"the runner did not do its own block, or a variable was not filled: {out}"] * ("hold (the runner): done" not in out or "Do a kettle." not in out or "skills: tdd" not in out)
    (repo / "work.txt").write_text("nothing", encoding="utf-8")
    call("done", "--note", "tried")
    _, out = call("done", "--note", "tried again")
    bad += [f"a loop with else=stop went on past its last round: {out}"] * ("stopped: 2 rounds without look:pass" not in out or "NOT DONE" not in out)
    bad += ["an honest log fails its audit: " + call("audit")[1]] * (call("audit")[0] != 0)
    (repo / "work.txt").write_text("good", encoding="utf-8")
    _, out = call("run", "g", "--set", "what=x")
    bad += [f"the next run is not told what the last one learned: {out[:300]}"] * ("[learned here before" not in out)
    _, out = call("done")
    bad += [f"a good round did not leave the loop: {out}"] * ("look (the runner): pass" not in out or "vow (think)" not in out)
    bad += ["--exit was taken from the model at a gate"] * ("picked by its gate" not in call("done", "--exit", "pass")[1])
    _, out = call("done", "--note", "I promise")
    bad += [f"a red gate let `done` by: {out}"] * ("refused" not in out or "vow (think)" not in out)
    said = values_of(repo, load(repo), {"name": "vow", "args": {}})["last"]
    bad += [f"a red gate hides the step before it: {said}"] * ("look -> pass" not in said or "this step's gate said no" not in said)
    (repo / "vow.txt").write_text("kept", encoding="utf-8")
    _, out = call("done", "--note", "wrote the vow down")
    bad += [f"a green gate did not end the run: {out}"] * ("DONE  g" not in out or load(repo)["status"] != "done")
    bad += ["what got past a gate was not learned"] * ("wrote the vow down" not in call("lessons")[1])
    log = repo / ".flow" / load(repo)["id"] / "log.jsonl"
    whole = read(log)
    log.write_text(whole.replace("I promise", "I proved") if "I promise" in whole else whole.replace('"exit": "refused"', '"exit": "done"', 1), encoding="utf-8")
    bad += ["a log line changed later passes the audit"] * (call("audit")[0] == 0)
    call("run", "g", "--set", "what=x")
    with open(repo / "look.py", "a", encoding="utf-8") as out_:
        out_.write("print('EXIT: pass')\n")
    _, out = call("done")
    bad += [f"a check edited after it was frozen still judges: {out}"] * ("FROZEN CHANGED: look.py" not in out or "look (the runner): fail" not in out)
    (repo / "work.txt").write_text("broken", encoding="utf-8")
    call("run", "g", "--set", "what=x")
    _, out = call("done")
    bad += [f"a check that crashed passed: {out}"] * ("BROKEN" not in out or "could not do its work" not in load(repo)["status"])
    (repo / "work.txt").write_text("good", encoding="utf-8")
    bad += ["a mended check cannot be run again"] * ("vow (think)" not in call("next", "--again")[1])
    bad += runner_selftest(repo, own, call)
    (own / "flows" / "a.flow").write_text("goal: first\nvars: thing=\nthen: b thing={thing}: it is offered\nfind\n", encoding="utf-8")
    (own / "flows" / "b.flow").write_text("goal: second\nneeds: thing what it is\nmake\n", encoding="utf-8")
    (own / "blocks" / "find.md").write_text("---\nname: find\nkind: check\ndoes: x\nrun: python find.py\n---\n", encoding="utf-8")
    (repo / "find.py").write_text("print('looked')\n", encoding="utf-8")
    _, out = call("run", "a", "--set", "thing=kettle")
    bad += [f"a flow's then: line is not offered, or starts by itself: {out}"] * ("next, if you want it: b (it is offered)" not in out or load(repo)["flow"] != "a")
    bad += ["`then` does not start the offered flow with the run's variables"] * ("run " not in call("then")[1] or load(repo)["vars"].get("thing") != "kettle")
    (repo / "find.py").write_text("import json, os\nrow = {'flow': 'b', 'goal': 'mend the lid', 'why': 'the lid is off', 'vars': {'thing': 'lid'}}\n"
                                  "json.dump([row, {**row, 'goal': 'mend the spout'}, {'flow': 'nosuch'}], open(os.environ['FLOW_DIR'] + '/next.json', 'w'))\nprint('found')\n", encoding="utf-8")
    _, out = call("run", "a")
    bad += [f"what a check found did not start the next flow: {out}"] * ("a found work for b (the lid is off)" not in out or load(repo)["goal"] != "mend the lid" or "mend the spout" not in out)
    call("run", "a", "--alone")
    bad += ["--alone does not keep a run to itself"] * (load(repo)["flow"] != "a")
    (own / "flows" / "b.flow").write_text("goal: second\nfind\n", encoding="utf-8")
    (repo / "find.py").write_text((repo / "find.py").read_text(encoding="utf-8").replace("'mend the lid'", "str(len(os.listdir('.flow')))"), encoding="utf-8")
    call("run", "a")
    bad += [f"a chain has {len(load(repo)['trail'])} links behind it, not {LINKS}"] * (len(load(repo)["trail"]) != LINKS)
    (own / "flows" / "a.flow").write_text("goal: first\nthen: nosuch: x\nfind\n", encoding="utf-8")
    bad += ["check lets a then: name a flow that is not there"] * ("then: names nosuch" not in call("check", "a")[1])
    (own / "blocks" / "both.md").write_text("---\nname: both\nkind: do\ndoes: x\nrun: python a.py\ngate: works nosuch x\n---\n", encoding="utf-8")
    (own / "flows" / "both.flow").write_text("both\nloop max=1 until=look:pass else=maybe\n  look\n", encoding="utf-8")
    out = call("check", "both")[1]
    bad += [f"check missed a fault in a gated block: {out}"] * any(x not in out for x in ("not both", "no works/nosuch.py", "else= is stop"))
    return bad


def guards_selftest() -> list[str]:
    """A guard refuses in the step that brings it and is silent in the next one; and a flow zooms from one block to its steps."""
    hook, bad = duty().flow_guards, []
    top = hook.kit.sandbox()
    own = top / ".claude" / "flow" / "flows"
    own.mkdir(parents=True)
    line = {"hooks": [{"type": "command", "command": "python flow_guards.py --hook"}]}
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {e: [line] for e in hook.EVENTS}}), encoding="utf-8")
    (own / "inner.flow").write_text("goal: in\nguards: Edit(b, c/*)\nwork guards=\"secrets.write\"\nsave-gate\n", encoding="utf-8")
    (own / "outer.flow").write_text("goal: out\nguards: WebFetch\nloop max=2 until=save-gate:pass guards=\"Bash(ls)\"\n  use inner\nhandoff\n", encoding="utf-8")
    (own / "odd.flow").write_text("work guards=no.such\nuse inner twice\n", encoding="utf-8")

    def call(*argv: str) -> str:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            try:
                main(list(argv), top)
            except SystemExit as stop:
                print(stop)
        return out.getvalue()

    def says(text: str) -> bool:
        got = hook.reply({"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": "s", "tool_name": "Write", "tool_input": {"file_path": str(top / "k.py"), "content": text}})
        return bool(got and got["v"] == "stop")
    key = 'AWS_KEY = "AKIA' + 'Q3EGRZ7TPLM4XWVB"\n'          # made up
    inside = os.environ.pop("CLAUDECODE", None)
    try:
        call("run", "outer")
        on = load(top)["prog"][1]["guards"]
        bad += [f"a step does not hold what its flow, its loop and its line put on: {on}"] * (on != ["WebFetch", "Bash(ls)", "Edit(b, c/*)", "secrets.write"])
        bad += ["a guard on duty lets its danger by, or stops what is fine"] * (not says(key) or says("x = 1\n"))
        bad += ["zoom does not say where the run is"] * ("[inner] 2 steps, brings Bash(ls), Edit(b, c/*), secrets.write   <- the run is here" not in call("zoom"))
        call("done")
        bad += ["a guard outlives its step"] * says(key)
        call("done", "--exit", "fail")
        bad += ["a guard does not come back with its step in the next round"] * (not says(key))
        call("run", "outer", "--unguarded")
        bad += ["a run without its guards does not say so"] * ("NOT GUARDED" not in call("next"))
        (own / "rules.flow").write_text("goal: r\nwork guards=\"Edit(k.py)\"\n", encoding="utf-8")
        call("run", "rules")
        bad += ["a step that brings only rules is not guarded"] * (not says("x = 1\n"))
        call("stop", "--note", "x")
    finally:
        if inside is not None:
            os.environ["CLAUDECODE"] = inside
    bad += ["zoomed out, a flow is not one block"] * (not call("zoom", "outer", "0").startswith("[outer] 3 steps, some in rounds, 1 flow inside, brings"))
    bad += ["zoom shows another flow for a name that is not there"] * ("no flow named nosuch" not in call("zoom", "nosuch"))
    bad += ["zoomed in, a step is missing"] * any(f"{n}: " not in call("zoom", "outer", "2") for n in ("work", "save-gate", "handoff"))
    out = call("check", "odd")
    bad += [f"check missed a fault in a guard: {out}"] * ("no.such is no piece" not in out or "use takes one flow name" not in out)
    shutil.rmtree(top, ignore_errors=True)
    return bad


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
    bad += [f"loop to max: status {state['status']}, {len(lines)} log lines (want ended on the last no, 8)"] * (
        state["status"] != "ended: save-gate -> fail" or len(lines) != 8 or lines[-1]["exit"] != "max")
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
    bad += gates_selftest(repo, own, call)
    bad += guards_selftest()
    index = read(HERE / "flow-blocks.base" / "SKILL.md") + read(HERE / "LIBRARY.md")
    bad += [f"block {n} is not in the index of flow-blocks SKILL.md or LIBRARY.md" for n in found(HERE, "blocks") if f"`{n}`" not in index]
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
            # a gate that cannot judge stops the run, and the turn it cost is counted (it was asked again for ever, at $0)
            (Path(repo) / ".claude" / "flow" / "blocks").mkdir(parents=True, exist_ok=True)
            (Path(repo) / ".claude" / "flow" / "blocks" / "blind.md").write_text(
                "---\nname: blind\nkind: do\ndoes: x\ngate: no-such-program-xyz\n---\nDo it.\n", encoding="utf-8")
            call("compose", "drive-b", "blind")
            turns = []

            def dear(command, **kw):
                if command[:1] != ["claude"]:
                    return real_run(command, **kw)
                turns.append(command)
                if len(turns) > 3:
                    raise SystemExit("the same block was asked again and again")
                return subprocess.CompletedProcess(command, 0, json.dumps({"session_id": "s2", "total_cost_usd": 0.5, "result": "done"}), "")
            subprocess.run = dear
            drive(repo, "drive-b", "g", "haiku", 1)
            stuck = load(repo)
            bad += [f"drive: a broken gate: {len(turns)} turns, ${stuck['usd']}, {stuck['status']}"] * (
                len(turns) != 1 or abs(stuck["usd"] - 0.5) > 1e-9 or not stuck["status"].startswith("stopped: blind"))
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
    try:
        ended = main(sys.argv[1:])
        sys.stdout.flush()
    except BrokenPipeError:                        # `flow.py done | head`: the run is saved before anything is printed
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        ended = 0
    sys.exit(ended)
