"""flow.split: Big asks are split into 3-7 one-subject blocks in flow/plan.md before any work.

    UserPromptSubmit, PreToolUse hook:  python -S -B .claude/hooks/flow_split.py --hook
    python flow_split.py --check [flow/plan.md]     says whether a plan is well formed, block by block
    python flow_split.py --selftest

Stratagem 1 of the flow protocol (Max, 2026-12-11: "break down tasks, Claude will think and feel about one thing
... in one burst"). The first burst of a big ask does nothing but cut it into blocks; later bursts each take one.

  UserPromptSubmit  a person's prompt that is big (BIG_WORDS words or more, or LIST_ITEMS list items or more with
                    LIST_WORDS words or more), or that starts with `flow:`, opens a split: the session is told to
                    write flow/plan.md (the shape below) and nothing else. A prompt that starts with `noflow`
                    closes an open split and is never split. Any other prompt, and every machine-delivered one: silent.
  PreToolUse        while a split is open: a tool call that writes a file other than flow/plan.md (Edit, Write,
                    NotebookEdit, a writing shell command), or starts helpers (Agent, Task, Workflow), is refused
                    with what is still missing from the plan. Reading and searching stay free: a good split looks
                    first. A plan that is well formed and newer than the ask closes the split, and the call goes on.
                    An open split older than STALE seconds is dropped. No split open: silent.

The plan (the contract later flow pieces read):

    # Flow: <the ask in one line>
    ## B1 <one subject>
    out: <the one thing this block makes>
    check: <the command, or the thing anyone can see, that proves it done>
    effort: high | low

State: <git folder>/ghm-flow/split.json (never tracked); /flow/ (the top folder only) is in .git/info/exclude. Standard library
only; no model is called. Cost: one hook run per prompt and per tool call; it speaks only when a split opens
(~700 bytes) or a write is refused. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

PLAN = Path("flow") / "plan.md"
STATE = "ghm-flow/split.json"
BIG_WORDS, LIST_ITEMS, LIST_WORDS = 150, 3, 40
FEWEST, MOST = 3, 7
STALE = 3 * 3600
HELPERS = {"Agent", "Task", "Workflow"}
FIELDS = ("out", "check", "effort")
ITEM = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+\S", re.M)
HEAD = re.compile(r"^##\s+B(\d+)\b[ \t:.-]*(.*)$", re.M)
FIELD = re.compile(r"^\s*(out|check|effort)\s*:\s*(.*?)\s*$", re.M | re.I)

ASK = """[flow.split] SPLIT FIRST. This ask is big, so this burst only cuts it into blocks; no work yet.
Write {plan} and nothing else (reading and searching are free; every other write is refused until the plan is whole):

    # Flow: <the ask in one line>
    ## B1 <one subject>
    out: <the one thing this block makes>
    check: <the command, or the thing anyone can see, that proves it done>
    effort: high | low

{fewest}-{most} blocks. One subject each: a block a single burst can hold whole in mind and feel all the way through.
Order them so each block's out feeds the next. A check is something that can fail. effort: high for the blocks
where taste or deep thought decides the result, low for mechanical ones.
When the plan is written, say the blocks to the owner in one line each, then {then}
`noflow` at the start of a message skips this."""

THEN = "start B1."
THEN_RUN = "work them with the flow skill: one burst per block (`python -B .claude/hooks/flow_run.py next`)."

def words(text: str) -> int:
    return len(text.split())


def big(text: str) -> bool:
    n = words(text)
    return n >= BIG_WORDS or (len(ITEM.findall(text)) >= LIST_ITEMS and n >= LIST_WORDS)


def plan_ask(text: str) -> str:
    """The plan's `# Flow: <the ask>`, "" when it has none."""
    found = re.search(r"^#\s+Flow:\s*(.*\S)", text, re.M)
    return found.group(1) if found else ""


def blocks(text: str) -> list:
    """Every `## B<n> <subject>` of a plan, in order: {n, subject, out, check, effort} (a field it lacks is "").
    flow.run reads plans through this too, so the plan has one reader."""
    heads, found = list(HEAD.finditer(text)), []
    for i, head in enumerate(heads):
        body = text[head.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        got = {m.group(1).lower(): m.group(2) for m in FIELD.finditer(body)}
        found.append({"n": int(head.group(1)), "subject": head.group(2).strip(), **{f: got.get(f, "") for f in FIELDS}})
    return found


def faults(text: str) -> list:
    """What is wrong with a plan, [] when it is well formed."""
    bad = [] if plan_ask(text) else ["no `# Flow: <the ask>` line"]
    found = blocks(text)
    if not FEWEST <= len(found) <= MOST:
        bad.append(f"{len(found)} blocks (`## B<n> <subject>`); {FEWEST}-{MOST} wanted")
    for i, block in enumerate(found):
        name = f"B{block['n']}"
        if block["n"] != i + 1:
            bad.append(f"{name} is block {i + 1}: number them B1, B2, ... in order")
        if not block["subject"]:
            bad.append(f"{name} has no subject")
        bad += [f"{name} has no `{f}:`" for f in FIELDS if not block[f]]
        if block["effort"] and block["effort"].lower() not in ("high", "low"):
            bad.append(f"{name} effort is `{block['effort']}`, not high or low")
    return bad


def plan_faults(top: Path, since: float = 0.0) -> list:
    path = top / PLAN
    try:
        if path.stat().st_mtime < since:
            return [f"{PLAN.as_posix()} is older than this ask: write it again"]
        return faults(path.read_text(encoding="utf-8"))
    except OSError:
        return [f"no {PLAN.as_posix()} yet"]


def is_plan(top: Path, target: str) -> bool:
    path = Path(target)
    path = path if path.is_absolute() else top / path
    try:
        return path.resolve() == (top / PLAN).resolve()
    except OSError:
        return False


def reply(ev: dict) -> dict | None:
    top, name = kit.root(ev), ev.get("hook_event_name")
    if name == "UserPromptSubmit":
        text = kit.prompt(ev).strip()
        if not text:
            return None
        if text.lower().startswith("noflow"):
            kit.save(top, STATE, {})
            return None
        if not (text.lower().startswith("flow:") or big(text)):
            return None
        kit.exclude(top, "/flow/")       # anchored: a bare flow/ also hides every deeper folder named flow
        kit.save(top, STATE, {"open": time.time(), "ask": " ".join(text.split())[:300]})
        return kit.context("UserPromptSubmit", ASK.format(plan=PLAN.as_posix(), fewest=FEWEST, most=MOST, then=THEN_RUN if (HERE / "flow_run.py").is_file() else THEN))
    if name != "PreToolUse":
        return None
    state = kit.load(top, STATE)
    since = state.get("open") if isinstance(state, dict) else None
    if not isinstance(since, (int, float)):
        return None
    if time.time() - since > STALE:
        kit.save(top, STATE, {})
        return None
    tool, ask = str(ev.get("tool_name") or ""), ev.get("tool_input") or {}
    targets = kit.writes(tool, ask if isinstance(ask, dict) else {})
    if tool not in HELPERS and all(is_plan(top, t) for t in targets):
        return None                              # a read, a search, or the plan itself
    missing = plan_faults(top, since - 1)
    if not missing:
        kit.save(top, STATE, {})                 # the split is done: this burst may start B1
        return None
    return kit.deny("[flow.split] Split first: write " + PLAN.as_posix() + " before any other work. Still missing: "
                    + "; ".join(missing[:6]) + ". (`noflow` from the owner skips this.)")


def check(argv: list) -> int:
    path = Path(argv[0]) if argv else PLAN
    try:
        bad = faults(path.read_text(encoding="utf-8"))
    except OSError:
        bad = [f"cannot read {path}"]
    return kit.report(f"PLAN {path}", bad)


GOOD = """# Flow: make the thing
## B1 Shape
out: shape.md
check: test -s shape.md
effort: high
## B2 Build
out: thing.py
check: python thing.py --selftest
effort: low
## B3 Prove
out: a bench row
check: python bench.py thing
effort: low
"""


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}  # noqa: E731
    write = lambda path: ev("PreToolUse", tool_name="Write", tool_input={"file_path": str(top / path)})  # noqa: E731
    long = "please " + "do this part and that part " * 30
    listed = "Build these:\n1. a thing that reads\n2. a thing that writes\n3. a thing that checks\n" + "word " * 30
    bad = ["spoke on a plain prompt"] * (reply(ev("UserPromptSubmit", prompt="fix the typo in README")) is not None)
    bad += ["refused with no split open"] * (reply(write("a.py")) is not None)
    bad += ["a short list opened a split"] * (reply(ev("UserPromptSubmit", prompt="1. a\n2. b\n3. c")) is not None)
    said = reply(ev("UserPromptSubmit", prompt=listed))
    bad += ["a long list did not open a split"] * (said is None)
    kit.save(top, STATE, {})
    said = reply(ev("UserPromptSubmit", prompt=long))
    bad += ["a big prompt did not ask for the plan"] * (not said or "SPLIT FIRST" not in str(said))
    bad += ["the ask named flow_run.py where it is not installed"] * ("flow_run.py" in str(said))
    bad += ["flow/ not excluded from git"] * (not kit.git(top, "check-ignore", "flow/plan.md").strip())
    bad += ["a deeper folder named flow was hidden from git"] * bool(kit.git(top, "check-ignore", "kits/flow/x.py").strip())
    bad += ["a read was refused"] * (reply(ev("PreToolUse", tool_name="Read", tool_input={"file_path": "x"})) is not None)
    bad += ["a grep was refused"] * (reply(ev("PreToolUse", tool_name="Bash", tool_input={"command": "grep -rn x ."})) is not None)
    bad += ["writing the plan was refused"] * (reply(write(PLAN)) is not None)
    got = reply(write("a.py"))
    bad += ["a work write was let through"] * (not got or "no flow/plan.md" not in str(got))
    bad += ["a shell write was let through"] * (reply(ev("PreToolUse", tool_name="Bash", tool_input={"command": "echo x > a.py"})) is None)
    bad += ["a helper was let through"] * (reply(ev("PreToolUse", tool_name="Agent", tool_input={"prompt": "go"})) is None)
    (top / PLAN).parent.mkdir(parents=True, exist_ok=True)
    (top / PLAN).write_text(GOOD.replace("effort: low\n## B3", "effort: medium\n## B3"), encoding="utf-8")
    got = reply(write("a.py"))
    bad += ["a bad effort was not named"] * (not got or "B2 effort" not in str(got))
    (top / PLAN).write_text(GOOD, encoding="utf-8")
    bad += ["a whole plan did not free the work"] * (reply(write("a.py")) is not None)
    bad += ["the split stayed open"] * bool(kit.load(top, STATE))
    reply(ev("UserPromptSubmit", prompt="flow: tiny ask"))
    bad += ["`flow:` did not open a split"] * (not kit.load(top, STATE))
    reply(ev("UserPromptSubmit", prompt="noflow " + long))
    bad += ["`noflow` did not close the split"] * bool(kit.load(top, STATE))
    kit.save(top, STATE, {"open": time.time() - STALE - 5, "ask": "x"})
    bad += ["a stale split still refused"] * (reply(write("a.py")) is not None)
    bad += ["a machine notice opened a split"] * (reply(ev("UserPromptSubmit", prompt="<task-notification>" + long + "</task-notification>")) is not None)
    bad += [f"plan faults: {f}" for f in faults(GOOD)]
    bad += ["two blocks passed"] * (not faults(GOOD.split("## B3")[0]))
    bad += ["missing check passed"] * (not any("B1 has no `check:`" in f for f in faults(GOOD.replace("check: test -s shape.md\n", ""))))
    return kit.report("FLOW SPLIT", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(check(sys.argv[2:])) if sys.argv[1:2] == ["--check"] else kit.run(reply)
