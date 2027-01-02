"""flow.split: Big asks are split into 3-7 one-subject blocks in .flow/plan.md before any work, then worked one burst each.

    UserPromptSubmit, PreToolUse hook:  python -S -B .claude/hooks/flow_split.py --hook
    python flow_split.py --check [PLAN]          says whether a plan is well formed, block by block
    python flow_split.py --brief [next|N]        one block's brief: all a burst is given (`ALL DONE` when none is left)
    python flow_split.py --done N [TEXT]         keeps block N's hand-back (TEXT, or stdin) in .flow/relay/B<N>.md
    python flow_split.py --status                each block, done or not, and which is next
    python flow_split.py --angle N|now TEXT      keeps the dream burst's one sentence; block N's brief says build exactly it
    python flow_split.py --judge N|now           the judge's brief: the block's out and check, nothing of how it was made
    python flow_split.py --fail N|now TEXT       the judge sent block N back; its next brief carries why (3 fails: STUCK)
    python flow_split.py --learn                 keeps this run's shape (fails, seconds, effort) in <git>/ghm-flow/lessons.jsonl
    python flow_split.py --lessons               every kept run, summed: what the evolve block changes the split by
    python flow_split.py --selftest

The flow protocol's front door (Max, 2026-12-11: "break down tasks, Claude will think and feel about one thing ...
in one burst, and then a hook will be in charge of making sure the other burst is coordinated"). The flow-blocks
runner (loadout/skills/flow/flow-blocks/flow.py) does the running: its `bursts` flow is split, then for each block
inspire, burst, more-blocks. This file owns the plan: the gate that asks for it, its one reader, and the brief.

  UserPromptSubmit  a person's prompt that lists tasks (LIST_ITEMS list lines or more that each begin with a verb of
                    work and hold ITEM_WORDS words or more, in a prompt of LIST_WORDS words or more; pasted code
                    blocks not read), or that starts with `flow:`, opens a split: the session is told to
                    write .flow/plan.md (the shape below) and nothing else, then run the bursts flow. Length alone
                    opens none: until 2026-12-24 a long bug report with one fix, three typos in a list and a pasted
                    log each had to be planned first. A prompt that
                    starts with `noflow` closes an open split and is never split. Any other prompt, and every
                    machine-delivered one: silent.
  SubagentStop      a helper started with a burst brief (`FLOW BURST B`) that ends without its HAND-BACK lines, or
                    one started with a judge brief (`FLOW JUDGE B`) that ends without `VERDICT:`, is sent back once.
                    Every other helper: silent.
  PreToolUse        while a split is open: a tool call that writes a file other than .flow/plan.md (Edit, Write,
                    NotebookEdit, a writing shell command), or starts helpers (Agent, Task, Workflow), is refused
                    with what is still missing from the plan. Reading and searching stay free: a good split looks
                    first. A plan that is well formed and newer than the ask closes the split, and the call goes on;
                    so does a plan that says `ONE TASK: <why>`, for an ask that is not several after all.
                    An open split older than STALE seconds is dropped. No split open: silent.

The plan (what the bursts flow's blocks read, through blocks() here):

    # Flow: <the ask in one line>
    ## B1 <one subject>
    out: <the one thing this block makes>
    check: <the command, or the thing anyone can see, that proves it done>
    effort: high | low

A brief holds four things and nothing else: the ask, the map (subjects only, this block marked), the block whole,
and what the block before it handed back (at most RELAY_CHARS characters). A long session works worst in its
middle (Liu et al., "Lost in the Middle"); a helper started with only its brief starts clean.
State: <git folder>/ghm-flow/split.json (never tracked). .flow/ is flow.py's run folder, ignored by its own
.gitignore (`*`), written here too when missing. Standard library only; no model is called. Cost: one hook run per
prompt and per tool call; it speaks only when a split opens (~900 bytes) or a write is refused. Measured: not measured.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
kept, sys.dont_write_bytecode = sys.dont_write_bytecode, False     # hookkit is long: compiled once, not at every event
import hookkit as kit  # noqa: E402
sys.dont_write_bytecode = kept

FOLDER = Path(".flow")
PLAN = FOLDER / "plan.md"
RELAY = FOLDER / "relay"
RELAY_CHARS = 1500
STATE = "ghm-flow/split.json"
LIST_ITEMS, ITEM_WORDS, LIST_WORDS = 3, 8, 40
FEWEST, MOST = 3, 7
STALE = 3 * 3600
HELPERS = {"Agent", "Task", "Workflow"}
FIELDS = ("out", "check", "effort")
ITEM = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+(.+)$", re.M)
WORK = re.compile(r"(?:please |then |also |and )?(?:add|allow|automate|build|change|clean|convert|create|design|develop|document|draft|"
                  r"extend|extract|fix|generate|give|implement|improve|integrate|introduce|let|make|merge|migrate|move|optimi[sz]e|port|"
                  r"prepare|publish|redesign|refactor|remove|rename|replace|research|rework|rewrite|set up|ship|show|speed|split|store|"
                  r"support|switch|teach|test|turn|update|upgrade|wire|write)\b", re.I)
# "Build these four parts:" and then a list of named parts: the make-verb is said once, above the items
LEAD = re.compile(r"\b(?:add|build|create|implement|make|ship|write)\b[^.?!\n]{0,40}\b(?:these|the following)\b[^\n]*:[ \t]*\n"
                  r"(?=[ \t]*(?:\d+[.)]|[-*•])\s)", re.I)
FENCE = re.compile(r"```.*?(?:```|\Z)", re.S)
ONE_TASK = re.compile(r"^\s*ONE TASK:\s*\S", re.M)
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
Order them so each block's out feeds the next, and no out forbids what an earlier one uses. A check is something
that can fail, run by an outside judge who may write nothing: plain commands on files the repo has (a test file, a
script, the tool on its own README), no file to make first, no quoted code like `python -c "..."`. effort: high for the blocks
where taste or deep thought decides the result, low for mechanical ones.
If it is really one task, write only the line `ONE TASK: <why>` there and work as usual.
When the plan is written, say the blocks to the owner in one line each, then work them one burst each: the
`bursts` flow of the flow-blocks skill (`flow.py run bursts --goal "<the ask>"`). No flow-blocks skill here: work
B1, then B2, ..., one subject at a time.
`noflow` at the start of a message skips this."""

RULES = """How to work this burst:
- This block only. The others are someone else's burst; the map is there so you know where yours sits.
- Hold this one subject whole. Look at it from every side before you make it, and make it all the way through.
- Make the block's out. Run its check: it must pass, and if it cannot pass, say exactly why. Run each command alone:
  no pipe, `&&`, `;`, redirect or quoted `python -c` (unattended, such a command waits for an approval nobody gives).
- End your reply with the hand-back, these five lines (a burst that ends without them is sent back once):
  HAND-BACK:
  made: <paths, or what changed>
  check: <the command and what it said>
  surprised: <what you did not expect>
  next: <what the next block should push on>"""

JUDGE = """FLOW JUDGE B{n} of {total}: {subject}

You did not make this, and you are not told how it was made. Judge only what is there.
The block was asked for:
  out: {out}
  check: {check}

Read only: change no file. Look at the out. Run the check if it is a command (read-only commands only), each command
alone: no pipe, `&&`, `;` or redirect (unattended, a compound command waits for an approval nobody gives); count
or compare from its output yourself. A check that asks for a file made first: make none; run it on a file already
in the repo. Quoted code (`python -c "..."`) cannot be approved unattended: run a script or test file instead. Then ask:
does the out exist, does the check pass, and would the owner call this block done?
End your reply with one line:  VERDICT: PASS  or  VERDICT: FAIL: <what is missing, in one line>"""

MAX_FAILS = 3          # a block is tried at most three times (two retries), then it goes to the owner
HAND = re.compile(r"^\s*HAND-BACK:\s*$", re.M)
VERDICT = re.compile(r"^\s*VERDICT:\s*(PASS|FAIL)\b", re.M)
LESSONS = "ghm-flow/lessons.jsonl"


def words(text: str) -> int:
    return len(text.split())


def big(text: str) -> bool:
    """Several tasks, as the owner listed them; not a long story about one."""
    text = FENCE.sub(" ", text)
    led = LEAD.search(text)
    tasks = [item.group(1) for item in ITEM.finditer(text)
             if words(item.group(1)) >= ITEM_WORDS and (WORK.match(item.group(1)) or led and item.start() >= led.start())]
    return len(tasks) >= LIST_ITEMS and words(text) >= LIST_WORDS


def plan_ask(text: str) -> str:
    """The plan's `# Flow: <the ask>`, "" when it has none."""
    found = re.search(r"^#\s+Flow:\s*(.*\S)", text, re.M)
    return found.group(1) if found else ""


def blocks(text: str) -> list:
    """Every `## B<n> <subject>` of a plan, in order: {n, subject, out, check, effort} (a field it lacks is "")."""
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
        text = path.read_text(encoding="utf-8")
        return [] if ONE_TASK.search(text) and not blocks(text) else faults(text)
    except OSError:
        return [f"no {PLAN.as_posix()} yet"]


def is_plan(top: Path, target: str) -> bool:
    path = Path(target)
    path = path if path.is_absolute() else top / path
    try:
        return path.resolve() == (top / PLAN).resolve()
    except OSError:
        return False


def ignored(top: Path) -> None:
    """.flow/ ignored by its own .gitignore, as flow.py makes it: never a line in a tracked file or in info/exclude."""
    keep = top / FOLDER / ".gitignore"
    if not keep.is_file():
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_text("*\n", encoding="utf-8")


def started_with(ev: dict) -> str:
    """What a helper was started with: the first user row of its own transcript (helpers' rows are side-chain rows,
    so hookkit's person_row() skips them). "" when it cannot be read."""
    for row in kit.transcript({"transcript_path": ev.get("agent_transcript_path")}):
        said = (row.get("message") or {}).get("content") if row.get("type") == "user" else None
        if isinstance(said, list):
            said = " ".join(str(p.get("text") or "") for p in said if isinstance(p, dict))
        if said:
            return str(said)
    return ""


def helper_end(ev: dict) -> dict | None:
    """SubagentStop: a flow burst ends with its hand-back, a flow judge with its verdict; sent back once if not."""
    if ev.get("stop_hook_active"):
        return None
    began = started_with(ev).lstrip()
    said = str(ev.get("last_assistant_message") or "")
    if began.startswith("FLOW BURST B") and not (HAND.search(said) and re.search(r"^\s*next:", said, re.M)):
        return kit.block("[flow.split] A flow burst ends with its hand-back: a line `HAND-BACK:`, then made:, check:, "
                         "surprised:, next:. Add it now; the next burst gets only that.")
    if began.startswith("FLOW JUDGE B") and not VERDICT.search(said):
        return kit.block("[flow.split] A flow judge ends with one line: `VERDICT: PASS` or `VERDICT: FAIL: <why>`.")
    return None


def reply(ev: dict) -> dict | None:
    top, name = kit.root(ev), ev.get("hook_event_name")
    if name == "SubagentStop":
        return helper_end(ev)
    if name == "UserPromptSubmit":
        text = kit.prompt(ev).strip()
        if not text:
            return None
        if text.lower().startswith("noflow"):
            kit.save(top, STATE, {})
            return None
        if not (text.lower().startswith("flow:") or big(text)):
            return None
        ignored(top)
        kit.save(top, STATE, {"open": time.time(), "ask": " ".join(text.split())[:300]})
        return kit.context("UserPromptSubmit", ASK.format(plan=(top / PLAN).as_posix(), fewest=FEWEST, most=MOST))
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
        kit.save(top, STATE, {})                 # the split is done: the bursts may start
        return None
    where = (top / PLAN).as_posix()               # the full path: a session in a subfolder or worktree writes it there
    astray = [Path(str(t)).as_posix() for t in targets if Path(str(t)).as_posix().endswith(PLAN.as_posix())]
    note = f" A plan at {astray[0]} does not count: only {where} is read." if astray else ""
    return kit.deny("[flow.split] Split first: write " + where + " before any other work. Still missing: "
                    + "; ".join(missing[:6]) + "." + note + " (`noflow` from the owner skips this.)")


# --- The bursts: what one block's helper is given, and what it handed back ---------------------------------------

def plan(top: Path) -> tuple:
    """(ask, blocks), or SystemExit naming what is wrong with the plan."""
    try:
        text = (top / PLAN).read_text(encoding="utf-8")
    except OSError:
        raise SystemExit(f"NO PLAN: {PLAN.as_posix()} is missing. Split the ask first (the `split` block).")
    bad = faults(text)
    if bad:
        raise SystemExit(f"PLAN NOT WHOLE: {'; '.join(bad)}")
    return plan_ask(text), blocks(text)


def handed(top: Path, n: int) -> Path:
    return top / RELAY / f"B{n}.md"


def one(found: list, n: int) -> dict:
    block = next((b for b in found if b["n"] == n), None)
    if block is None:
        raise SystemExit(f"NO BLOCK B{n}: the plan has B1-B{len(found)}.")
    return block


def brief(top: Path, n: int) -> str:
    ask, found = plan(top)
    block = one(found, n)
    rows = [f"  B{b['n']} {b['subject']}" + ("   <- THIS BURST" if b["n"] == n else "   (done)" if handed(top, b["n"]).is_file() else "")
            for b in found]
    lines = [f"FLOW BURST B{n} of {len(found)}: {block['subject']}", "", f"The ask: {ask}", "", "The map:", *rows, "",
             "Your block:", f"  out: {block['out']}", f"  check: {block['check']}", f"  effort: {block['effort']}", ""]
    if n > 1:
        try:
            left = handed(top, n - 1).read_text(encoding="utf-8").strip()
        except OSError:
            left = f"(nothing: B{n - 1} has no hand-back in {RELAY.as_posix()}/)"
        lines += [f"What B{n - 1} handed you:", *("  " + x for x in cut(left).splitlines()), ""]
    angle = side(top, n, "angle")
    if angle:
        lines += ["The angle (from this block's dream burst; build exactly this):", *("  " + x for x in cut(angle).splitlines()), ""]
    judged = side(top, n, "judge")
    if judged:
        lines += [f"The judge sent this block back ({fails(top, n)} of {MAX_FAILS - 1} retries used). Fix what it names:",
                  *("  " + x for x in cut(judged).splitlines()), ""]
    stamp = top / RELAY / f"B{n}.start"
    if not stamp.is_file():
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(str(time.time()), encoding="utf-8")
    return "\n".join(lines + [RULES])


def cut(text: str) -> str:
    return text if len(text) <= RELAY_CHARS else text[:RELAY_CHARS].rstrip() + f" ... (cut at {RELAY_CHARS} characters)"


def side(top: Path, n: int, kind: str) -> str:
    """A block's side note: its dream's angle ("angle") or every judge refusal so far ("judge"); "" when none."""
    try:
        return (top / RELAY / f"B{n}.{kind}.md").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def fails(top: Path, n: int) -> int:
    return len(re.findall(r"^- FAIL", side(top, n, "judge"), re.M))


def stuck(top: Path, found: list) -> dict | None:
    return next((b for b in found if not handed(top, b["n"]).is_file() and fails(top, b["n"]) >= MAX_FAILS), None)


def next_brief(top: Path) -> str:
    _, found = plan(top)
    held = stuck(top, found)
    if held:
        return (f"STUCK: B{held['n']} {held['subject']} failed its judge {MAX_FAILS} times. Take it to the owner, with "
                f"what the judge said:\n{side(top, held['n'], 'judge')}")
    todo = [b for b in found if not handed(top, b["n"]).is_file()]
    return brief(top, todo[0]["n"]) if todo else f"ALL DONE: every block of {PLAN.as_posix()} has a hand-back in {RELAY.as_posix()}/."


def current(top: Path) -> int:
    """The block the bursts are on: the first with no hand-back. SystemExit when all are done."""
    _, found = plan(top)
    todo = [b for b in found if not handed(top, b["n"]).is_file()]
    if not todo:
        raise SystemExit("ALL DONE: no block is open.")
    return todo[0]["n"]


def angle(top: Path, n: int, text: str) -> str:
    one(plan(top)[1], n)
    if not text.strip():
        raise SystemExit(f"NOTHING TO KEEP: give B{n}'s angle, one sentence on what would make it great.")
    path = top / RELAY / f"B{n}.angle.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(" ".join(text.split()) + "\n", encoding="utf-8")
    return f"KEPT the angle for B{n}: the burst is told to build exactly it."


def judge_brief(top: Path, n: int) -> str:
    _, found = plan(top)
    b = one(found, n)
    return JUDGE.format(n=n, total=len(found), subject=b["subject"], out=b["out"], check=b["check"])


def fail(top: Path, n: int, text: str) -> str:
    one(plan(top)[1], n)
    path = top / RELAY / f"B{n}.judge.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write(f"- FAIL {time.strftime('%Y-%m-%d %H:%M')}: {' '.join(text.split()) or '(no reason given)'}\n")
    left = MAX_FAILS - fails(top, n)
    return (f"B{n} sent back ({fails(top, n)} fail(s)). " +
            (f"{left} more tr{'y' if left == 1 else 'ies'}: the next brief carries the judge's words." if left > 0 else
             "No tries left: STUCK, take it to the owner."))


def learn(top: Path) -> str:
    """Keep this run's shape in the git folder (survives every run, never tracked): what the next split learns from."""
    ask, found = plan(top)
    rows = []
    for b in found:
        try:
            began = float((top / RELAY / f"B{b['n']}.start").read_text(encoding="utf-8"))
            took = round(handed(top, b["n"]).stat().st_mtime - began)
        except (OSError, ValueError):
            took = None
        rows.append({"n": b["n"], "subject": b["subject"], "effort": b["effort"].lower(), "fails": fails(top, b["n"]),
                     "done": handed(top, b["n"]).is_file(), "seconds": took, "angle": bool(side(top, b["n"], "angle"))})
    line = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "ask": ask[:200], "blocks": rows}
    path = kit.home(top) / LESSONS
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write(json.dumps(line) + "\n")
    return f"LEARNED: run kept ({len(rows)} blocks, {sum(r['fails'] for r in rows)} judge fails) in {LESSONS}."


def lessons(top: Path) -> str:
    """Every kept run, summed: what the evolve block reads to change how asks are split."""
    try:
        runs = [json.loads(x) for x in (kit.home(top) / LESSONS).read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        runs = []
    if not runs:
        return "LESSONS: no run kept yet (`--learn` at the end of each bursts run keeps one)."
    every = [b for r in runs for b in r.get("blocks", [])]
    by = {e: [b for b in every if b.get("effort") == e] for e in ("high", "low")}
    rate = lambda xs: f"{sum(1 for b in xs if b.get('fails')) * 100 // len(xs)}%" if xs else "-"  # noqa: E731
    slow = sorted((b for b in every if b.get("seconds")), key=lambda b: -b["seconds"])[:3]
    out = [f"LESSONS: {len(runs)} run(s), {len(every)} blocks, {sum(len(r['blocks']) for r in runs) / len(runs):.1f} blocks a run.",
           f"  sent back by the judge at least once: {rate(every)} of blocks (high effort {rate(by['high'])}, low {rate(by['low'])})",
           f"  never finished: {sum(1 for b in every if not b.get('done'))}; built from a dream angle: {sum(1 for b in every if b.get('angle'))}",
           *(f"  slow: {b['subject']} ({b['seconds']} s, effort {b.get('effort')})" for b in slow)]
    if len(runs) < 3:
        out.append("  TOO FEW runs to change the split rules (3 wanted). Keep running.")
    return "\n".join(out)


def record(top: Path, n: int, text: str) -> str:
    _, found = plan(top)
    block = one(found, n)
    if not text.strip():
        raise SystemExit(f"NOTHING TO KEEP: give B{n}'s hand-back as text or on stdin.")
    path = handed(top, n)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# B{n} {block['subject']}\n\n{text.strip()}\n", encoding="utf-8")
    rest = [b for b in found if not handed(top, b["n"]).is_file()]
    return f"KEPT {path.relative_to(top).as_posix()}. " + (f"Next: B{rest[0]['n']} {rest[0]['subject']}." if rest else "ALL DONE.")


def status(top: Path) -> str:
    ask, found = plan(top)
    todo = [b["n"] for b in found if not handed(top, b["n"]).is_file()]
    rows = [f"  B{b['n']} {'done' if b['n'] not in todo else 'next' if b['n'] == todo[0] else 'todo'}  {b['subject']}"
            for b in found]
    return "\n".join([f"Flow: {ask}", *rows, f"{len(found) - len(todo)} of {len(found)} done."])


def command(argv: list) -> int:
    """--check, --brief, --done, --status: run from the repo the plan is in."""
    top = kit.root({"cwd": os.getcwd()})
    verb, rest = argv[0], argv[1:]
    try:
        if verb == "--check":
            path = Path(rest[0]) if rest else top / PLAN
            try:
                bad = faults(path.read_text(encoding="utf-8"))
            except OSError:
                bad = [f"cannot read {path}"]
            return kit.report(f"PLAN {path}", bad)
        if verb in ("--status", "--learn", "--lessons"):
            print({"--status": status, "--learn": learn, "--lessons": lessons}[verb](top))
        elif verb == "--brief" and (not rest or rest[0] == "next"):
            print(next_brief(top))
        elif verb in ("--brief", "--done", "--angle", "--judge", "--fail") and rest and (
                rest[0].lstrip("Bb").isdigit() or rest[0] == "now"):
            n = current(top) if rest[0] == "now" else int(rest[0].lstrip("Bb"))
            text = " ".join(rest[1:])
            if verb in ("--done", "--angle") and not text:
                text = sys.stdin.read()
            print({"--brief": lambda: brief(top, n), "--done": lambda: record(top, n, text),
                   "--angle": lambda: angle(top, n, text), "--judge": lambda: judge_brief(top, n),
                   "--fail": lambda: fail(top, n, text)}[verb]())
        else:
            print(__doc__.split("\n\n")[1])
            return 2
    except SystemExit as stop:
        print(stop.code)
        return 1
    return 0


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
    long = ("Three things for the store, in this order please, since the release is on Friday:\n"
            "1. Add an archive command that moves old months into one zip file\n"
            "2. Write a report page that shows how many messages each month holds\n"
            "- Replace the hand-made date code with the standard library's own functions\n")
    report = "When I run search() on a month with no file it dies. " * 20 + "Please fix that one thing."
    log = "\n".join(f"- step {n} of the build ran and wrote its nine files to the folder out" for n in range(30)) + "\nwhy does this fail?"
    pasted = "why does this fail?\n```\n" + "\n".join(f"- Update {n} of the package list was fetched from the mirror again" for n in range(9)) + "\n```"
    typos = ("Fix these three, they are all spelling mistakes that a reader of the docs told me about last week, nothing else please:\n- recieve in README.md\n"
             "- fix seperate in store.py\n- change adress to address in docs/notes.md, twice there\nand then run the tests so we know all is fine")
    bad = ["spoke on a plain prompt"] * (reply(ev("UserPromptSubmit", prompt="fix the typo in README")) is not None)
    bad += ["refused with no split open"] * (reply(write("a.py")) is not None)
    bad += ["a short list opened a split"] * (reply(ev("UserPromptSubmit", prompt="1. a\n2. b\n3. c")) is not None)
    named = ("Please build these four parts for the shop, each one matters to the people who use it every single day:\n"
             "- dashboard: shows every open order with its state and owner\n- webhooks: send events to the customer server on each change\n"
             "- exports: a file of all orders for the accounting team each month\n- search: orders by number, name, date or the item bought")
    seen = ("The build broke again last night and I need you to look. These are the things that I saw in the output:\n"
            "- compiler: complains that the header of the parser is missing\n- linker: cannot find the symbol for the new reader\n"
            "- tests: three of them time out after a minute and a half\n- docs: the page for the install step renders empty")
    bad += ["a list of named parts to build did not open a split"] * (not big(named))
    bad += ["a list of things seen opened a split"] * big(seen)
    for name, text in (("a long report of one bug", report), ("a pasted log", log), ("a log in a code block", pasted), ("a list of typos", typos)):
        bad += [f"{name} opened a split"] * (reply(ev("UserPromptSubmit", prompt=text)) is not None)
        kit.save(top, STATE, {})
    said = reply(ev("UserPromptSubmit", prompt=long))
    bad += ["a list of three tasks did not ask for the plan"] * (not said or "SPLIT FIRST" not in str(said))
    bad += ["the ask does not hand on to the bursts flow"] * ("run bursts" not in str(said))
    bad += [".flow/ not ignored by git"] * (not kit.git(top, "check-ignore", ".flow/plan.md").strip())
    bad += ["a folder named flow elsewhere was hidden from git"] * bool(kit.git(top, "check-ignore", "kits/flow/x.py").strip())
    bad += ["a read was refused"] * (reply(ev("PreToolUse", tool_name="Read", tool_input={"file_path": "x"})) is not None)
    bad += ["a grep was refused"] * (reply(ev("PreToolUse", tool_name="Bash", tool_input={"command": "grep -rn x ."})) is not None)
    bad += ["writing the plan was refused"] * (reply(write(PLAN)) is not None)
    got = reply(write("a.py"))
    bad += ["a work write was let through"] * (not got or "no .flow/plan.md" not in str(got))
    bad += ["a shell write was let through"] * (reply(ev("PreToolUse", tool_name="Bash", tool_input={"command": "echo x > a.py"})) is None)
    bad += ["a helper was let through"] * (reply(ev("PreToolUse", tool_name="Agent", tool_input={"prompt": "go"})) is None)
    got = ((reply(write("sub/.flow/plan.md")) or {}).get("hookSpecificOutput") or {}).get("permissionDecisionReason", "")
    # live run 2026-12-13: a plan in a subfolder was refused with no where. Its shape, not one spelling of the path:
    # Windows names a temp folder long or short (RUNNER~1) and git says long (Windows CI, 2026-12-13); a temp
    # folder's name may hold a space (the bench's "tmp dir ")
    told = re.search(r"write (.+?)/\.flow/plan\.md before .* A plan at (.+?) does not count: only \1/\.flow/plan\.md is read", got)
    bad += ["the split is not told a judge runs the check writing nothing"] * ("may write nothing" not in ASK)
    bad += ["a burst is not told to run one plain command at a time"] * ("no pipe" not in RULES)   # live run 2026-12-13
    bad += ["the judge is not told how to check without making a file"] * ("make none" not in JUDGE)   # live run 2026-12-13
    bad += ["the judge is not told to run one plain command at a time"] * ("no pipe" not in JUDGE)   # live run 2026-12-13
    bad += ["a misplaced plan was not told where the plan goes"] * (not told or "\\" in got
                                                                     or not told.group(2).endswith("sub/.flow/plan.md"))
    (top / PLAN).write_text(GOOD.replace("effort: low\n## B3", "effort: medium\n## B3"), encoding="utf-8")
    got = reply(write("a.py"))
    bad += ["a bad effort was not named"] * (not got or "B2 effort" not in str(got))
    (top / PLAN).write_text(GOOD, encoding="utf-8")
    bad += ["a whole plan did not free the work"] * (reply(write("a.py")) is not None)
    bad += ["the split stayed open"] * bool(kit.load(top, STATE))
    reply(ev("UserPromptSubmit", prompt=long))
    (top / PLAN).write_text("ONE TASK: one change in store.py covers all three\n", encoding="utf-8")
    bad += ["`ONE TASK:` did not free the work"] * (reply(write("a.py")) is not None or bool(kit.load(top, STATE)))
    bad += ["a one-task note passed as a plan to burst from"] * (not faults("ONE TASK: x\n"))
    (top / PLAN).write_text(GOOD, encoding="utf-8")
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
    # the bursts: brief, hand-back, status
    first = next_brief(top)
    bad += ["next is not B1"] * (not first.startswith("FLOW BURST B1 of 3: Shape"))
    bad += ["B1 brief has a hand-back"] * ("handed you" in first)
    bad += ["the brief lacks the ask, map, block or rules"] * (not all(x in first for x in (
        "The ask: make the thing", "B2 Build", "<- THIS BURST", "check: test -s shape.md", "This block only")))
    said = record(top, 1, "made shape.md; check passed; push on the edge cases")
    bad += ["done did not name the next block"] * ("Next: B2 Build" not in said)
    second = next_brief(top)
    bad += ["next did not move to B2"] * (not second.startswith("FLOW BURST B2 of 3: Build"))
    bad += ["B2 brief lacks B1's hand-back"] * ("What B1 handed you:" not in second or "edge cases" not in second)
    bad += ["B1 not marked done in the map"] * ("B1 Shape   (done)" not in second)
    bad += ["B2 brief carries B3's details"] * ("python bench.py thing" in second)
    record(top, 2, "x" * (RELAY_CHARS * 2))
    bad += ["a long hand-back was not cut"] * (f"cut at {RELAY_CHARS}" not in brief(top, 3))
    record(top, 3, "proved")
    bad += ["all done not said"] * (not next_brief(top).startswith("ALL DONE"))
    bad += ["status wrong"] * ("3 of 3 done." not in status(top))
    for wrong in (lambda: brief(top, 9), lambda: record(top, 2, "  ")):
        try:
            wrong()
            bad.append("a wrong block or an empty hand-back was not refused")
        except SystemExit:
            pass
    # the dream's angle, the judge, the retries, the lessons
    for name in ("B2.md", "B3.md"):
        (top / RELAY / name).unlink()
    angle(top, 2, "make it read like a sentence")
    bad += ["the angle is not in the brief"] * ("build exactly this" not in brief(top, 2) or "like a sentence" not in brief(top, 2))
    bad += ["the angle leaked into B3"] * ("like a sentence" in brief(top, 3))
    jb = judge_brief(top, 2)
    bad += ["the judge brief is wrong"] * (not jb.startswith("FLOW JUDGE B2 of 3: Build") or "VERDICT: PASS" not in jb
                                           or "handed you" in jb or "like a sentence" in jb)
    fail(top, 2, "thing.py missing")
    again = brief(top, 2)
    bad += ["the retry brief lacks the judge's words"] * ("thing.py missing" not in again or "1 of 2 retries" not in again)
    fail(top, 2, "still missing")
    said = fail(top, 2, "gave up")
    bad += ["the third fail did not say STUCK"] * ("STUCK" not in said)
    bad += ["next did not stop at a stuck block"] * (not next_brief(top).startswith("STUCK: B2 Build"))
    record(top, 2, "fixed by the owner")
    bad += ["a finished block still held the flow"] * (not next_brief(top).startswith("FLOW BURST B3"))
    bad += ["`now` did not find the open block"] * (current(top) != 3)
    record(top, 3, "proved")
    learn(top)
    learned = lessons(top)
    bad += ["lessons did not sum the run"] * ("1 run(s), 3 blocks" not in learned or "TOO FEW" not in learned
                                               or "high effort 0%, low 50%" not in learned)
    # the helpers' ends: a burst's hand-back, a judge's verdict
    tx = top / "helper.jsonl"
    tx.write_text(json.dumps({"type": "user", "message": {"content": "FLOW BURST B1 of 3: Shape\n..."}}) + "\n",
                  encoding="utf-8")
    end = lambda said, **kw: reply(ev("SubagentStop", agent_transcript_path=str(tx), last_assistant_message=said, **kw))  # noqa: E731
    bad += ["a burst with no hand-back was let end"] * (end("done, all good") is None)
    bad += ["a burst with its hand-back was sent back"] * (end("x\nHAND-BACK:\nmade: a\ncheck: ok\nsurprised: b\nnext: c") is not None)
    bad += ["a burst was sent back twice"] * (end("done", stop_hook_active=True) is not None)
    tx.write_text(json.dumps({"type": "user", "message": {"content": [{"type": "text", "text": "FLOW JUDGE B2 of 3"}]}}) + "\n",
                  encoding="utf-8")
    bad += ["a judge with no verdict was let end"] * (end("looks fine") is None)
    bad += ["a judge with a verdict was sent back"] * (end("ok\nVERDICT: FAIL: no test") is not None)
    tx.write_text(json.dumps({"type": "user", "message": {"content": "find the bug"}}) + "\n", encoding="utf-8")
    bad += ["an ordinary helper was sent back"] * (end("done") is not None)
    (top / PLAN).unlink()
    try:
        plan(top)
        bad.append("no plan was not refused")
    except SystemExit as no:
        bad += ["no plan: wrong words"] * ("NO PLAN" not in str(no))
    return kit.report("FLOW SPLIT", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] and sys.argv[1] in ("--check", "--brief", "--done", "--status", "--angle", "--judge", "--fail",
                                         "--learn", "--lessons"):
        sys.exit(command(sys.argv[1:]))
    kit.run(reply)
