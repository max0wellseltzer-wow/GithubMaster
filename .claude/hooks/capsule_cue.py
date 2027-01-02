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
    edit:GLOB     the same when it is about to be written, moved or deleted, by a tool or a shell command; never a Read
    cmd:REGEX     a shell command that matches              (written without spaces: \\s for one)
    fail:REGEX    the output of a shell command that failed, or printed an error line
    prompt:REGEX  the person's own words
The model reads `[cue o1, set 2026-12-24] <reminder>` beside that very call, once a session. A capsule ends after
DAYS (30, or --days), after one showing with --once, or with drop. Kept in the clone's git folder
(capsule-cue.json); --share writes it to config/cues.txt instead, a tracked file every clone reads, cloud ones too
(`<cue> | <reminder>` a line; edit it by hand to end one). A repo that keeps scars (config/scars.d/, one file a row, written
by code: GithubMaster's workshop/bench/scarsGHM.py) has them said the same way, at most SCARS of them a call.

Why: a reminder that matters at one moment is either read at every start, where it is rent on every turn, or in a
note nobody opens at that moment. Prospective memory in people works the same way: a cue that is part of the work
brings the intention back with nothing to monitor (McDaniel and Einstein, 2000). Deck's `intentions` brace, rebuilt on
hookkit 2026-12-24 (workshop/research/2026-12-24_deck-ideas/). capsule.date is the same for a day; memory.graph shows a
file's memory notes, whatever they say; this says one line somebody asked for, on commands, failures and prompts too.
Cost: 0 tokens until a cue comes up; one python -S run per matched tool call. Never refuses, never rewrites a call.
Not caught: a file read by a shell command (cmd: sees the command). Standard library only.
"""

from __future__ import annotations

import fnmatch
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, TOLD, SHARED, SCARRED = "capsule-cue.json", "capsule-cue-told.json", "config/cues.txt", "config/scars.d"
DAYS, TEXT, MOST, SESSIONS, SCARS = 30, 400, 100, 20, 2
ASK = re.compile(r"^capsule:\s*when\s+(\S+)\s+(\S.*)$", re.S | re.I)
KINDS = ("file", "edit", "cmd", "fail", "prompt")
FILES = ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit")
ERROR = re.compile(r"^\s*(?:Traceback|\w*Error\b|error\b|fatal:|FAILED|E\s{3})|\b[1-9]\d* (?:failed|errors?)\b", re.M | re.I)


def wrong(cue: str) -> str:
    """Why `cue` cannot be one, "" when it can."""
    kind, _, pattern = cue.partition(":")
    if kind not in KINDS or not pattern:
        return f"a cue is one of {', '.join(k + ':...' for k in KINDS)}, not {cue!r}"
    try:
        re.compile(fnmatch.translate(pattern) if kind in ("file", "edit") else pattern)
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


def scars(top) -> list:
    """The repo's hidden links, as cues: a row is `edit:<glob> | <what broke> | <proof> | <how> <date>`."""
    out = []
    try:
        rows = sorted(p for p in (Path(top) / SCARRED).iterdir() if p.suffix == ".txt")
        lines = [line for p in rows for line in p.read_text(encoding="utf-8", errors="replace").splitlines()]
    except OSError:
        return out
    for line in lines:
        bits = [b.strip() for b in line.split(" | ")]
        if len(bits) == 4 and bits[0].startswith("edit:") and bits[1] and not wrong(bits[0]):
            out.append({"id": "scar", "cue": f"{bits[0]} {bits[1]}", "glob": bits[0][5:], "text": bits[1][:TEXT], "made": ""})
    return out


def shell_touches(command: str) -> list:
    """The paths a command writes, moves or deletes, as it spells them."""
    found = list(kit.shell_writes(command))
    for part in re.split(r"[;&|\n]+", command):
        words = part.split()
        if words[:1] in (["sudo"], ["command"], ["doas"]):
            words = words[1:]
        if words[:1] == ["git"]:
            words = words[1:]
            while words[:1] in (["-C"], ["-c"]):
                words = words[2:]
        if words[:1] == ["find"] and "-delete" in words:        # what it starts from: any file under it may go
            found += [w.strip("'\"") for w in words[1:2] if not w.startswith("-")]
        if words[:1] in (["rm"], ["mv"], ["truncate"]):
            found += [w.strip("'\"") for w in words[1:] if not w.startswith("-")]
    return found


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


def inside(path: str, top) -> str:
    """A path as the repo spells it, however its folder was reached (macOS hands out /var for /private/var), and also when
    it lies in a worktree of this checkout."""
    if os.path.isabs(path):
        real, home = (os.path.realpath(p).replace("\\", "/") for p in (path, top))
        path = real.removeprefix(home.rstrip("/") + "/")
    return re.sub(r"^\.claude/worktrees/[^/]+/", "", path.replace("\\", "/").removeprefix("./")).rstrip("/")


def subject(ev: dict, top) -> dict:
    """kind -> what this event offers a cue of that kind."""
    name, tool, inp = ev.get("hook_event_name"), ev.get("tool_name"), ev.get("tool_input")
    inp = inp if isinstance(inp, dict) else {}
    if name == "UserPromptSubmit":
        return {"prompt": kit.asked(ev)}
    if name == "PreToolUse" and tool in FILES:
        path = inside(str(inp.get("file_path") or inp.get("notebook_path") or ""), top)
        return {"file": path} if tool == "Read" else {"file": path, "edit": [path]}
    if name == "PreToolUse" and tool in kit.SHELL_TOOLS:
        command = str(inp.get("command") or "")
        return {"cmd": command, "edit": [inside(p, top) for p in shell_touches(command)]}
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
    if kind in ("file", "edit"):
        return any(fnmatch.fnmatch(t, pattern) or fnmatch.fnmatch(t, "*/" + pattern) for t in ([text] if kind == "file" else text))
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
    live, offered = capsules(top), subject(ev, top)
    found = [c for c in live if hits(c, offered)]
    if offered.get("edit"):         # a folder that is moved or deleted touches all that is in it
        found += [c for c in scars(top) if any(fnmatch.fnmatch(p, c["glob"]) or c["glob"].startswith(p + "/") for p in offered["edit"] if p)]
    if not found:
        return None
    who, told = f"{ev.get('session_id') or 'x'}|{ev.get('agent_id') or ''}", kit.load(top, TOLD)
    before = told.pop(who, [])
    new = [c for c in found if [c["id"], c["cue"]] not in before]
    more, seen = len([c for c in new if c["id"] == "scar"]) - SCARS, new
    new = [c for c in new if c["id"] != "scar"] + [c for c in new if c["id"] == "scar"][:SCARS]
    if not new:
        return None
    told[who] = before + [[c["id"], c["cue"]] for c in seen]
    kit.save(top, TOLD, dict(list(told.items())[-SESSIONS:]))
    drop(top, {c["id"] for c in new if c.get("once")})
    said = [f"[scar] a change here broke {c['text']}" if c["id"] == "scar" else
            f"[cue {c['id']}{', set ' + c['made'] if c['made'] else ''}] {c['text']}" for c in new]
    return kit.context(name, "\n".join(said + [f"[scar] {more} more: {SCARRED}/"] * (more > 0)))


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
        why = why or ("--share writes a line that has no --once and no --days" if shared and (once or days != DAYS) else "")
        if why:
            print(f"REFUSED: {why}", file=sys.stderr)
            return 1
        if shared:
            share(top, cue, text)
            print(f"shared in {SHARED}: commit it")
        else:
            print(f"stored as {add(top, cue, text, days, once)['id']}")
        return 0
    print("usage: capsule_cue.py add file:GLOB|edit:GLOB|cmd:RE|fail:RE|prompt:RE \"<reminder>\" [--once] [--days N] [--share] | list | drop ID", file=sys.stderr)
    return 2


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    for command in ("sudo rm -f a.txt", "git -C . rm a.txt", "find a.txt -delete", "truncate -s 0 a.txt"):
        bad += [f"no path seen in: {command}"] * ("a.txt" not in shell_touches(command))
    import contextlib
    import io
    with contextlib.redirect_stderr(io.StringIO()):
        bad += ["--share took --once and dropped it unsaid"] * (cli(["add", "cmd:x", "y", "--share", "--once"]) != 1)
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
    add(top, "edit:lib/*", "it is copied into the app")
    bad += ["an edit cue spoke on a Read"] * bool(tool("e1", "Read", file_path=str(top / "lib/a.py")))
    for given in ({"name": "Write", "file_path": str(top / "lib/a.py")}, *({"name": "Bash", "command": c} for c in (
            "sed -i s/a/b/ lib/a.py", "rm -f lib/a.py", "cd . && git mv lib/a.py lib/b.py", f"echo x > '{top}/lib/a.py'"))):
        bad += [f"an edit cue was silent on {given}"] * ("copied into" not in tool(str(given), **given))
    bad += ["an edit cue spoke on a command that reads"] * bool(tool("e2", "Bash", command="cat lib/a.py | grep rm"))
    (top / SCARRED).mkdir()
    for n, row in enumerate(("edit:kit/* | far/one.py: no words found | run it | gate 2026-12-26", "link:kit/* | far/open.py: named | x | cut 2026-12-26",
                             "edit:kit/* | far/two.py: empty | x | cut 2026-12-26", "edit:kit/* | far/three.py: empty | x | cut 2026-12-26", "torn row")):
        (top / SCARRED / f"{n}.txt").write_text(row + "\n", encoding="utf-8")
    for given in ({"name": "Edit", "file_path": str(top / "kit/a.py")}, {"name": "Edit", "file_path": str(top / ".claude/worktrees/w/kit/a.py")}, {"name": "Bash", "command": "git rm -r kit"}):
        got = tool(f"k{given}", **given)
        bad += [f"scars said wrong on {given}: {got!r}"] * (got.count("[scar]") != SCARS + 1 or "far/one.py: no words found" not in got or "open.py" in got or "run it" in got)
        bad += ["a scar was said twice in a session"] * ("[scar]" in tool(f"k{given}", **given))
    bad += ["a scar spoke on a Read or another folder"] * bool(tool("k9", "Read", file_path=str(top / "kit/a.py")) or tool("k9", "Edit", file_path=str(top / "kitchen/a.py")))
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
