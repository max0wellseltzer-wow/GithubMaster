"""ears: what a piece said to Claude, and what Claude did next. Kept by the two dispatchers (moments.py, switchboard.py) as
they run, on this computer alone: no model is asked, nothing is printed, a session reads not one byte more.

A piece named in a file is not a piece in use (2026-12-24: the idle count said 2 where 56 were idle). A piece that spoke is
not one that helped either. So each time one speaks, the next calls are held against what it said:

    how it spoke                              what came of it
    stopped  a call was refused               changed  the next call was another one, or none came;  again  the same call at once
    held     Claude was sent back at a stop   changed  it went on and used a tool;                   nothing  it just stopped
    told     a line of text                   changed  within WINDOW calls it used a file or command the line named, and that
                                                       nothing in the session had named before;      nothing  it did not
                                              unclear  the line names no file and no command, so code cannot tell
    cut      an answer was shortened          short    the short form was enough;                    opened  the whole was fetched
    asked    the owner asked for it           asked    (use by definition)
    owner    a line only the owner sees       unclear

What it cannot prove: that Claude would not have done it anyway, or that doing it was good. `changed` is a sign, not a
verdict; `nothing` over many sessions is a reason to look. Two calls Claude sent at once: the second may be read as an
answer to the first. A hook no dispatcher runs is not heard.

    call(home, ev)              a tool call or a prompt, before the pieces speak
    heard(home, ev, said)       said: [(who, how, text)]; who is a piece's name, or its script's
    spoken_by(event, results)   that list, from what the pieces' hooks answered
    settle(home, ev)            at a stop, a session's start or its end: what is decided goes to the tally
    tally(days)                 {who: Counter of outcomes, with "sessions" and "last"}
    asleep(found)               who woke often and never changed a thing

In the checkout's git folder, ghm-ears/<session>.calls and .wakes hold the session under way: times and salted 8-letter
hashes of file names and commands, no text; they go when it ends. The tally is one line a wake in ~/.githubmaster/wakes.tsv
(GHM_DATA): day, piece, event, how, outcome, and 4 letters that tell sessions apart. A throwaway folder under the temp
folder writes none, unless GHM_DATA is set. Standard library only. `python -B ears.py --selftest`
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

WINDOW, LAG = 20, 1000                       # calls a line has to be acted on; ms in which a call was sent before Claude heard
TAIL, MOST = 64_000, 2_000_000               # bytes of a session read back; bytes of the tally before its older half goes
OFTEN, SESSIONS = 10, 3                      # wakes, and sessions they were in, before `nothing` is a reason to look
USED, UNUSED = ("changed", "short", "asked"), ("nothing", "again", "opened")
WORD, DOTTED = re.compile(r"[\w.@+/\\-]+"), re.compile(r"\.[A-Za-z]\w{0,9}$")     # apart: one pattern for both took 0.4 s on a blob
QUOTED = re.compile(r"`([^`\n]{3,200})`")
WORDS = re.compile(r"(?:^|[;&|(\n]\s*)(?:python3?(?:\s+-\w+)*\s+)?([\w./-]+)\s+([\w./:=-]+)")


def home(top) -> Path | None:
    """The checkout's git folder, read and not asked of git: a process a call is what this must not cost."""
    dot = Path(top) / ".git"
    if dot.is_dir():
        return dot
    try:
        found = Path(dot.read_text(encoding="utf-8").partition("gitdir:")[2].strip())
        return found if found.is_absolute() else Path(top) / found
    except (OSError, ValueError):
        return None


def data() -> Path:
    return Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "wakes.tsv"


def marks(text: str, code: bool = False) -> set:
    """The files and commands a text names: a file by its last part, a command by its first two words. `code`: the text is
    a command itself, not a line that quotes one."""
    text = text[:4000]
    out = set()
    for word in WORD.findall(text):
        word = word.strip(".\\/")
        if len(word) <= 260 and ("/" in word or "\\" in word or DOTTED.search(word)):
            out.add(re.split(r"[/\\]", word)[-1].lower())
    out = {part for part in out if len(part) > 2}
    for line in [text] if code else QUOTED.findall(text):
        out |= {f"{a.rsplit('/')[-1]} {b}".lower() for a, b in WORDS.findall(line)}
    return out


def spoken(value) -> str:
    """Every text in a tool's input, one after another."""
    if isinstance(value, dict):
        return "\n".join(spoken(v) for v in value.values())
    if isinstance(value, list):
        return "\n".join(spoken(v) for v in value[:20])
    return value[:4000] if isinstance(value, str) else ""


class Session:
    def __init__(self, folder: Path, ev: dict):
        self.sid = re.sub(r"[^\w-]", "", str(ev.get("session_id") or ""))[:60] or "none"
        agent = re.sub(r"[^\w-]", "", str(ev.get("agent_id") or ""))[:20]
        self.folder, self.key = folder / "ghm-ears", self.sid + ("." + agent if agent else "")

    def short(self, text: str) -> str:
        return hashlib.sha1(f"{self.sid}\0{text}".encode("utf-8", "replace")).hexdigest()[:8]

    def add(self, kind: str, *cells) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        with open(self.folder / f"{self.key}.{kind}", "ab") as page:      # one write of one line: two hooks at once both land
            page.write(("\t".join(str(c) for c in (int(time.time() * 1000), *cells)) + "\n").encode("utf-8"))


def lines(path: Path, tail: int = 0) -> list:
    """[cells] of each whole line; [] when the file is not there. `tail`: only its last bytes."""
    try:
        with open(path, "rb") as page:
            if tail:
                page.seek(max(0, os.fstat(page.fileno()).st_size - tail))
            return [row.split("\t") for row in page.read().decode("utf-8", "replace").splitlines() if row[:1].isdigit()]
    except OSError:
        return []


def call(folder, ev: dict) -> None:
    """A tool call as Claude sent it (PreToolUse; PostToolUse too, where the first does not listen for every tool), or a prompt."""
    if not folder:
        return
    here, event = Session(folder, ev), ev.get("hook_event_name")
    if event == "UserPromptSubmit":
        found = marks(str(ev.get("prompt") or ""))
        if found:
            here.add("calls", "-", "-", " ".join(map(here.short, found)))
        return
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    ident = str(ev.get("tool_use_id") or "")
    if event == "PostToolUse" and not ident:
        return
    command = ask.get("command") if isinstance(ask.get("command"), str) else ""
    found = marks(command, code=True) | marks(spoken({k: v for k, v in ask.items() if k != "command"}))
    found |= {"# all"} if re.search(r"# all\s*$", command) else set()
    sign = here.short(str(ev.get("tool_name")) + json.dumps(ask, sort_keys=True)[:20000])
    here.add("calls", here.short(ident) if ident else f"{time.time_ns():x}", sign, " ".join(map(here.short, sorted(found))))


def spoken_by(event: str, results: list) -> list:
    """How each piece's answer reaches Claude: [(who, how, text)] from [{"piece", "code", "json", "plain", "err"}]."""
    out = []
    for got in results:
        spec, reason = got["json"].get("hookSpecificOutput") or {}, str(got["json"].get("reason") or "")
        told = "\n".join(p for p in (got["plain"], str(spec.get("additionalContext") or "")) if p)
        if got["code"] == 2 or got["json"].get("decision") == "block":
            how = "held" if event in ("Stop", "SubagentStop") else "stopped" if event == "PreToolUse" else "told"
            told = reason or got["err"]
        elif spec.get("permissionDecision") == "deny":
            how = "stopped"
        elif spec.get("updatedToolOutput") is not None:
            how, told = "cut", json.dumps(spec["updatedToolOutput"]) + told
        elif told:
            how = "asked" if got.get("asked") else "told"
        elif got["json"].get("systemMessage") or spec.get("permissionDecision") == "ask":
            how = "owner"
        else:
            continue
        out.append((got["piece"], how, told))
    return out


def heard(folder, ev: dict, said: list) -> None:
    if not folder or not said:
        return
    here, event, before = Session(folder, ev), str(ev.get("hook_event_name") or ""), None
    for who, how, text in said:
        left: list = []
        if how == "stopped":
            left = [here.short(str(ev.get("tool_name")) + json.dumps(ev.get("tool_input") or {}, sort_keys=True)[:20000])]
        elif how == "cut":
            left = [here.short("# all")] + [here.short(Path(w).name.lower()) for w in re.findall(r"scratch/[\w./-]+", text)[:9]]
        elif how == "told":
            if before is None:                             # what the session, or this very event, has named already
                before = {m for row in lines(here.folder / f"{here.key}.calls", TAIL) for m in row[3].split()}
                before |= {here.short(m) for m in marks(spoken([ev.get("tool_response"), ev.get("tool_input"), ev.get("prompt")]))}
            left = sorted({here.short(m) for m in marks(text)} - before)
        here.add("wakes", who, event, how, " ".join(left))


def outcome(wake: list, calls: list, last: bool) -> str:
    """What came of one wake, or "" while it is open. `last`: no more calls will come."""
    at, how, named = int(wake[0]), wake[3], set(wake[4].split())
    if how in ("asked", "silent"):
        return how
    after = [row for row in calls if int(row[0]) > at + LAG][:WINDOW]
    if how == "stopped":
        return "again" if after and after[0][2] in named else "changed"
    if how == "held":
        return "changed" if after else "nothing"
    done = any(named & set(row[3].split()) for row in after)
    if how == "cut":
        return "opened" if done else "short" if last or len(after) == WINDOW else ""
    if how != "told" or not named:
        return "unclear"
    return "changed" if done else "nothing" if last or len(after) == WINDOW else ""


def settle_one(page: Path, sid: str, last: bool) -> list:
    """The decided wakes of one session's file as tally lines; the open ones are put back. Whoever renames the file first
    has it, so two hooks at once never count one wake twice."""
    mine = page.with_suffix(f".{os.getpid()}")
    try:
        os.replace(page, mine)
    except OSError:
        return []
    seen, calls, out, back = set(), [], [], []
    for row in lines(page.with_suffix(".calls")):
        if len(row) == 4 and row[2] != "-" and row[1] not in seen:
            seen.add(row[1])
            calls.append(row)
    who = hashlib.sha1(sid.encode()).hexdigest()[:4]
    for wake in lines(mine):
        came = outcome(wake, calls, last) if len(wake) == 5 else "unclear"
        if came:
            day = time.strftime("%Y-%m-%d", time.localtime(int(wake[0]) / 1000))
            out.append("\t".join((day, *wake[1:4], came, who)))
        else:
            back.append("\t".join(wake))
    if back:
        with open(page, "ab") as again:
            again.write(("\n".join(back) + "\n").encode("utf-8"))
    mine.unlink(missing_ok=True)
    return out


def settle(folder, ev: dict) -> None:
    """At Stop what is decided; at SessionEnd and SubagentStop all of it; at SessionStart what sessions that were cut off left."""
    if not folder:
        return
    here, event, done = Session(folder, ev), ev.get("hook_event_name"), []
    if not here.folder.is_dir():
        return
    if event == "SessionEnd":
        ended = [p for p in here.folder.iterdir() if p.name.split(".")[0] == here.sid]
    elif event == "SessionStart":
        ended = [p for p in here.folder.iterdir() if time.time() - p.stat().st_mtime > 43200]
    elif event == "SubagentStop":
        ended = [here.folder / f"{here.key}.{kind}" for kind in ("wakes", "calls")] if here.key != here.sid else []
    else:
        ended, done = [], settle_one(here.folder / f"{here.key}.wakes", here.sid, False)
    for page in ended:
        if page.suffix == ".wakes":
            done += settle_one(page, page.name.split(".")[0], True)
    for page in ended:
        page.unlink(missing_ok=True)
    temp = os.path.realpath(tempfile.gettempdir())
    if done and (os.environ.get("GHM_DATA") or not os.path.realpath(folder).startswith(temp + os.sep)):
        page = data()
        page.parent.mkdir(parents=True, exist_ok=True)
        with open(page, "ab") as book:
            book.write(("\n".join(done) + "\n").encode("utf-8"))
        if page.stat().st_size > MOST:
            kept = page.read_bytes()[-MOST // 2:].partition(b"\n")[2]
            spare = page.with_suffix(f".{os.getpid()}")
            spare.write_bytes(kept)
            os.replace(spare, page)


def tally(days: float = 0, page: Path | None = None) -> dict:
    first = time.strftime("%Y-%m-%d", time.localtime(time.time() - days * 86400)) if days else ""
    out: dict = {}
    for row in lines(page or data()):
        if len(row) == 6 and row[0] >= first:
            one = out.setdefault(row[1], {"came": Counter(), "sessions": set(), "last": ""})
            one["came"][row[4]] += 1
            one["sessions"].add(row[5])
            one["last"] = max(one["last"], row[0])
    return out


def used(one: dict) -> int:
    return sum(one["came"][o] for o in USED)


def asleep(found: dict) -> list:
    """[(who, times)] that woke OFTEN times in SESSIONS sessions where code can tell, and never once changed a thing."""
    return sorted((who, n) for who, one in found.items() for n in [sum(one["came"][o] for o in UNUSED)]
                  if n >= OFTEN and len(one["sessions"]) >= SESSIONS and not used(one))


def shown(one: dict) -> str:
    n = sum(one["came"].values()) - one["came"]["silent"]
    return f"woke {n}x, acted on {used(one)}, nothing came of {sum(one['came'][o] for o in UNUSED)}" if n else "woke, said nothing"


def selftest() -> int:
    global LAG
    bad: list = []
    says = lambda what, ok: bad.append(what) if not ok else None      # noqa: E731
    kept, LAG = os.environ.get("GHM_DATA"), -1
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ["GHM_DATA"] = str(Path(tmp) / "data")
        top = Path(tmp) / "repo"
        (top / ".git").mkdir(parents=True)
        folder = home(top)
        base = {"session_id": "s1", "cwd": str(top)}
        tick = iter(range(9999))

        def tool(name: str, sid: str = "s1", event: str = "PreToolUse", **ask) -> dict:
            time.sleep(0.002)
            ev = {**base, "session_id": sid, "hook_event_name": event, "tool_name": name, "tool_input": ask, "tool_use_id": f"t{next(tick)}"}
            call(folder, ev)
            time.sleep(0.002)
            return ev

        def ends(sid: str = "s1", event: str = "SessionEnd") -> dict:
            settle(folder, {"session_id": sid, "hook_event_name": event})
            return {who: dict(one["came"]) for who, one in tally().items()}
        edit = tool("Edit", file_path="/r/src/a.py", new_string="x")
        post = {**edit, "hook_event_name": "PostToolUse", "tool_response": {"filePath": "/r/src/a.py"}}
        heard(folder, post, [("a.hit", "told", "a.py often changes with tests/test_a.py"), ("a.miss", "told", "see docs/guide.md"),
                             ("a.same", "told", "you changed src/a.py"), ("a.vague", "told", "stop now"), ("a.run", "told", "run `ghm doctor x`"),
                             ("a.cut", "cut", "whole: scratch/out/7.txt"), ("a.long", "cut", "whole: scratch/out/8.txt")])
        tool("Read", file_path="tests\\test_a.py")
        tool("Bash", command="cd x && python -B ghm doctor .")
        tool("Read", file_path="/r/scratch/out/7.txt")
        rm = tool("Bash", command="rm -rf build")
        heard(folder, rm, [("g.rm", "stopped", "no")])
        tool("Bash", command="rm -rf build")
        rm = tool("Bash", command="git push -f")
        heard(folder, rm, [("g.push", "stopped", "no")])
        tool("Bash", command="git push")
        stop = {**base, "hook_event_name": "Stop"}
        heard(folder, stop, [("h.on", "held", "do it now")])
        tool("Bash", command="make")
        settle(folder, stop)
        heard(folder, stop, [("h.off", "held", "do it now")])
        got = ends()
        want = {"a.hit": "changed", "a.miss": "nothing", "a.same": "unclear", "a.vague": "unclear", "a.run": "changed", "a.cut": "opened",
                "a.long": "short", "g.rm": "again", "g.push": "changed", "h.on": "changed", "h.off": "nothing"}
        for who, came in want.items():
            says(f"{who}: {got.get(who)}, not {came}", got.get(who) == {came: 1})
        says("the session's files stay after its end", not list((folder / "ghm-ears").iterdir()))
        said = data().read_text(encoding="utf-8")
        says("the tally holds more than names and outcomes", not re.search(r"test_a|build|/r/|s1|push -f", said))
        lone = tool("Read", sid="s2", file_path="/r/b.py")       # a line's window: open at a stop, closed after WINDOW calls
        heard(folder, lone, [("b.late", "told", "see c.py")])
        says("an open wake is counted at a stop", "b.late" not in ends("s2", "Stop"))
        for n in range(WINDOW + 1):
            tool("Read", sid="s2", file_path=f"/r/n{n}.py")
        tool("Read", sid="s2", file_path="/r/c.py")
        says("a call after the window counts", ends("s2", "Stop").get("b.late") == {"nothing": 1})
        ask = tool("Read", sid="s3", file_path="/r/b.py")        # a helper's calls are not the session's
        heard(folder, ask, [("c.main", "told", "see d.py")])
        call(folder, {**ask, "agent_id": "h1", "tool_use_id": "x9", "tool_input": {"file_path": "d.py"}})
        says("a helper's call answered for the session", ends("s3").get("c.main") == {"nothing": 1})
        again = {**ask, "session_id": "s4", "hook_event_name": "PostToolUse"}   # one call told of twice is one call
        call(folder, {**again, "hook_event_name": "PreToolUse"})
        call(folder, again)
        says("one call was counted twice", len({r[1] for r in lines(folder / "ghm-ears/s4.calls")}) == 1)
        heard(folder, again, [("d.dead", "told", "see d.py")])   # cut off: the next session's start finds it
        for page in (folder / "ghm-ears").iterdir():
            os.utime(page, (1, 1))
        says("a session cut off is lost", ends("s5", "SessionStart").get("d.dead") == {"nothing": 1})
        with open(data(), "a", encoding="utf-8") as book:
            for n in range(OFTEN):
                book.write(f"2026-12-26\tz.dull\tStop\ttold\tnothing\t{n % SESSIONS}\n2026-12-26\tz.once\tStop\ttold\t{'changed' if n == 4 else 'nothing'}\t{n}\n")
                book.write("2026-12-26\tz.one\tStop\ttold\tnothing\tsame\n2026-12-26\tz.torn\tSt\n")
        says(f"asleep: {asleep(tally())}", asleep(tally()) == [("z.dull", OFTEN)])
        plain = Path(tmp) / "none"
        plain.mkdir()
        says("a folder without git was written to", home(plain) is None and call(home(plain), edit) is None and not list(plain.iterdir()))
        os.environ.pop("GHM_DATA")
        before = data().stat().st_size if data().is_file() else -1
        heard(folder, tool("Read", sid="s6", file_path="q.py"), [("t.temp", "told", "see r.py")])
        settle(folder, {"session_id": "s6", "hook_event_name": "SessionEnd"})
        says("a throwaway folder reached the owner's tally", (data().stat().st_size if data().is_file() else -1) == before)
    os.environ.pop("GHM_DATA", None)
    if kept is not None:
        os.environ["GHM_DATA"] = kept
    for what in bad:
        print("  " + what)
    print("EARS " + ("FAILED" if bad else "OK"))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else print(__doc__) or 0)
