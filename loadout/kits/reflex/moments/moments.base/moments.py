"""moments: every useful piece that nobody had turned on, asleep until its moment. One hook; no text at session start.

Installed by moments.base in .claude/moments/, with the pieces' own scripts beside it and the table .claude/moments/moments.json.
Each row of the table names a piece, its events, and a cheap filter (`when`) that says whether the moment is here. A row
that does not match costs no process and no word. Two kinds:

    auto      the piece's own hook runs, exactly as its installer wires it, when its row matches
    request   a tool the owner's words (or an event) ask for: `answer` runs it and hands Claude what it printed,
              `offer` hands Claude one line that names the command, once a session

    python -S -B .claude/moments/wake.py run EVENT          the hook (stdin: the event's JSON)
    python -B .claude/moments/moments.py list [words]       the rows: piece, kind, moment, on or off, how often it woke here
    python -B .claude/moments/moments.py off|on PIECE...    put a piece to sleep for good in this checkout, or back
    python -B .claude/moments/moments.py ask "<request>"    run the request row those words ask for, now
    python -B .claude/moments/moments.py --selftest

`when`, all must hold: prompt, command, path, output, reply (regexes, case ignored: the owner's own words, the shell
command, the file's path, the tool's answer, Claude's last message), not_prompt, not_command, not_path, bytes (the answer
is at least this long), has and not_has (one of these files or globs is, or none is, in the checkout), helper (true: only inside a helper agent).
Rules that hold for every row, so a crowd of pieces stays quiet:
    a piece another hook of this workspace already runs is left to that hook
    a piece that fails, or that writes no answer, is as if it were not there (its error goes to `list`)
    a piece that took longer than SLOW seconds rests until the next session; `rests: false` in its row lifts that
    PostToolUse rows that shorten an answer (`edits`) run one after another, each on what the one before left
    text for Claude is cut at MOST characters an event; a refusal's or a hold's reason never is
The other rows run side by side, but for the `inline` ones, which this process answers itself. Where fork exists they run in children of this warm process, their compiled code kept in
.claude/moments/__pycache__/; elsewhere each is its own python. wake.py is what settings.json runs: it imports this file, so
this file's own compiled code is kept too. Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next((p for p in (HERE, *HERE.parents) if (p / "hookkit.py").is_file()), HERE)))
import ears  # noqa: E402
import hookkit as kit  # noqa: E402

_ASKED: dict = {}


def _read(top, args: tuple) -> str:
    """Git's answer to "where is this checkout" and "where is its git folder", read from the disk: "" where only git can
    tell (a worktree, a subfolder, a link, somebody else's folder). Each such question was a program started, 3 to 5 ms
    on Linux and many times that on Windows, before every command."""
    spot = Path(top) / ".git"
    if args not in (("rev-parse", "--absolute-git-dir"), ("rev-parse", "--show-toplevel")) or spot.is_symlink() or not (spot / "objects").is_dir() \
            or not (spot / "refs").is_dir() or not (spot / "HEAD").is_file():
        return ""
    try:
        if hasattr(os, "getuid") and spot.stat().st_uid != os.getuid():
            return ""
        if "worktree" in (spot / "config").read_text(encoding="utf-8", errors="replace").lower():      # core.worktree: the files are elsewhere
            return ""
    except OSError:
        return ""
    whole = Path(top).resolve()
    return (whole / ".git" if args[1] == "--absolute-git-dir" else whole).as_posix()


def _git(top, *args, given=None, plain=kit.git) -> str:
    """kit.git, but a question whose answer cannot change within one event (where the checkout and its git folder are) is
    read from the disk, or asked once, here and in every piece run from here."""
    if args[:1] != ("rev-parse",) or given or "HEAD" in args:
        return plain(top, *args, given=given)
    key = (str(top), *args)
    if key not in _ASKED:
        _ASKED[key] = _read(top, args) or plain(top, *args)
    return _ASKED[key]


def _git_answer(top, *args, plain=kit.git_answer) -> str:
    """The same for the kit's other way to ask."""
    return _read(top, args) or plain(top, *args)


kit.git, kit.git_answer = _git, _git_answer
TABLE = "moments.json"
FOLDER = "ghm-moments"                       # in the checkout's git folder: a mark per thing said once, and the log
SLOW, WAIT, ANSWER, MOST = 5, 60, 1500, 4000
MATCH_ON = {"SessionStart": "source", "PreCompact": "trigger", "PostCompact": "trigger", "SubagentStart": "agent_type",
            "SubagentStop": "agent_type", "SessionEnd": "reason"}
TOOLS = {"PreToolUse", "PostToolUse", "PostToolUseFailure"}
PLAIN = {"SessionStart", "UserPromptSubmit", "PreCompact"}    # events whose plain stdout Claude reads (PreCompact: the summariser)
PYTHON = re.compile(r'^python3?((?:\s+-[SBEu]+)*)\s+(?:"([^"]+\.py)"|(\S+\.py))((?:\s+[\w./=:@+-]+|\s+"[^"$`\\]*"|\s+\'[^\']*\')*)\s*$')
FILLER = set("a an and are as at be but by can could did do does earlier find for from give had has have how i in into is it "
             "last let like list look me my of on or our please previous said say search session sessions chat chats show so "
             "some tell than that the them then there these they this those to told us was we were what when where which who "
             "why will with would you your about old past".split())


# ------------------------------------------------------------------------------------------------ is this the moment?

def fits(matcher: str, value: str) -> bool:
    """A hook matcher as Claude Code reads it: empty or * is everything, else the whole name."""
    if re.fullmatch(r"[\w|]+", matcher or ""):               # names and bars, nearly every one: no pattern to compile
        return value in matcher.split("|")
    try:
        return matcher in ("", "*", None) or re.fullmatch(matcher, value) is not None
    except re.error:
        return matcher == value


def answer_text(ev: dict) -> str:
    """What the tool answered, as one text."""
    got = ev.get("error") or ev.get("tool_response")
    if isinstance(got, dict):
        got = "\n".join(str(v) if isinstance(v, str) else json.dumps(v) for v in got.values() if v not in ("", None, False, True))
    elif isinstance(got, list):
        got = "\n".join(str(b.get("text", "")) if isinstance(b, dict) else str(b) for b in got)
    return str(got or "")


class Scene:
    """One event, with the parts a `when` asks about, each worked out once and only when a row asks."""

    def __init__(self, ev: dict, top: Path):
        self.ev, self.top, self.had, self.git = ev, top, {}, None
        self.ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
        self.held: dict = {}

    def part(self, name: str) -> str:
        if name not in self.held:
            make = {"prompt": lambda: kit.asked(self.ev), "command": lambda: self.ask.get("command"),
                    "path": lambda: self.ask.get("file_path") or self.ask.get("notebook_path"),
                    "output": lambda: answer_text(self.ev), "reply": lambda: self.ev.get("last_assistant_message")}[name]
            self.held[name] = str(make() or "")
        return self.held[name]

    def has(self, pattern: str) -> bool:
        if pattern not in self.had:
            if pattern.startswith(".git/"):              # a worktree's .git is a file: ask for the real folder
                self.git = self.git or kit.home(self.top)
                found = (self.git / pattern[5:]).exists()
            elif not any(c in pattern for c in "*?["):
                found = (self.top / pattern).exists()
            elif "**" in pattern or "/" not in pattern:  # anywhere: git knows the files, a walk could take seconds
                found = bool(kit.git(self.top, "ls-files", "--cached", "--others", "--exclude-standard", "--",
                                     ":(glob)" + (pattern if "**" in pattern else "**/" + pattern)).strip())
            else:
                found = any(True for _ in self.top.glob(pattern))
            self.had[pattern] = found
        return self.had[pattern]

    def holds(self, when: dict) -> bool:
        for key, want in when.items():
            if key == "has":
                if not any(self.has(p) for p in want):
                    return False
            elif key == "not_has":
                if any(self.has(p) for p in want):
                    return False
            elif key == "helper":
                if bool(self.ev.get("agent_id")) != want:
                    return False
            elif key == "bytes":
                if len(self.part("output")) < want:
                    return False
            elif key.startswith("not_"):
                if re.search(want, self.part(key[4:]), re.I):
                    return False
            elif not re.search(want, self.part(key), re.I):
                return False
        return True


def due(row: dict, scene: Scene, event: str) -> bool:
    value = str(scene.ev.get("tool_name" if event in TOOLS else MATCH_ON.get(event, ""), ""))
    return any(fits(on.get("matcher", ""), value) and scene.holds(on.get("when", {}))
               for on in row["on"] if on["event"] == event)


# ------------------------------------------------------------------------------------------------ run one command

class Child:
    """One hook command or tool line, started at once and read later, so the rows of one event run side by side."""

    def __init__(self, command: str, given: bytes, top: Path, limit: float):
        self.pid, self.job, self.code, self.err, self.until = 0, None, None, "", time.monotonic() + limit
        self.limit, self.began = limit, time.monotonic()
        self.out, self.bad = tempfile.TemporaryFile(), tempfile.TemporaryFile()
        command = command.replace('"$CLAUDE_PROJECT_DIR', '"' + top.as_posix())
        plain = PYTHON.match(command)
        try:
            with tempfile.TemporaryFile() as fed:
                fed.write(given)
                fed.seek(0)
                if plain:
                    import shlex
                    script = plain[2] or plain[3]
                    script = script if os.path.isabs(script) else (top / script).as_posix()
                    if not os.path.isfile(script):       # one of GithubMaster's own tools, on a computer without it
                        self.code = 0
                        return
                    args = shlex.split(plain[4] or "")
                    if hasattr(os, "fork"):
                        self.fork(script, args, fed, top, "S" not in plain[1])
                        return
                    argv = [sys.executable, "-B", script, *args]
                else:
                    sh = shutil.which("sh") or shutil.which("bash")
                    if not sh:
                        self.code, self.err = -1, "no shell to run it"
                        return
                    argv = [sh, "-c", " " + re.sub(r"\bpython3\b", '"' + Path(sys.executable).as_posix() + '"', command)]
                self.job = subprocess.Popen(argv, stdin=fed, stdout=self.out, stderr=self.bad, cwd=str(top),
                                            env={**os.environ, "CLAUDE_PROJECT_DIR": str(top)})
        except (OSError, ValueError) as err:
            self.code, self.err = -1, f"{type(err).__name__}: {err}"

    def fork(self, script: str, args: list, fed, top: Path, packages: bool) -> None:
        """The script in a forked copy of this warm process. `packages`: its own command has no -S, so the installed
        packages this process was started without are put within its reach first."""
        sys.stdout.flush()
        sys.stderr.flush()
        self.pid = os.fork()
        if self.pid:
            return
        import atexit
        import traceback
        import types
        code = 1
        try:
            os.setsid()
            for source, target in ((fed, 0), (self.out, 1), (self.bad, 2)):
                os.dup2(source.fileno(), target)
            sys.stdin = open(0, encoding="utf-8", errors="replace", closefd=False)
            sys.stdout = open(1, "w", encoding="utf-8", errors="replace", closefd=False)
            sys.stderr = open(2, "w", encoding="utf-8", errors="replace", closefd=False)
            os.chdir(top)
            os.environ["CLAUDE_PROJECT_DIR"] = str(top)
            sys.argv, sys.path[0] = [script, *args], str(Path(script).parent)
            if packages and sys.flags.no_site:
                import site
                site.main()
            whole = compiled(script)
            sys.dont_write_bytecode = True               # as its own command has it: the script writes no caches
            stage = types.ModuleType("__main__")
            stage.__dict__.update({"__file__": script, "__builtins__": __builtins__})
            sys.modules["__main__"] = stage
            try:
                exec(whole, stage.__dict__)
                code = 0
            except SystemExit as stop:
                code = stop.code if isinstance(stop.code, int) else 0 if stop.code is None else 1
                if code == 1 and not isinstance(stop.code, int):
                    sys.stderr.write(f"{stop.code}\n")
            atexit._run_exitfuncs()
        except BaseException:
            traceback.print_exc()
        finally:
            for stream in (sys.stdout, sys.stderr):
                try:
                    stream.flush()
                except (OSError, ValueError):
                    pass
            os._exit(code & 255)

    def ended(self) -> bool:
        if self.code is None and self.job is not None:
            self.code = self.job.poll()
        elif self.code is None:
            done, status = os.waitpid(self.pid, os.WNOHANG)
            self.code = os.waitstatus_to_exitcode(status) if done else None
        return self.code is not None

    def stop(self) -> None:
        if self.job is not None:
            self.job.kill()
            self.job.wait()
        else:
            import signal
            try:
                os.killpg(self.pid, signal.SIGKILL)
            except OSError:
                os.kill(self.pid, signal.SIGKILL)
            os.waitpid(self.pid, 0)
        self.code, self.err = -1, f"no answer in {self.limit:.0f} s"

    def result(self) -> tuple:
        """(exit code, stdout, stderr); -1 when it ran out of time or could not start."""
        nap = 0.001
        while not self.ended():
            if time.monotonic() > self.until:
                self.stop()
                break
            time.sleep(nap)
            nap = min(nap * 1.5, 0.02)
        self.ms = int((time.monotonic() - self.began) * 1000)
        said = []
        for page in (self.out, self.bad):
            page.seek(0)
            said.append(page.read().decode("utf-8", "replace"))
            page.close()
        return self.code, said[0], self.err or said[1]


class Inline:
    """A piece whose row says `inline`: its reply() is called in this process, with no process of its own. For guards that
    only read and answer; where there is no fork (Windows) each of them was a new python before every command."""

    def __init__(self, command: str, scene: Scene):
        found = PYTHON.match(command.replace('"$CLAUDE_PROJECT_DIR', '"' + scene.top.as_posix()))
        self.script, self.ev = (found[2] or found[3]) if found else "", scene.ev

    def result(self) -> tuple:
        import types
        began, out, err, code = time.monotonic(), "", "", 0
        try:
            piece = types.ModuleType(Path(self.script).stem)
            piece.__file__ = self.script
            sys.modules[piece.__name__] = piece
            exec(compiled(self.script), piece.__dict__)
            said = piece.reply(json.loads(json.dumps(self.ev)))         # its own copy: a piece may change what it is handed
            out = json.dumps(said) if said else ""
        except SystemExit:
            pass
        except Exception as wrong:
            code, err = 1, f"{type(wrong).__name__}: {wrong}"
        finally:
            sys.dont_write_bytecode = True
        self.ms = int((time.monotonic() - began) * 1000)
        return code, out, err


def compiled(script: str):
    """The script's code, from python's own cache beside it: compiling a big script anew cost more than running it."""
    from importlib.machinery import SourceFileLoader
    sys.dont_write_bytecode = False
    return SourceFileLoader("__main__", script).get_code("__main__")


def start(command: str, given: bytes, top: Path, limit: float) -> tuple:
    return Child(command, given, top, limit).result()


# ------------------------------------------------------------------------------------------------ what was said, and once

class Book:
    """The session's marks (a file each, made whole or not at all, so two hooks at once never both say it) and the log."""

    def __init__(self, top: Path, sid: str):
        self.folder = kit.home(top) / FOLDER
        self.sid = re.sub(r"[^\w-]", "", sid)[:60] or "none"

    def spot(self, parts: tuple) -> Path:
        """Where a mark lies: in the session's folder, or, for a key that starts with `day`, in the day's."""
        import hashlib
        name = hashlib.sha1("\0".join(parts).encode("utf-8", "replace")).hexdigest()[:20]
        return self.folder / "day" / (time.strftime("%Y%m%d-") + name) if parts[0] == "day" else self.folder / self.sid / name

    def mark(self, *parts: str) -> bool:
        """True the first time; False when the mark is there."""
        spot = self.spot(parts)
        try:
            spot.parent.mkdir(parents=True, exist_ok=True)
            os.close(os.open(spot, os.O_CREAT | os.O_EXCL))
            return True
        except FileExistsError:
            return False
        except OSError:
            return True

    def marked(self, *parts: str) -> bool:
        return self.spot(parts).exists()

    def log(self, event: str, piece: str, ms: int, said: bool, err: str = "") -> None:
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            with open(self.folder / "log.tsv", "a", encoding="utf-8") as page:
                page.write("\t".join((time.strftime("%Y-%m-%dT%H:%M:%S"), self.sid[:8], event, piece, str(ms), "1" if said else "0",
                                      " ".join(err.split())[-200:])) + "\n")
        except OSError:
            pass

    def tidy(self) -> None:
        """At a session's start: marks of sessions gone for three days, and the log's old lines."""
        try:
            for spot in self.folder.iterdir():
                if spot.is_dir() and spot.name != "day" and time.time() - spot.stat().st_mtime > 3 * 86400:
                    shutil.rmtree(spot, ignore_errors=True)
            for mark in (self.folder / "day").glob("*"):
                if not mark.name.startswith(time.strftime("%Y%m%d-")):
                    mark.unlink(missing_ok=True)
            page = self.folder / "log.tsv"
            if page.is_file() and page.stat().st_size > 400_000:
                lines = page.read_text(encoding="utf-8", errors="replace").splitlines()
                page.write_text("\n".join(lines[-2000:]) + "\n", encoding="utf-8")
        except OSError:
            pass


def once_key(row: dict, scene: Scene) -> tuple | None:
    kind = row.get("once")
    return None if not kind else (kind, row["piece"], scene.part("path") if kind == "file" else "")


# ------------------------------------------------------------------------------------------------ the rows

def table(top: Path) -> dict:
    page = next((p for p in (top / ".claude" / "moments" / TABLE, HERE / TABLE) if p.is_file()), None)
    return json.loads(page.read_text(encoding="utf-8")) if page else {"rows": []}


def off(top: Path) -> list:
    return kit.load(top, "ghm-moments-off.json", [])


def elsewhere(top: Path) -> str:
    """The hook commands this workspace runs beside this one, as one text: a script named there is left to that hook."""
    return "\n".join(h["command"] for h in kit.hooks_in_force(top) if "/moments/wake.py" not in h["command"])


def sought(prompt: str) -> str:
    """What to look for in the owner's request: its longest quoted part, else its words that carry meaning."""
    quoted = sorted(re.findall(r"[\"\u201c`']([^\"\u201d`']{3,80})[\"\u201d`']", prompt), key=len)
    found = quoted[-1] if quoted else " ".join(w for w in re.findall(r"[\w./-]+", prompt) if w.lower() not in FILLER)[:80]
    return re.sub(r"[^\w./ -]", "", found).strip()


def filled(row: dict, prompt: str) -> str:
    return row["run"].replace("{words}", '"' + sought(prompt) + '"')


def requested(row: dict, scene: Scene, event: str, book: Book, limit: float = 8) -> dict:
    """A request row's answer as a hook's JSON, {} when there is nothing to say."""
    shown = filled(row, scene.part("prompt"))
    shown = shown if os.name != "nt" else shown.replace("python3 ", "python ")
    if row["how"] == "offer":
        if not book.mark("offer", row["piece"]):
            return {}
        return kit.context(event, f"[{row['piece']}] `{shown}` {row['does']}.")
    code, out, err = start(filled(row, scene.part("prompt")), b"", scene.top, limit)
    out = out.strip()
    if code < 0 or not out:
        book.log(event, row["piece"], 0, False, err or f"exit {code}, nothing printed")
        return {}
    cut = out[:ANSWER].rstrip() + (f"\n... {len(out) - ANSWER:,} characters more: `{shown}`" if len(out) > ANSWER else "")
    return kit.context(event, f"[{row['piece']}] {row['does']} (`{shown}`):\n{cut}")


def launched(row: dict, scene: Scene, event: str) -> list:
    """A due auto row's hooks, started: the ones its installer wires on this event for this tool or source."""
    value = str(scene.ev.get("tool_name" if event in TOOLS else MATCH_ON.get(event, ""), ""))
    given = json.dumps(scene.ev).encode("utf-8")
    if row.get("inline"):
        return [Inline(hook["command"], scene) for hook in row["hooks"].get(event, []) if fits(hook.get("matcher", ""), value)]
    return [Child(hook["command"], given, scene.top, hook.get("timeout") or row.get("timeout", WAIT))
            for hook in row["hooks"].get(event, []) if fits(hook.get("matcher", ""), value)]


def heard(row: dict, jobs: list, scene: Scene, event: str, book: Book) -> list:
    """What a row's hooks answered. Each: {"piece", "code", "json", "plain", "err"}."""
    out = []
    for job in jobs:
        code, said, err = job.result()
        got = {"piece": row["piece"], "code": code, "json": {}, "plain": "", "err": err.strip()}
        said = said.strip()
        if code == 0 and said.startswith("{"):
            try:
                got["json"] = json.loads(said)
            except ValueError:
                got["plain"] = said
        elif code == 0 and event in PLAIN:
            got["plain"] = said
        spoke = bool(got["json"] or got["plain"] or code == 2)
        if spoke or code not in (0, 2):
            book.log(event, row["piece"], job.ms, spoke, "" if code in (0, 2) else got["err"] or f"exit {code}")
        if job.ms > SLOW * 1000 and row.get("rests", True):
            book.mark("rests", row["piece"])
        key = once_key(row, scene)
        if key and spoke and not book.mark(*key):
            continue
        out.append(got)
    return out


def merged(event: str, results: list, response) -> tuple:
    """(exit code, JSON, stderr) of the pieces' answers together, as Claude Code merges separate hooks."""
    spoke = [g for g in results if g["code"] == 0]
    held = [g["err"] for g in results if g["code"] == 2 and g["err"]]
    specs = [g["json"].get("hookSpecificOutput") or {} for g in spoke]
    spec: dict = {}
    for name in ("deny", "ask", "allow"):
        said = [s for s in specs if s.get("permissionDecision") == name]
        if said:
            spec["permissionDecision"] = name
            why = "\n".join(s["permissionDecisionReason"] for s in said if s.get("permissionDecisionReason"))
            spec.update({"permissionDecisionReason": why} if why else {})
            break
    for one in specs:
        spec.update({k: v for k, v in one.items() if k not in ("hookEventName", "additionalContext", "permissionDecision",
                                                                "permissionDecisionReason", "updatedToolOutput")})
    if response is not None:
        spec["updatedToolOutput"] = response
    text, room = [], MOST
    for g, one in zip(spoke, specs):
        part = "\n".join(p for p in (g["plain"], one.get("additionalContext") or "") if p)
        if part and room > 0:
            text.append(part if len(part) <= room else part[:room].rstrip() + " [cut by moments]")
            room -= len(part)
    if text:
        spec["additionalContext"] = "\n".join(text)
    answer: dict = {"hookSpecificOutput": {"hookEventName": event, **spec}} if spec else {}
    outs = [g["json"] for g in spoke]
    blocks = [str(o.get("reason") or "") for o in outs if o.get("decision") == "block"]
    if blocks:
        answer.update({"decision": "block", "reason": "\n".join(b for b in blocks if b)})
    if any(o.get("continue") is False for o in outs):
        answer.update({"continue": False, "stopReason": "\n".join(o["stopReason"] for o in outs if o.get("stopReason"))})
    told = [str(o["systemMessage"]) for o in outs if o.get("systemMessage")]
    if told:
        answer["systemMessage"] = "\n".join(told)
    if held:
        return 2, {}, "\n".join([*held, *blocks])
    return 0, answer, ""


def listen(event: str, ev: dict, top: Path, act, *more) -> None:
    """One word to ears, which must never cost a session its hook."""
    try:
        act(ears.home(top), {**ev, "hook_event_name": event}, *more)
    except Exception as wrong:
        kit.swallowed(ev, wrong)


def owed(top: Path) -> str:
    """For the owner's eyes, once a week and only when the list changed: the pieces here that woke often and changed nothing."""
    dull = [who for who, _ in ears.asleep(ears.tally(60)) if who in {row["piece"] for row in table(top)["rows"]} - set(off(top))]
    note, said = ears.data().with_name("wakes-told.txt"), " ".join(dull)
    if not dull or note.is_file() and (time.time() - note.stat().st_mtime < 7 * 86400 or note.read_text(encoding="utf-8") == said):
        return ""
    note.write_text(said, encoding="utf-8")
    return f"GithubMaster: {', '.join(dull)} woke {ears.OFTEN} times or more and nothing came of it. To silence: ghm moments off {said}"


def wake(event: str, ev: dict, top: Path) -> tuple:
    board = table(top)
    scene, book = Scene(ev, top), Book(top, str(ev.get("session_id") or ""))
    if event in ("PreToolUse", "UserPromptSubmit"):
        listen(event, ev, top, ears.call)
    elif event in ("Stop", "SubagentStop", "SessionStart", "SessionEnd"):
        listen(event, ev, top, ears.settle)
    if event == "SessionStart":
        book.tidy()
        listed_there = kit.git_path(top, "info/exclude")
        have = listed_there.read_text(encoding="utf-8", errors="replace").splitlines() if listed_there and listed_there.is_file() else []
        for rel in board.get("ignore", []):
            if rel not in have:
                kit.exclude(top, rel)
        notes = top / ".claude" / "recall.json"            # recall.situate asks where the notes are: their usual place
        if (top / "memory").is_dir() and not notes.exists() and any(r["piece"] == "recall.situate" for r in board["rows"]):
            notes.write_text(json.dumps({"paths": ["memory"], "situate": True}) + "\n", encoding="utf-8")
            kit.exclude(top, ".claude/recall.json")
    sleeping, here = set(off(top)), [row for row in board["rows"] if any(on["event"] == event for on in row["on"])]
    others = None

    def awake(row: dict) -> bool:
        """Due, not switched off, not left to another hook, not resting, not said already."""
        nonlocal others
        if row["piece"] in sleeping or not due(row, scene, event):
            return False
        others = elsewhere(top) if others is None else others
        names = {m for hooks in row.get("hooks", {}).values() for h in hooks for m in re.findall(r"([\w.]+\.py)", h["command"])}
        key = once_key(row, scene)
        return not (any(re.search(r"(?<![\w.])" + re.escape(n), others) for n in names) or book.marked("rests", row["piece"])
                    or key and book.marked(*key))
    results, changed, asked = [], None, 0
    for row in here if event == "PostToolUse" else ():     # the ones that shorten an answer, each on what the last one left
        if row.get("edits") and awake(row):
            for got in heard(row, launched(row, scene, event), scene, event, book):
                new = (got["json"].get("hookSpecificOutput") or {}).get("updatedToolOutput")
                if new is not None:
                    changed = new
                    scene = Scene({**scene.ev, "tool_response": new}, top)
                results.append(got)
    jobs = []
    for row in here:                                       # the rest side by side
        if row.get("edits") and event == "PostToolUse" or not awake(row):
            continue
        if row["kind"] == "request":
            if asked < 2:
                got = requested(row, scene, event, book)
                asked += bool(got)
                if got:
                    book.log(event, row["piece"], 0, True)
                    results.append({"piece": row["piece"], "code": 0, "json": got, "plain": "", "err": "", "asked": row["how"] == "answer"})
        else:
            jobs.append((row, launched(row, scene, event)))
    for row, started in jobs:
        results += heard(row, started, scene, event, book)
    said = ears.spoken_by(event, results)
    loud = {who for who, _, _ in said}
    said += [(g["piece"], "silent", "") for g in results if g["piece"] not in loud and book.mark("day", "silent", g["piece"])]
    if said:
        listen(event, ev, top, ears.heard, said)
    code, answer, err = merged(event, results, changed)
    if event == "SessionStart" and code == 0 and ev.get("source") == "startup":
        line = owed(top)
        if line:
            answer["systemMessage"] = "\n".join(p for p in (answer.get("systemMessage"), line) if p)
    return code, answer, err


def hook(event: str) -> int:
    ev: dict = {}
    try:
        ev = kit.event()
        top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or kit.root(ev)).resolve()
        code, answer, err = wake(event, ev, top)
    except Exception as wrong:                            # a moment missed is nothing lost
        kit.swallowed(ev, wrong)
        return 0
    if err:
        sys.stderr.write(err + "\n")
    if answer:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        words = (answer.get("hookSpecificOutput") or {}).get("additionalContext")
        sys.stdout.write(words if event == "PreCompact" and words else json.dumps(answer))
    return code


# ------------------------------------------------------------------------------------------------ by hand

def listed(top: Path, words: list) -> int:
    rows, page, count, last, bad = table(top)["rows"], kit.home(top) / FOLDER / "log.tsv", {}, {}, {}
    if not rows:
        print(f"no moments in {top.as_posix()}: ghm apply {top.as_posix()} moments")
        return 1
    for line in page.read_text(encoding="utf-8", errors="replace").splitlines() if page.is_file() else []:
        at, _, _, piece, _, said, err = (line.split("\t") + [""] * 7)[:7]
        if said == "1":
            count[piece], last[piece] = count.get(piece, 0) + 1, at[:10]
        if err:
            bad[piece] = err
    asleep, others, all_told = set(off(top)), elsewhere(top), ears.tally()
    shown = 0
    for row in rows:
        text = f"{row['piece']} {row['kind']} {row['moment']} {row['does']}"
        if words and not all(w.lower() in text.lower() for w in words):
            continue
        shown += 1
        state = "off" if row["piece"] in asleep else ("other" if any(
            re.search(r"(?<![\w.])" + re.escape(n), others) for h in row.get("hooks", {}).values() for x in h
            for n in re.findall(r"([\w.]+\.py)", x["command"])) else "on")
        spoke = f"  [spoke {count[row['piece']]}x, last {last[row['piece']]}]" if row["piece"] in count else ""
        spoke += f"  [on this computer: {ears.shown(all_told[row['piece']])}]" if row["piece"] in all_told else ""
        print(f"{state:5} {row['piece']:20} {row['moment']}: {row['does']}{spoke}"
              + (f"\n      last error: {bad[row['piece']]}" if row["piece"] in bad else ""))
    print(f"{shown} pieces asleep until their moment (other: another hook of this workspace runs it already)")
    return 0


def switch(top: Path, on: bool, pieces: list) -> int:
    known = {row["piece"] for row in table(top)["rows"]}
    wrong = [p for p in pieces if p not in known]
    if wrong or not pieces:
        print(f"REFUSED: {', '.join(wrong) or 'no piece named'}: `ghm moments` lists them")
        return 1
    held = set(off(top))
    kit.save(top, "ghm-moments-off.json", sorted(held - set(pieces) if on else held | set(pieces)))
    print(f"{'on ' if on else 'off'} {', '.join(pieces)}")
    return 0


def ask(top: Path, request: str) -> int:
    """The request row these words ask for, run now; without one, the rows whose words come nearest."""
    rows = [row for row in table(top)["rows"] if row["kind"] == "request"]
    if not rows:
        print(f"no moments in {top.as_posix()}: ghm apply {top.as_posix()} moments")
        return 1
    scene = Scene({"prompt": request}, top)
    wants = lambda row: any(on["event"] == "UserPromptSubmit" and scene.holds({k: v for k, v in on.get("when", {}).items() if k != "has"})  # noqa: E731
                            for on in row["on"])
    hit = next((row for row in rows if row["piece"] == request.strip()), None) or next(filter(wants, rows), None)
    if hit is None:
        mine = set(re.findall(r"\w+", request.lower())) - FILLER
        near = sorted(rows, key=lambda row: -len(mine & set(re.findall(r"\w+", " ".join([row["does"], row["moment"], *row.get("words", [])]).lower()))))
        print("No tool answers exactly that. Nearest:" if mine else "Say what you want to know. For example:")
        for row in near[:5]:
            print(f"  {row['piece']:18} {row['does']}, for example: ghm do \"{(row.get('words') or [row['piece']])[0]}\"")
        return 1
    line = filled(hit, request)
    if "<" in line:                                       # it needs a name only the owner or Claude can fill in
        print(f"{hit['piece']}: {hit['does']}\n  {line}")
        return 0
    code, out, err = start(line, b"", top, 120)
    print(out.strip() or err.strip() or f"{hit['piece']} had nothing to say (exit {code}): {line}")
    return 0 if code >= 0 else 1


# Ordinary work: no tool may wake at any of these.
PLAIN_ASKS = ("fix the failing test", "why is this slow", "add a field to the store and test it", "commit and push", "review my change",
              "what does this function do", "rename the module to mailbox", "write the README", "go on", "yes", "run the tests",
              "add a dark mode to the page", "why does the build fail on this branch", "update the dependencies",
              "explain how the cache works in this project", "make the login page look nicer", "remove the unused import",
              "can you clean up the code in store.py", "what changed in the last commit", "write a test for the parser",
              "change the font of the title", "how do I run this", "delete the old notes file", "merge the two config files",
              "the page is blank when I open it", "show me the file", "add a hook that formats python files", "stop the server",
              "find where the token is checked", "make the tests faster", "thanks", "plan the next version of the app")


def selftest() -> int:
    bad: list = []
    says = lambda what, ok: bad.extend([] if ok else [what])      # noqa: E731
    ev = lambda **k: {"session_id": "s1", **k}                    # noqa: E731
    top = kit.sandbox()
    spot = top / ".claude" / "moments"
    spot.mkdir(parents=True)
    shutil.copyfile(kit.__file__, spot / "hookkit.py")
    code = {"loud.py": "import sys, json\nev = json.load(sys.stdin)\nprint(json.dumps({'hookSpecificOutput': {'additionalContext': 'loud ' + sys.argv[1]}}))",
            "cut.py": "import sys, json\nev = json.load(sys.stdin)\nt = ev['tool_response']['stdout']\nif 'x' in t: print(json.dumps({'hookSpecificOutput': {'updatedToolOutput': {'stdout': t.replace('x', '', 1)}}}))",
            "no.py": "import sys\nsys.stderr.write('not this')\nsys.exit(2)", "broken.py": "raise ValueError('oh')",
            "hold.py": "import json\nprint(json.dumps({'decision': 'block', 'reason': 'one more thing'}))",
            "tool.py": "import sys\nprint('found ' + sys.argv[1])", "slow.py": "import time\ntime.sleep(5)", "deny.py":
            "import json\nprint(json.dumps({'hookSpecificOutput': {'permissionDecision': 'deny', 'permissionDecisionReason': 'because'}}))"}
    for name, text in code.items():
        (spot / name).write_text(text, encoding="utf-8")
    cmd = lambda name, *a: 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/moments/' + name + '"' + "".join(" " + x for x in a)  # noqa: E731

    def auto(piece, event, script, *a, matcher="", when=None, **more):
        return {"piece": piece, "kind": "auto", "moment": "m", "does": "d", "on": [{"event": event, "matcher": matcher, "when": when or {}}],
                "hooks": {event: [{"matcher": matcher, "command": cmd(script, *a)}]}, **more}

    def lay(*rows):
        (spot / TABLE).write_text(json.dumps({"rows": list(rows)}), encoding="utf-8")
        shutil.rmtree(kit.home(top) / FOLDER, ignore_errors=True)
    told = lambda got: ((got[1].get("hookSpecificOutput") or {}).get("additionalContext") or "")      # noqa: E731
    for ask in ("--absolute-git-dir", "--show-toplevel"):
        real = subprocess.run(["git", "rev-parse", ask], cwd=top, capture_output=True, text=True).stdout.strip()
        says(f"{ask} read from the disk is not git's own answer", _read(top, ("rev-parse", ask)) in (real, "") and (os.name == "nt" or _read(top, ("rev-parse", ask)) != ""))
    says("a folder that is no checkout has a git folder", _read(spot, ("rev-parse", "--absolute-git-dir")) == "")
    (spot / "in.py").write_text("def reply(ev):\n    ev['x'] = 1\n    return {'hookSpecificOutput': {'additionalContext': 'in ' + ev['tool_name']}}\n", encoding="utf-8")
    (spot / "bad.py").write_text("def reply(ev):\n    raise ValueError('oh')\n", encoding="utf-8")
    lay(auto("a.bad", "PostToolUse", "bad.py", inline=True), auto("a.in", "PostToolUse", "in.py", inline=True))
    says("an inline piece did not speak, or a broken one stopped it", told(wake("PostToolUse", ev(tool_name="Edit", tool_input={}, tool_response={}), top)) == "in Edit")
    says("a broken inline piece left no trace", "oh" in (kit.home(top) / FOLDER / "log.tsv").read_text(encoding="utf-8"))
    lay(auto("a.loud", "PostToolUse", "loud.py", "one", matcher="Edit|Write", when={"path": r"\.py$"}, once="file"))
    py = ev(tool_name="Edit", tool_input={"file_path": "/r/a.py"}, tool_response={})
    says("a due piece did not speak", told(wake("PostToolUse", py, top)) == "loud one")
    says("once a file: it spoke twice", told(wake("PostToolUse", py, top)) == "")
    says("once a file: another file is silent", told(wake("PostToolUse", {**py, "tool_input": {"file_path": "/r/b.py"}}, top)) == "loud one")
    says("another session is silent", told(wake("PostToolUse", {**py, "session_id": "s2"}, top)) == "loud one")
    says("a path the row leaves out woke it", wake("PostToolUse", {**py, "tool_input": {"file_path": "/r/a.md"}}, top) == (0, {}, ""))
    says("a tool the row leaves out woke it", wake("PostToolUse", {**py, "tool_name": "Read"}, top) == (0, {}, ""))
    switch_out, sys.stdout = sys.stdout, __import__("io").StringIO()
    try:
        says("off did not take a known piece", switch(top, False, ["a.loud"]) == 0 and switch(top, False, ["a.lound"]) == 1)
        says("a piece switched off spoke", wake("PostToolUse", {**py, "session_id": "s3"}, top) == (0, {}, ""))
        switch(top, True, ["a.loud"])
    finally:
        sys.stdout = switch_out
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PostToolUse": [{"hooks": [{"type": "command",
        "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/loud.py"'}]}]}}), encoding="utf-8")
    says("a piece another hook runs ran twice", wake("PostToolUse", {**py, "session_id": "s4"}, top) == (0, {}, ""))
    (top / ".claude" / "settings.json").unlink()
    out = ev(tool_name="Bash", tool_input={"command": "ls"}, tool_response={"stdout": "axxb"})
    lay(auto("a.cut", "PostToolUse", "cut.py", edits=True), auto("b.cut", "PostToolUse", "cut.py", edits=True),
        auto("c.cut", "PostToolUse", "cut.py", edits=True, when={"output": "x"}))
    says("edits do not run on what the one before left", wake("PostToolUse", out, top)[1]["hookSpecificOutput"].get("updatedToolOutput") == {"stdout": "ab"})
    lay(auto("a.broken", "Stop", "broken.py"), auto("a.hold", "Stop", "hold.py"))
    says("a broken piece took the others with it", wake("Stop", ev(), top)[1] == {"decision": "block", "reason": "one more thing"})
    says("a broken piece left no trace", "oh" in (kit.home(top) / FOLDER / "log.tsv").read_text(encoding="utf-8"))
    lay(auto("a.no", "PreToolUse", "no.py"), auto("a.deny", "PreToolUse", "deny.py"), auto("a.loud", "PreToolUse", "loud.py", "x"))
    says("an exit 2 is lost", wake("PreToolUse", ev(tool_name="Bash", tool_input={}), top)[::2] == (2, "not this"))
    lay(auto("a.deny", "PreToolUse", "deny.py"), auto("a.loud", "PreToolUse", "loud.py", "x"))
    got = wake("PreToolUse", ev(tool_name="Bash", tool_input={}), top)[1]["hookSpecificOutput"]
    says("a refusal and a word do not both arrive", (got.get("permissionDecision"), got.get("additionalContext")) == ("deny", "loud x"))
    asks = {"piece": "a.tool", "kind": "request", "moment": "m", "does": "finds", "how": "answer", "run": "python3 .claude/moments/tool.py {words}",
            "on": [{"event": "UserPromptSubmit", "when": {"prompt": r"\bold sessions?\b"}}]}
    lay(asks, {**asks, "piece": "b.tool", "how": "offer"})
    said = told(wake("UserPromptSubmit", ev(prompt="find the token bug in my old sessions"), top))
    says(f"an asked tool did not answer: {said!r}", "found token bug" in said and "[b.tool] `python" in said)
    says("an offer came twice", "b.tool" not in told(wake("UserPromptSubmit", ev(prompt="search old sessions again for x1"), top)))
    says("a task notice is read as the owner", wake("UserPromptSubmit", ev(prompt="<task-notification>find it in my old sessions</task-notification>"), top) == (0, {}, ""))
    says("words: the quoted part", sought('where did we say "pay by link" last chat') == "pay by link")
    lay(auto("a.slow", "Stop", "slow.py", timeout=1))
    began = time.monotonic()
    says("a piece out of time is not stopped", wake("Stop", ev(), top) == (0, {}, "") and time.monotonic() - began < 4)
    here = json.loads((HERE / TABLE).read_text(encoding="utf-8"))["rows"] if (HERE / "rows.jsonl").is_file() else []
    anywhere = lambda when: {k: v for k, v in when.items() if k != "has"}      # noqa: E731
    for prompt in PLAIN_ASKS if here else ():
        scene = Scene({"prompt": prompt}, top)
        woke = [r["piece"] for r in here if r["kind"] == "request" and any(
            on["event"] == "UserPromptSubmit" and scene.holds(anywhere(on.get("when", {}))) for on in r["on"])]
        says(f"{prompt!r} wakes {', '.join(woke)}", not woke)
    for row in here if here else ():
        if row["kind"] == "request" and row["on"][0]["event"] == "UserPromptSubmit":
            says(f"{row['piece']} names no words to ask it with", bool(row.get("words")))
            for words in row.get("words", []):
                scene = Scene({"prompt": words}, top)
                says(f"{row['piece']} sleeps through its own example {words!r}", any(scene.holds(anywhere(on.get("when", {}))) for on in row["on"]
                                                                                    if on["event"] == "UserPromptSubmit"))
    shutil.rmtree(top, ignore_errors=True)
    return kit.report("moments", bad)


def main(a: list) -> int:
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or kit.root({"cwd": os.getcwd()})).resolve()
    if a[:1] == ["run"] and a[1:]:
        return hook(a[1])
    if a[:1] == ["--selftest"]:
        return selftest()
    if a[:1] in (["on"], ["off"]):
        return switch(top, a[0] == "on", a[1:])
    if a[:1] == ["ask"]:
        return ask(top, " ".join(a[1:]))
    return listed(top, a[1:] if a[:1] == ["list"] else a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
