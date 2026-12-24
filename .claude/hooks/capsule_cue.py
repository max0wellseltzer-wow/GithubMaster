"""Cue capsules: "when X comes up, remember Y" is kept by code and said at the moment X comes up, and never before.

    a prompt     capsule: when <cue> <reminder>             stored for this clone, confirmed
    a command    python .claude/hooks/capsule_cue.py add <cue> "<reminder>" [--once] [--days N] [--share]
                 python .claude/hooks/capsule_cue.py list | drop ID
                 python .claude/hooks/memory.py add <type> "<title>" --when <cue>     a memory note, said then (as --share)
    the hook     python -S -B .claude/hooks/capsule_cue.py --hook      (PreToolUse, PostToolUse, PostToolUseFailure,
                                                                        UserPromptSubmit)
    python capsule_cue.py --selftest

A cue is one of
    file:GLOB     a Read, Edit or Write of a path that matches (src/pay/*.py, *.sql, conftest.py)
    cmd:REGEX     a shell command that matches              (written without spaces: \\s for one)
    fail:REGEX    the output of a shell command that failed, or printed an error line
    prompt:REGEX  the person's own words
The model reads `[cue o1, set 2026-12-24] <reminder>` beside that very call, once a session. A capsule ends after
DAYS (30, or --days), after one showing with --once, or with drop. Kept in the clone's git folder
(capsule-cue.json); --share writes it to config/cues.txt instead, a tracked file every clone reads, cloud ones too
(`<cue> | <reminder>` a line; edit it by hand to end one).

Why: a reminder that matters at one moment is either read at every start, where it is rent on every turn, or in a
note nobody opens at that moment. Prospective memory in people works the same way: a cue that is part of the work
brings the intention back with nothing to monitor (McDaniel and Einstein, 2000). Deck's `intentions` brace, rebuilt on
hookkit 2026-12-24 (workshop/research/2026-12-24_deck-ideas/). capsule.date is the same for a day; memory.graph shows a
file's memory notes, whatever they say; this says one line somebody asked for, on commands, failures and prompts too.
Cost: 0 tokens until a cue comes up; one python -S run per matched tool call. Never refuses, never rewrites a call.
Not caught: a file touched by a shell command under another cue than cmd:. Standard library only.
"""

from __future__ import annotations

import fnmatch
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, TOLD, SHARED = "capsule-cue.json", "capsule-cue-told.json", "config/cues.txt"
DAYS, TEXT, MOST, SESSIONS = 30, 400, 100, 20
ASK = re.compile(r"^capsule:\s*when\s+(\S+)\s+(\S.*)$", re.S | re.I)
KINDS = ("file", "cmd", "fail", "prompt")
FILES = ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit")
ERROR = re.compile(r"^\s*(?:Traceback|\w*Error\b|error\b|fatal:|FAILED|E\s{3})|\b[1-9]\d* (?:failed|errors?)\b", re.M | re.I)


def wrong(cue: str) -> str:
    """Why `cue` cannot be one, "" when it can."""
    kind, _, pattern = cue.partition(":")
    if kind not in KINDS or not pattern:
        return f"a cue is one of {', '.join(k + ':...' for k in KINDS)}, not {cue!r}"
    try:
        re.compile(fnmatch.translate(pattern) if kind == "file" else pattern)
    except re.error as error:
        return f"{cue!r} is not a pattern: {error}"
    return ""


def capsules(top) -> list:
    """The live ones: this clone's, then the shared file's (their id is s1, s2... by line)."""
    now = time.time()
    mine = [c for c in kit.load(top, STATE).get("items", []) if isinstance(c, dict) and c.get("until", 0) > now]
    try:
        lines = (Path(top) / SHARED).read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    for n, line in enumerate(lines, 1):
        cue, bar, text = (part.strip() for part in line.partition(" | "))
        if bar and not line.lstrip().startswith("#") and text and not wrong(cue):
            mine.append({"id": f"s{n}", "cue": cue, "text": text[:TEXT], "made": "", "shared": True})
    return mine


def add(top, cue: str, text: str, days: float = DAYS, once: bool = False) -> dict:
    items = [c for c in capsules(top) if not c.get("shared")]
    top_id = max((int(c["id"][1:]) for c in items), default=0)
    item = {"id": f"o{top_id + 1}", "cue": cue, "text": " ".join(text.split())[:TEXT], "once": once,
            "made": time.strftime("%Y-%m-%d"), "until": time.time() + days * 86400}
    kit.save(top, STATE, {"items": (items + [item])[-MOST:]})
    return item


def share(top, cue: str, text: str) -> None:
    """A line more in the file every clone reads."""
    path = Path(top) / SHARED
    path.parent.mkdir(exist_ok=True)
    old = path.read_text(encoding="utf-8") if path.is_file() else "# cue | reminder: said when the cue comes up (capsule.cue)\n"
    path.write_text(old + ("" if old.endswith("\n") else "\n") + f"{cue} | {' '.join(text.split())[:TEXT]}\n", encoding="utf-8", newline="\n")


def drop(top, ids: set) -> list:
    items = [c for c in capsules(top) if not c.get("shared")]
    gone = [c for c in items if c["id"] in ids]
    if gone:
        kit.save(top, STATE, {"items": [c for c in items if c not in gone]})
    return gone


def subject(ev: dict, top) -> dict:
    """kind -> what this event offers a cue of that kind."""
    name, tool, inp = ev.get("hook_event_name"), ev.get("tool_name"), ev.get("tool_input")
    inp = inp if isinstance(inp, dict) else {}
    if name == "UserPromptSubmit":
        return {"prompt": kit.asked(ev)}
    if name == "PreToolUse" and tool in FILES:
        path = str(inp.get("file_path") or inp.get("notebook_path") or "").replace("\\", "/")
        root = str(Path(top).resolve()).replace("\\", "/").rstrip("/") + "/"
        return {"file": path[len(root):] if path.startswith(root) else path}
    if name == "PreToolUse" and tool in kit.SHELL_TOOLS:
        return {"cmd": str(inp.get("command") or "")}
    if name in ("PostToolUse", "PostToolUseFailure") and tool in kit.SHELL_TOOLS:
        got = ev.get("tool_response")
        text = "\n".join(str(v) for v in got.values() if isinstance(v, str)) if isinstance(got, dict) else str(got or "")
        text = (text + "\n" + str(ev.get("error") or ""))[-20000:]
        return {"fail": text} if name == "PostToolUseFailure" or ERROR.search(text) else {}
    return {}


def hits(capsule: dict, offered: dict) -> bool:
    kind, _, pattern = capsule["cue"].partition(":")
    text = offered.get(kind)
    if not text:
        return False
    if kind == "file":
        return fnmatch.fnmatch(text, pattern) or fnmatch.fnmatch(text, "*/" + pattern)
    try:
        return re.search(pattern, text, re.I) is not None
    except re.error:
        return False


def reply(ev: dict) -> dict | None:
    top, name = kit.root(ev), str(ev.get("hook_event_name") or "")
    asked = ASK.match(kit.prompt(ev).strip()) if name == "UserPromptSubmit" else None
    if asked:
        why = wrong(asked.group(1))
        if why:
            return kit.context(name, f"[capsule.cue] nothing stored: {why}. Tell the person.")
        item = add(top, asked.group(1), asked.group(2))
        return kit.context(name, f"[capsule.cue] stored as {item['id']}: when {item['cue']}, say: {item['text']}")
    live = capsules(top)
    found = [c for c in live if hits(c, subject(ev, top))] if live else []
    if not found:
        return None
    who, told = f"{ev.get('session_id') or 'x'}|{ev.get('agent_id') or ''}", kit.load(top, TOLD)
    before = told.pop(who, [])
    new = [c for c in found if [c["id"], c["cue"]] not in before]
    if not new:
        return None
    told[who] = before + [[c["id"], c["cue"]] for c in new]
    kit.save(top, TOLD, dict(list(told.items())[-SESSIONS:]))
    drop(top, {c["id"] for c in new if c.get("once")})
    return kit.context(name, "\n".join(f"[cue {c['id']}{', set ' + c['made'] if c['made'] else ''}] {c['text']}" for c in new))


def cli(args: list) -> int:
    top = kit.root({})
    shared, once = "--share" in args, "--once" in args
    args = [a for a in args if a not in ("--share", "--once")]
    days = DAYS
    if "--days" in args[:-1]:
        at = args.index("--days")
        try:
            days = float(args[at + 1])
        except ValueError:
            days = 0
        del args[at:at + 2]
    if args[:1] == ["list"]:
        for c in capsules(top):
            print(f"{c['id']:>4}  {c['cue']}  {c['text']}" + ("  (once)" if c.get("once") else "") + ("  (config/cues.txt)" if c.get("shared") else ""))
        return 0
    if args[:1] == ["drop"] and len(args) > 1:
        gone = drop(top, set(args[1:]))
        print("\n".join(f"dropped {c['id']}: {c['text']}" for c in gone) or f"nothing dropped (a shared one is a line of {SHARED})")
        return 0 if gone else 1
    if args[:1] == ["add"] and len(args) >= 3 and days > 0:
        cue, text = args[1], " ".join(" ".join(args[2:]).split())
        why = wrong(cue) or ("" if text and kit.one_line(cue) else "a cue and a reminder are one line each")
        if why:
            print(f"REFUSED: {why}", file=sys.stderr)
            return 1
        if shared:
            share(top, cue, text)
            print(f"shared in {SHARED}: commit it")
        else:
            print(f"stored as {add(top, cue, text, days, once)['id']}")
        return 0
    print("usage: capsule_cue.py add file:GLOB|cmd:RE|fail:RE|prompt:RE \"<reminder>\" [--once] [--days N] [--share] | list | drop ID", file=sys.stderr)
    return 2


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    said = lambda out: ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")  # noqa: E731

    def tool(sid, name, event="PreToolUse", **more):
        inp = {k: v for k, v in more.items() if k in ("file_path", "command")}
        return said(reply({"hook_event_name": event, "cwd": str(top), "session_id": sid, "tool_name": name, "tool_input": inp,
                           **{k: v for k, v in more.items() if k not in inp}}))

    def ask(sid, text):
        return said(reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": sid, "prompt": text}))

    bad += ["spoke with no capsule"] * bool(tool("s0", "Edit", file_path=str(top / "src/pay/a.py")) or ask("s0", "hello"))
    bad += ["not stored from a prompt"] * ("stored as o1" not in ask("s1", "capsule: when file:src/pay/*.py run the slow tests"))
    bad += ["a cue that is none was stored"] * ("nothing stored" not in ask("s1", "capsule: when tuesday do x"))
    bad += ["a broken pattern was stored"] * ("nothing stored" not in ask("s1", "capsule: when cmd:( do x"))
    bad += ["a dated capsule was taken for a cue"] * bool(ask("s1", "capsule: 2099-01-01 call Ann"))
    for path in (top / "src/pay/a.py", "src/pay/a.py"):
        got = tool(f"f{path}", "Edit", file_path=str(path))
        bad += [f"silent on its file ({path}): {got!r}"] * (not got.startswith("[cue o1, set 2") or "slow tests" not in got)
    bad += ["spoke twice in one session"] * bool(tool(f"f{top / 'src/pay/a.py'}", "Read", file_path=str(top / "src/pay/b.py")))
    bad += ["spoke on another file"] * bool(tool("s2", "Edit", file_path=str(top / "src/view.py")))
    add(top, r"cmd:\balembic\s+upgrade\b", "take a dump first", once=True)
    add(top, "fail:ECONNREFUSED.*5432", "start the db container")
    add(top, "prompt:\\brelease\\b", "the changelog is written by hand")
    bad += ["silent on its command"] * ("dump first" not in tool("s3", "Bash", command="cd db && alembic upgrade head"))
    bad += ["a --once capsule was said to a second session"] * bool(tool("s4", "Bash", command="alembic upgrade head"))
    bad += ["silent on its failure"] * ("db container" not in tool("s3", "Bash", event="PostToolUseFailure", command="npm test", error="Error: connect ECONNREFUSED 127.0.0.1:5432"))
    bad += ["a failure cue spoke on a clean output"] * bool(tool("s5", "Bash", event="PostToolUse", command="grep x log", tool_response={"stdout": "saw ECONNREFUSED at 5432 once"}))
    bad += ["silent on an error printed by a command that passed"] * ("db container" not in tool("s6", "Bash", event="PostToolUse", command="x", tool_response={"stdout": "Error: ECONNREFUSED ::1:5432"}))
    bad += ["silent on its prompt"] * ("by hand" not in ask("s3", "please cut a release today"))
    bad += ["a machine notice cued a prompt capsule"] * bool(ask("s7", "<task-notification>release built</task-notification>"))
    bad += ["a subagent was not told what its lead had been"] * ("slow tests" not in tool("f" + str(top / "src/pay/a.py"), "Edit", file_path="src/pay/a.py", agent_id="h1"))
    (top / "config").mkdir()
    (top / SHARED).write_text("# file:x | not one\nfile:*.sql | ask before a DROP\nbroken line\n", encoding="utf-8")
    bad += ["a shared cue was not read"] * ("[cue s2] ask before a DROP" != tool("s8", "Write", file_path=str(top / "db/x.sql")))
    kit.save(top, STATE, {"items": [{"id": "o9", "cue": "file:*", "text": "old", "made": "2020-01-01", "until": 1}]})
    bad += ["an expired capsule was said"] * bool(tool("s9", "Read", file_path="z.txt"))
    kit.save(top, STATE, {"items": ["junk", 5]})
    bad += ["junk in the state raised"] * bool(tool("s10", "Read", file_path="z.txt"))
    add(top, "file:a", "x")
    bad += ["drop did not drop"] * (not drop(top, {"o1"}) or bool(drop(top, {"o1"})))
    return kit.report("CAPSULE CUE", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply) if sys.argv[1:] == ["--hook"] else sys.exit(cli(sys.argv[1:]))
