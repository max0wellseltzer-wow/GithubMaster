"""hands_desk: the desk every chore of route.hands works on. Edits are made on paper first and put on disk together.

A chore reads and writes through a Desk. Nothing reaches the disk until every chore of the command has finished; then
put_down() asks, of every changed file, before the first byte is written:
  - is it a plain file inside the checkout, not a link, not in .git, and open to sessions (the settings' Edit and
    Write deny rules, config/do-not-edit.txt, the settings files and files that hold secrets are closed)?
  - does it still parse, when it parsed before (Python, JSON, TOML)? a new one must parse
  - when a session asks (not the owner): do the workspace's own PreToolUse hooks allow this very Write?
  - is it still, byte for byte, the file that was read?
One no, and nothing is written. Then the old bytes are kept in the git folder (hands/<n>/), each file is swapped in
whole, read back, and on any error every file is put back. take_back() undoes a kept command, only while each file is
still as the command left it.
Standard library only; hookkit is its neighbour (route_hands.py puts it on the path).
"""

from __future__ import annotations

import ast
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib
import warnings
from pathlib import Path

import hookkit as kit

MOST_FILES, MOST_BYTES, KEPT = 300, 2_000_000, 30       # files one command may change; bytes of a file it reads; commands kept
GUARD_SECONDS = 60
SECRET = re.compile(r"(^|/)(\.env(\.(?!example$|sample$|template$)[^/]*)?|[^/]*\.(pem|key|p12|pfx)|id_(rsa|dsa|ecdsa|ed25519)|\.netrc|\.npmrc|\.pypirc|"
                    r"credentials(\.json)?)$", re.I)
MADE = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|uv\.lock|Cargo\.lock|[^/]*\.min\.(js|css)|[^/]*\.map)$")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}
CHORES: dict = {}


class Refused(Exception):
    """A chore that will not be done, with the reason a person reads. Nothing was changed."""


def chore(name: str, usage: str, what: str, least: int = 0, most: int | None = None, flags: dict | None = None, edits: bool = False):
    """Registers a chore. `flags` maps a flag to True (it takes a value) or False (it is a switch)."""
    def keep(work):
        CHORES[name] = {"name": name, "usage": f"{name} {usage}".strip(), "what": what, "least": least,
                        "most": most, "flags": flags or {}, "edits": edits, "work": work}
        return work
    return keep


def glob_pattern(glob: str) -> re.Pattern:
    """A glob as git and Claude Code's rules write it: `*` stays in one folder, `**` crosses them, a pattern with no
    `/` is a name at any depth, and a folder stands for everything in it."""
    glob = glob.removeprefix("./")
    anywhere, glob = "/" not in glob.rstrip("/"), glob.strip("/")
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] in "*?":
            out, i = out + ("[^/]*" if glob[i] == "*" else "[^/]"), i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(("(?:.*/)?" if anywhere else "") + out + "(?:/.*)?", re.S)


def parse_fault(rel: str, data: bytes) -> str | None:
    """Why this file does not parse; "" when it does; None for a kind that is not checked here."""
    kind = Path(rel).suffix.lower()
    if kind not in (".py", ".json", ".toml"):
        return None
    try:
        text = data.decode("utf-8-sig")
        if kind == ".py":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ast.parse(text)
        elif kind == ".json":
            json.loads(text)
        else:
            tomllib.loads(text)
    except (ValueError, SyntaxError, RecursionError, MemoryError) as err:
        return f"line {err.lineno}: {err.msg}" if isinstance(err, SyntaxError) else str(err)[:160]
    return ""


def bytes_sum(data: bytes | None) -> str | None:
    return None if data is None else hashlib.sha256(data).hexdigest()


class Desk:
    def __init__(self, top: Path, session: bool = True, dry: bool = False):
        self.top, self.session, self.dry = Path(top).resolve(), session, dry
        self.old: dict = {}            # rel -> the bytes on disk when it was first read (None: no such file)
        self.new: dict = {}            # rel -> the bytes it will hold (None: deleted)
        self.said: list = []           # what the chores have to say
        self.left: list = []           # closed files a chore passed over
        self._names, self._closed = None, None

    # ---- which files there are, and which are closed
    def names(self) -> list:
        if self._names is None:
            found = kit.git(self.top, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
            if found or self.in_git():
                names = {n for n in found.split("\0") if n}
            else:
                names = set()
                for folder, dirs, files in os.walk(self.top):
                    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                    names |= {(Path(folder) / f).relative_to(self.top).as_posix() for f in files}
            self._names = {n for n in names if (self.top / n).is_file() and not (self.top / n).is_symlink()}
        gone = {n for n, data in self.new.items() if data is None}
        return sorted((self._names | {n for n, data in self.new.items() if data is not None}) - gone)

    def tracked(self) -> list:
        return [n for n in kit.git(self.top, "ls-files", "-z").split("\0") if n]

    def in_git(self) -> bool:
        return bool(kit.git(self.top, "rev-parse", "--show-toplevel").strip())

    def rules(self) -> dict:
        """{"Read": [...], "Edit": [...]}: the globs the workspace closes to its sessions."""
        if self._closed is None:
            out: dict = {"Read": [], "Edit": [".claude/settings.json", ".claude/settings.local.json"]}
            for name in (self.top / ".claude" / "settings.json", self.top / ".claude" / "settings.local.json", Path.home() / ".claude" / "settings.json"):
                try:
                    deny = json.loads(name.read_text(encoding="utf-8-sig"))["permissions"]["deny"]
                except (OSError, ValueError, KeyError, TypeError):
                    continue
                for rule in deny if isinstance(deny, list) else []:
                    found = re.fullmatch(r"(Read|Edit|Write)\((.+)\)", str(rule))
                    if found and not found.group(2).startswith(("//", "~")):
                        out["Read" if found.group(1) == "Read" else "Edit"].append(found.group(2))
            try:
                lines = (self.top / "config" / "do-not-edit.txt").read_text(encoding="utf-8").splitlines()
                out["Edit"] += ["config/do-not-edit.txt"] + [x.strip() for x in lines if x.strip() and not x.lstrip().startswith("#")]
            except OSError:
                pass
            self._closed = {kind: [glob_pattern(g) for g in globs] for kind, globs in out.items()}
        return self._closed

    def closed(self, rel: str, edit: bool = False) -> str:
        """Why this path may not be read (or, with edit, changed); "" when it may."""
        if ".git" in rel.split("/"):
            return "it is git's own"
        if SECRET.search(rel):
            return "it may hold secrets"
        rules = self.rules()
        if any(p.fullmatch(rel) for p in rules["Read"]):
            return "this workspace's settings close it to sessions"
        if edit and any(p.fullmatch(rel) for p in rules["Edit"]):
            return "this workspace keeps it from being edited (settings deny rule or config/do-not-edit.txt)"
        return ""

    def path(self, name: str) -> str:
        """A path as given, from the top of the checkout, in one spelling; Refused when it leads out."""
        raw = str(name).replace("\\", "/")
        whole = os.path.normpath(self.top / raw)
        try:
            rel = Path(whole).relative_to(self.top).as_posix()
            Path(whole).parent.resolve().relative_to(self.top)
        except (ValueError, OSError, RuntimeError):
            raise Refused(f"{name} is outside this checkout ({self.top})") from None
        if rel == ".":
            raise Refused("that is the whole checkout: name a file or a folder in it")
        return rel

    def pick(self, globs, edit: bool = False, made: bool = False) -> list:
        """The files the globs name (none given: every file). A glob that names no file is refused: it is a typo far
        more often than a wish. Closed files are passed over in a sweep, refused when named outright. An edit does not
        sweep .claude/ along (the workspace's own tools are copies there): a glob that starts with .claude reaches it."""
        names, out = self.names(), {}
        have = set(names)
        for glob in globs or ["**"]:
            plain = glob.replace("\\", "/").removeprefix("./")
            exact = plain in have
            hits = [plain] if exact else [n for n in names if glob_pattern(plain).fullmatch(n)] if plain not in ("", ".") else names
            if not hits:
                raise Refused(f"{glob!r} names no file here (paths are from {self.top})")
            for n in hits:
                why = self.closed(n, edit)
                if edit and not why and not exact and n.startswith(".claude/") and not plain.startswith(".claude"):
                    why = "it is a tool of the workspace"
                if why and exact:
                    raise Refused(f"{n}: {why}")
                if why:
                    self.left.append(n)
                elif exact or made or not MADE.search(n):
                    out[n] = True
        return sorted(out)

    def changed_names(self) -> list:
        """The files that differ from the last commit, new ones too."""
        listed = kit.git(self.top, "diff", "--name-only", "-z", "HEAD").split("\0") + \
            kit.git(self.top, "ls-files", "-z", "--others", "--exclude-standard").split("\0") + list(self.new)
        have = set(self.names())
        return sorted({n for n in listed if n in have and not self.closed(n)})

    # ---- reading and writing on paper
    def bytes(self, rel: str) -> bytes | None:
        if rel in self.new:
            return self.new[rel]
        if rel not in self.old:
            place = self.top / rel
            try:
                if place.is_symlink():
                    raise Refused(f"{rel} is a link: name the file it points to")
                self.old[rel] = place.read_bytes() if place.is_file() else None
            except OSError as err:
                raise Refused(f"{rel} could not be read: {err.strerror}") from None
        return self.old[rel]

    def text(self, rel: str) -> str:
        """The file's text, its line ends kept. Refused when there is none, or it is not UTF-8 text."""
        why = self.closed(rel)
        if why:
            raise Refused(f"{rel}: {why}")
        data = self.bytes(rel)
        if data is None:
            raise Refused(f"there is no file {rel} (paths are from {self.top})")
        if len(data) > MOST_BYTES * 25:
            raise Refused(f"{rel} is {len(data):,} bytes: too big for a chore")
        try:
            if b"\0" in data[:8192]:
                raise ValueError
            return data.decode("utf-8")
        except ValueError:
            raise Refused(f"{rel} is not UTF-8 text") from None

    def texts(self, globs, edit: bool = False):
        """(rel, text) of every text file the globs name; what is no text, or over 2 MB in a sweep, is passed over."""
        named = {g.replace("\\", "/").removeprefix("./") for g in globs or []}
        for rel in self.pick(globs, edit):
            data = self.bytes(rel)
            if data is None or (len(data) > MOST_BYTES and rel not in named):
                continue
            try:
                yield rel, self.text(rel)
            except Refused:
                if rel in named:
                    raise

    def write(self, rel: str, text: str | bytes) -> None:
        why = self.closed(rel, edit=True)
        if why:
            raise Refused(f"{rel}: {why}")
        self.bytes(rel)
        self.new[rel] = text if isinstance(text, bytes) else text.encode("utf-8")

    def delete(self, rel: str) -> None:
        self.write(rel, b"")
        self.new[rel] = None

    def say(self, line: str) -> None:
        self.said.append(line)

    # ---- the disk
    def changes(self) -> dict:
        return {rel: (self.old.get(rel), data) for rel, data in sorted(self.new.items()) if self.old.get(rel) != data}

    def put_down(self, label: str) -> int:
        """Every change checked, then written together. Returns the kept command's number (0: nothing to keep)."""
        todo = self.changes()
        if not todo:
            return 0
        if not self.in_git():
            raise Refused("edits need a git repository here (undo is kept in its git folder); run: git init")
        if len(todo) > MOST_FILES:
            raise Refused(f"this would change {len(todo)} files, over the limit of {MOST_FILES}: name a folder or a narrower pattern")
        for rel, (old, new) in todo.items():
            self.path(rel)
            why = self.closed(rel, edit=True)
            if why:
                raise Refused(f"{rel}: {why}")
            if old is None and (self.top / rel).exists():
                raise Refused(f"{rel} is there already and is no plain file")
            if new is not None and (fault := parse_fault(rel, new)) and (old is None or parse_fault(rel, old) == ""):
                raise Refused(f"{rel} would no longer parse ({fault})")
        if self.session:
            self.ask_guards(todo)
        if self.dry:
            return 0
        return self.swap(todo, label)

    def ask_guards(self, todo: dict) -> None:
        """The workspace's own PreToolUse hooks are shown each change as the Write it is. A deny or an ask is a no, in
        the guard's words: a chore is no way round a guard. A hook that breaks counts as silent, as in Claude Code."""
        rows = [r for r in kit.hooks_in_force(self.top, "PreToolUse") if r.get("source") != "switchboard.json"]
        rows = [r for r in rows if not r["matcher"] or r["matcher"] == "*" or _matches(r["matcher"], "Write")]
        env, shell = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.top)}, shutil.which("bash") or shutil.which("sh")

        def ask(row: dict, rel: str, new: bytes) -> str:
            event = {"hook_event_name": "PreToolUse", "session_id": "route-hands", "transcript_path": "", "cwd": str(self.top), "tool_name": "Write",
                     "tool_input": {"file_path": str(self.top / rel), "content": new.decode("utf-8", "replace")}}
            try:
                done = subprocess.run([shell, "-c", row["command"]] if shell else row["command"], shell=not shell, input=json.dumps(event), capture_output=True, text=True, encoding="utf-8",
                                      errors="replace", cwd=str(self.top), env=env, timeout=GUARD_SECONDS)
            except (OSError, subprocess.SubprocessError):
                return f"{rel}: a guard of this workspace gave no answer in {GUARD_SECONDS} s, so nothing is written"
            if done.returncode == 2:
                return f"{rel}: a guard of this workspace says no: {done.stderr.strip()[:600]}"
            try:
                said = json.loads(done.stdout)
                own = said.get("hookSpecificOutput") or {}
            except (ValueError, AttributeError):
                return ""
            verdict = own.get("permissionDecision") or {"block": "deny"}.get(said.get("decision"), "")
            if verdict in ("deny", "ask"):
                return f"{rel}: a guard of this workspace says {'no' if verdict == 'deny' else 'ask the owner first'}: " + \
                    str(own.get("permissionDecisionReason") or said.get("reason") or "")[:600]
            return ""
        jobs = [(row, rel, new) for rel, (_, new) in todo.items() if new is not None for row in rows]
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            for no in pool.map(lambda job: ask(*job), jobs):
                if no:
                    raise Refused(no)

    def swap(self, todo: dict, label: str) -> int:
        store = kit.own_home(self.top) / "hands"
        store.mkdir(parents=True, exist_ok=True)
        number = max((int(p.name) for p in store.iterdir() if p.name.isdigit()), default=0) + 1
        while True:                                       # two sessions in one checkout: each takes a number of its own
            try:
                (store / str(number)).mkdir()
                break
            except FileExistsError:
                number += 1
        kept = store / str(number)
        rows = []
        for n, (rel, (old, new)) in enumerate(todo.items()):
            if old is not None:
                (kept / f"{n}.old").write_bytes(old)
            rows.append({"path": rel, "old": bytes_sum(old), "new": bytes_sum(new), "copy": n})
        note = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "did": label[:400], "files": rows, "state": "done"}
        (kept / "note.json").write_text(json.dumps(note, indent=1), encoding="utf-8")
        try:
            self.lay(todo)
        except BaseException:
            shutil.rmtree(kept, ignore_errors=True)
            raise
        for old_one in sorted((p for p in store.iterdir() if p.name.isdigit()), key=lambda p: int(p.name))[:-KEPT]:
            shutil.rmtree(old_one, ignore_errors=True)
        return number

    def lay(self, todo: dict) -> None:
        """The bytes on disk, all of them or none: {rel: (what must be there now, what will be)}."""
        def now(rel: str) -> bytes | None:
            place = self.top / rel
            return place.read_bytes() if place.is_file() and not place.is_symlink() else None
        moved = [rel for rel, (old, _) in todo.items() if now(rel) != old]
        if moved:
            raise Refused(f"{moved[0]} changed on disk while this ran: run it again")
        done = []
        try:
            for rel, (_, new) in todo.items():
                done.append(rel)
                put_bytes(self.top, rel, new)
                if now(rel) != new:
                    raise OSError(f"{rel} did not read back as written")
        except BaseException as err:
            stuck = []
            for rel in reversed(done):
                try:
                    put_bytes(self.top, rel, todo[rel][0])
                except OSError:
                    stuck.append(rel)
            raise Refused(f"writing failed ({err}); " + (f"NOT put back: {', '.join(stuck)}" if stuck else "every file was put back")) from err

    def kept_notes(self) -> list:
        """[(number, note)] of the commands that can still be named, newest first."""
        out = []
        try:
            store = kit.own_home(self.top) / "hands"
            for place in store.iterdir():
                if place.name.isdigit():
                    try:
                        out.append((int(place.name), json.loads((place / "note.json").read_text(encoding="utf-8"))))
                    except (OSError, ValueError):
                        continue
        except OSError:
            pass
        return sorted(out, key=lambda row: -row[0])

    def take_back(self, number: int | None = None) -> str:
        notes = [row for row in self.kept_notes() if row[1].get("state") == "done" and (number is None or row[0] == number)]
        if not notes:
            raise Refused("there is nothing to undo" if number is None else f"command {number} is not kept, or is undone already (see: log)")
        number, note = notes[0]
        kept, todo = kit.own_home(self.top) / "hands" / str(number), {}
        for row in note["files"]:
            place = self.top / row["path"]
            now = place.read_bytes() if place.is_file() else None
            if bytes_sum(now) != row["new"]:
                raise Refused(f"{row['path']} was changed after command {number}: undoing would lose that. Nothing was undone")
            old = (kept / f"{row['copy']}.old").read_bytes() if row["old"] is not None else None
            if bytes_sum(old) != row["old"]:
                raise Refused(f"the kept copy of {row['path']} is damaged. Nothing was undone")
            todo[row["path"]] = (now, old)
        if self.session:
            self.ask_guards(todo)
        if not self.dry:
            self.lay(todo)
            note["state"] = "undone"
            (kept / "note.json").write_text(json.dumps(note, indent=1), encoding="utf-8")
        return f"command {number} ({note['did']}): {len(todo)} file(s) {'would be ' if self.dry else ''}back as they were"


def _matches(matcher: str, tool: str) -> bool:
    try:
        return bool(re.fullmatch(matcher, tool))
    except re.error:
        return True                                      # a matcher nobody can read: ask that hook too


def put_bytes(top: Path, rel: str, data: bytes | None) -> None:
    """One file swapped in whole, its mode kept; None takes it away, and the folders it leaves empty."""
    place = top / rel
    if data is None:
        place.unlink(missing_ok=True)
        for folder in place.parents:
            if folder == top:
                break
            try:
                folder.rmdir()
            except OSError:
                break
        return
    place.parent.mkdir(parents=True, exist_ok=True)
    side = place.with_name(f".{place.name}.hands-{os.getpid()}")
    try:
        side.write_bytes(data)
        if place.exists():
            os.chmod(side, place.stat().st_mode & 0o7777)
        os.replace(side, place)
    finally:
        side.unlink(missing_ok=True)


def read_words(spec: dict, words: list) -> tuple:
    """(the plain arguments, {flag: value or True}) of one chore; Refused, with its usage, for anything else."""
    plain, flags, literal, i = [], {}, False, 0
    usage = f"\nusage: {spec['usage']}"
    while i < len(words):
        word = words[i]
        i += 1
        if literal or not word.startswith("--"):
            plain.append(word)
        elif word == "--":
            literal = True
        else:
            name, eq, value = word[2:].partition("=")
            if name not in spec["flags"]:
                raise Refused(f"{spec['name']} has no flag --{name} (text that starts with -- goes after a lone --){usage}")
            if spec["flags"][name]:
                if not eq:
                    if i >= len(words):
                        raise Refused(f"--{name} needs a value{usage}")
                    value, i = words[i], i + 1
                flags[name] = value
            elif eq:
                raise Refused(f"--{name} takes no value{usage}")
            else:
                flags[name] = True
    if len(plain) < spec["least"] or (spec["most"] is not None and len(plain) > spec["most"]):
        raise Refused(f"{spec['name']} was given {len(plain)} argument(s) (quote one that holds spaces){usage}")
    return plain, flags


def whole_flag(flags: dict, name: str, least: int = 0) -> int | None:
    """A flag that must be a whole number, or None when it was not given."""
    if name not in flags:
        return None
    if not re.fullmatch(r"[0-9]{1,9}", flags[name]) or int(flags[name]) < least:
        raise Refused(f"--{name} needs a whole number of {least} or more, not {flags[name]!r}")
    return int(flags[name])


if __name__ == "__main__":
    sys.exit("hands_desk.py is a part of route.hands: run route_hands.py")
