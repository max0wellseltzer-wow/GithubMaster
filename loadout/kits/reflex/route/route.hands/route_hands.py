"""route.hands: the simple jobs Claude does in many turns, each done by code in one command: checked, all or nothing, undoable.

    python .claude/hooks/route_hands.py <chore> <arguments> [then <chore> <arguments>]... [--dry]
    ... list | help <chore> | log | undo [N]
    UserPromptSubmit, SessionStart (startup), PostToolUse (Edit) hook:  python -S -B .claude/hooks/route_hands.py --hook
    python route_hands.py --selftest

A person types `do: replace old_name new_name src`: the hook does it and answers itself, and no model request is made.
A session runs the same command in one Bash call in place of a search, a read and an edit for every file.
What a chore promises (hands_desk.py keeps it): every change is worked out before the first byte is written; a file
closed to sessions, a file that would no longer parse, or a no from one of the workspace's own guards stops all of it;
the files are swapped in together or not at all; `undo` puts them back while nobody has touched them since. A chore
that could be read two ways is refused with its usage line, never guessed. `--dry` does everything but write.
`then` chains chores into one such command: all of them, or none. Paths are from the top of the checkout.

On the events: SessionStart names the command in one line that never changes. PostToolUse (Edit) stays silent until
the same small edit is made in a second file while more files still hold the old text; then it names, once, the one
command that does the rest. UserPromptSubmit answers `do:` prompts only; a `do:` that opens with no chore's name, or
something close to one, goes to the model as it was typed.
The chores: hands_jobs.py (text, JSON, notes, data, small answers), hands_code.py (versions, imports, git, checks),
hands_move.py (move). Standard library only: it runs as `python -S`.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

COMMAND = "python .claude/hooks/route_hands.py"
START = (f"Chores by code, one call each: `{COMMAND} <chore> ...` (all or nothing, `undo`): replace move bump tidy drop-unused toc tables "
         "json-set convert changed message links check rows sum. `list` shows all. Use it before editing file by file.")
FOOTER = '[route.hands: done by code, 0 model tokens. Leave "do:" off to ask the model.]'
LINES, CHARS = 60, 6000                      # the most a command answers: it lands in a session's context
COUNTS, EDITS, MOST_EDITS = "hands-counts.json", "hands-edits.json", 40
SPECIAL = ("undo", "list", "help", "log")


def all_chores() -> dict:
    """The table of chores. Loaded when a chore is asked for, not on every prompt."""
    import hands_code  # noqa: F401  (each registers its chores as it loads)
    import hands_desk
    import hands_jobs  # noqa: F401
    import hands_move  # noqa: F401
    return hands_desk.CHORES


def near_names(word: str) -> list:
    import difflib
    return difflib.get_close_matches(word.lower(), [*all_chores(), *SPECIAL], 3, 0.7)


def cut_answer(text: str) -> str:
    """The answer, cut to size, with control characters written out (a file's bytes must not steer a terminal)."""
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", lambda m: f"\\x{ord(m.group()):02x}", text)
    rows = text.split("\n")
    out = "\n".join(rows[:LINES])[:CHARS]
    return out if len(out) == len(text) else f"{out}\n(cut: the whole answer is {len(rows)} lines, {len(text):,} characters; ask for less)"


def chore_list() -> str:
    rows = [f"{spec['usage']}: {spec['what']}" for spec in all_chores().values()]
    return "\n".join([f"{len(rows)} chores. `--dry` tries without writing; `then` chains; `undo [N]`; `log`; `help <chore>` shows one", *rows])


def count_done(top: Path, names: list, files: int) -> None:
    """How often each chore was done here, for `log`. Never in the way of the answer."""
    try:
        counts = kit.load(top, COUNTS)
        for name in names:
            counts[name] = int(counts.get(name, 0)) + 1
        kit.save(top, COUNTS, {**counts, "files": int(counts.get("files", 0)) + files})
    except (OSError, ValueError, TypeError):
        pass


def done_before(desk) -> str:
    notes, counts = desk.kept_notes(), kit.load(desk.top, COUNTS)
    files = counts.pop("files", 0)
    rows = [f"  {n}  {note['at']}  {len(note['files'])} file(s){'  (undone)' if note['state'] == 'undone' else ''}  {note['did']}" for n, note in notes[:15]]
    total = ", ".join(f"{name} {n}" for name, n in sorted(counts.items(), key=lambda pair: -pair[1]))
    return "\n".join(["commands that changed files, newest first:", *(rows or ["  none"]), f"done here by code: {total or 'nothing yet'}; {files} files changed"])


def perform(top: Path, words: list, session: bool = True, here: Path | None = None) -> tuple:
    """(done, answer) of one command. Whatever goes wrong before the write, nothing was changed."""
    from hands_desk import Desk, Refused, read_words
    chores = all_chores()

    def chore_named(name: str) -> dict:
        if name not in chores:
            near = near_names(name)
            raise Refused(f"there is no chore {name!r}" + (f"; near it: {', '.join(near)}" if near else " (see: list)"))
        return chores[name]
    try:
        cut = words.index("--") if "--" in words else len(words)
        dry = "--dry" in words[:cut]
        words = [w for w in words[:cut] if w != "--dry"] + words[cut:]
        desk = Desk(top, session, dry)
        first = words[0].lower() if words else "list"
        if first in ("list", "--help", "-h") or words == ["help"]:
            return True, chore_list()
        if first == "help":
            return True, "usage: {usage}\n{what}".format(**chore_named(words[1].lower()))
        if first == "log":
            return True, done_before(desk)
        if first == "undo":
            if len(words) > 2 or (len(words) == 2 and not re.fullmatch(r"\d{1,9}", words[1])):
                raise Refused("undo stands alone: undo, or undo <number from log>")
            return True, "HANDS OK: undone: " + desk.take_back(int(words[1]) if len(words) == 2 else None)
        if here and here != top:
            both = [w for w in words[1:] if w not in ("", ".", "..") and not w.startswith(("/", "--")) and (here / w).exists() and (top / w).exists()]
            if both:
                raise Refused(f"{both[0]} is both in {here} and in {top}: run it from {top}, paths are from there")
        parts = [[]]
        for n, word in enumerate(words):                # cut at each `then` that a chore's name follows
            if word == "then" and parts[-1] and words[n + 1:] and words[n + 1] in chores:
                parts.append([])
            else:
                parts[-1].append(word)
        jobs = []
        for name, *rest in parts:                       # every part is understood before the first is begun
            spec = chore_named(name.lower())
            jobs.append((spec, *read_words(spec, rest)))
        for spec, plain, flags in jobs:
            spec["work"](desk, plain, flags)
        todo = desk.changes()
        number = desk.put_down(shlex.join(words))
        count_done(top, [spec["name"] for spec, _, _ in jobs], 0 if dry else len(todo))
        said = cut_answer("\n".join(desk.said))
        if dry:
            return True, f"{said}\nHANDS OK: a dry run, nothing written ({len(todo)} file(s) would change)"
        if number:
            return True, f"{said}\nHANDS OK: {len(todo)} file(s) changed. To take it back: undo {number}"
        return True, said + ("\nHANDS OK: nothing to change" if any(spec["edits"] for spec, _, _ in jobs) else "")
    except Refused as why:
        return False, cut_answer(f"HANDS REFUSED: {why}\nNothing was changed.")


def typed_words(text: str) -> list:
    """A typed line cut as a shell cuts it, but a backslash is a backslash. ValueError for a quote left open."""
    if '"' not in text and "'" not in text:
        text = re.sub("[\u201c\u201d]", '"', text)      # a phone's keyboard makes curly ones
    lex = shlex.shlex(text, posix=True)
    lex.whitespace_split, lex.escape, lex.commenters = True, "", ""
    return list(lex)


def reply(ev: dict) -> dict | None:
    name, typed = ev.get("hook_event_name"), None
    if name == "SessionStart":
        return kit.context(name, START)
    if name == "UserPromptSubmit":
        typed = re.match(r"\s*do:(.*)", kit.prompt(ev), re.S | re.I)
    if not typed and (name != "PostToolUse" or ev.get("tool_name") != "Edit"):
        return None                                     # nearly every prompt: no git is asked
    top = kit.root(ev)
    if not top.is_dir() or not kit.served(top):
        return None
    if typed:
        first = (typed.group(1).split() or ["list"])[0].lower()
        if first not in all_chores() and first not in SPECIAL and not near_names(first):
            return None                                 # `do: the thing we spoke of` is meant for the model
        try:
            answer = perform(top, typed_words(typed.group(1)))[1]
        except ValueError:
            answer = 'HANDS REFUSED: a quote is left open: put text with spaces or an apostrophe between " and "\nNothing was changed.'
        return kit.block(f"{answer}\n{FOOTER}")

    # an Edit: the one command that does the rest, said once, when the same edit is made in a second file and more hold it
    asked = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    old, new, file = asked.get("old_string"), asked.get("new_string"), asked.get("file_path")
    if not all(isinstance(v, str) for v in (old, new, file)) or old == new or len(old.strip()) < 3 or max(len(old), len(new)) > 120 or "\n" in old + new:
        return None
    seen = kit.load(top, EDITS)
    if seen.get("session") != ev.get("session_id") or not isinstance(seen.get("edits"), list):
        seen = {"session": ev.get("session_id"), "edits": []}
    row = next((r for r in seen["edits"] if r["old"] == old and r["new"] == new), None)
    if row is None:
        row = {"old": old, "new": new, "files": [], "said": False}
        seen["edits"] = [*seen["edits"], row][-MOST_EDITS:]
    if file not in row["files"]:
        row["files"] = [*row["files"], file][-5:]
    more = []
    if len(row["files"]) >= 2 and not row["said"]:
        more = [n for n in kit.git(top, "grep", "-l", "-z", "-F", "-I", "--untracked", "-e", old).split("\0") if n]
        row["said"] = bool(more)
    kit.save(top, EDITS, seen)
    if not more:
        return None
    line = shlex.join(["replace", *(["--"] if old.startswith("--") or new.startswith("--") else []), old, new])
    return kit.context(name, f"route.hands: that edit was made in {len(row['files'])} files and {len(more)} more hold the old text. "
                             f"One call does them all: `{COMMAND} {line}` (add files or globs to narrow it, --dry to look first)")


def main(words: list) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    here = Path.cwd().resolve()
    done, answer = perform(kit.root({"cwd": str(here)}).resolve(), words, bool(os.environ.get("CLAUDECODE")), here)
    print(answer)
    return 0 if done else 1


# ---- the proof -----------------------------------------------------------------------------------------------------
PROOF = HERE / "hands_cases.json"            # not copied to a workspace: the selftest is run from GithubMaster


class Ground:
    """A throwaway repository the proof lays files in, runs commands in and looks at."""
    def __init__(self):
        self.top, self.bad = kit.sandbox().resolve(), []

    def lay(self, files: dict) -> dict:
        """The files made exactly these; returns their bytes."""
        for place in self.top.iterdir():
            if place.name != ".git":
                shutil.rmtree(place) if place.is_dir() else place.unlink()
        for name, text in files.items():
            (self.top / name).parent.mkdir(parents=True, exist_ok=True)
            (self.top / name).write_bytes(text.encode("utf-8"))
        return self.held()

    def held(self) -> dict:
        found = (p for p in self.top.rglob("*") if p.is_file())
        return {name: p.read_bytes() for p in found if not (name := p.relative_to(self.top).as_posix()).startswith(".git/")}

    def expect(self, good, what: str) -> None:
        if not good:
            self.bad.append(what)

    def test_chores(self) -> None:
        """Each chore on its own files; and `undo` after each that wrote must bring back every byte."""
        cases = json.loads(PROOF.read_text(encoding="utf-8"))
        for case in cases:
            line, want, after = case["run"], case["says"], case.get("after", {})
            before = self.lay(case.get("files", {}))
            done, answer = perform(self.top, typed_words(line))
            now = self.held()
            self.expect(want in answer and done != want.startswith("REFUSED"), f"{line}: answered {answer!r}, wanted {want!r}")
            self.expect(after or now == before, f"{line}: changed files it should not have")
            for name, text in after.items():
                self.expect(now.get(name) == (None if text is None else text.encode("utf-8")), f"{line}: {name} is {now.get(name)!r}")
            if now != before:
                self.expect(perform(self.top, ["undo"])[0] and self.held() == before, f"{line}: undo did not bring every byte back")
        named = {word for case in cases for word in case["run"].split()} | {"changed", "message", "notes"}
        self.bad += [f"no case proves the chore {name}" for name in all_chores() if name not in named]

    def test_git(self) -> None:
        self.lay({"a.py": "def f():\n    return 1\n\n\nclass C:\n    def m(self):\n        return 1\n", "old.txt": "one\ntwo\nthree\n"})
        kit.git(self.top, "add", "-A")
        kit.git(self.top, "commit", "-q", "-m", "feat: first things")
        self.lay({"a.py": "def g():\n    return 1\n\n\nclass C:\n    def m(self):\n        return 2\n", "new.txt": "one\ntwo\nthree\n"})
        for line, want in (("changed", "a.py (+2 -2): adds g; changes C.m; removes f"), ("changed", "new.txt (new, +3 -0)"), ("message", "Update 3 files"),
                           ("notes", "### Added\n- first things ("), ("changed nobranch", "REFUSED: git knows no 'nobranch'")):
            answer = perform(self.top, line.split())[1]
            self.expect(want in answer, f"{line}: answered {answer!r}, wanted {want!r}")
        kit.git(self.top, "add", "a.py")
        answer = perform(self.top, ["message"])[1]
        self.expect(answer.startswith("Change C.m in a.py"), f"message (staged): {answer!r}")

    def test_promises(self) -> None:
        """A guard's no, a closed file, a file changed under it, a write that breaks halfway, an undo too late."""
        from unittest import mock

        import hands_desk
        top = self.top
        guard = "import json,sys\nc=json.load(sys.stdin)['tool_input']\nif 'BAD' in c['content'] and c['file_path'].endswith('b.txt'): sys.stderr.write('no BAD here'); sys.exit(2)\n"
        row = {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": f'"{sys.executable}" "$CLAUDE_PROJECT_DIR/guard.py"'}]}
        before = self.lay({"a.txt": "one\n", "b.txt": "one\n", "guard.py": guard, "shut/c.txt": "one\n",
                           ".claude/settings.json": json.dumps({"hooks": {"PreToolUse": [row]}, "permissions": {"deny": ["Edit(shut/**)"]}})})
        for words, session, want in ((["replace", "one", "BAD"], True, "no BAD here"), (["append", "shut/c.txt", "x"], True, "keeps it from being edited"),
                                     (["append", ".claude/settings.json", "x"], False, "keeps it from being edited")):
            done, answer = perform(top, words, session)
            self.expect(not done and want in answer and self.held() == before, f"{words} was not stopped whole: {answer!r}")
        done, answer = perform(top, ["replace", "one", "fine", "a.txt", "b.txt"])
        self.expect(done, f"a guard with nothing against it stopped the work: {answer!r}")
        (top / "a.txt").write_text("mine\n", encoding="utf-8")
        late = self.held()
        self.expect(not perform(top, ["undo"])[0] and self.held() == late, "undo went over a later change")

        before, whole = self.lay({"a.txt": "one\n", "b.txt": "one\n", "c.txt": "one\n"}), hands_desk.put_bytes

        def full_disk(where, rel, data):
            if rel == "c.txt" and data == b"two\n":
                raise OSError("disk full")
            whole(where, rel, data)
        with mock.patch.object(hands_desk, "put_bytes", full_disk):
            done, answer = perform(top, ["replace", "one", "two"])
        self.expect(not done and self.held() == before and "every file was put back" in answer, f"a write that broke halfway left files changed: {answer!r}")
        desk = hands_desk.Desk(top)
        desk.write("a.txt", desk.text("a.txt") + "x")
        (top / "a.txt").write_text("under it\n", encoding="utf-8")
        try:
            desk.put_down("t")
            self.bad.append("a file changed while it ran was written over")
        except hands_desk.Refused:
            pass
        if os.name != "nt":
            os.chmod(top / "b.txt", 0o755)
            (top / "l.txt").symlink_to(top / "b.txt")
            perform(top, ["replace", "one", "two"])
            self.expect((top / "b.txt").stat().st_mode & 0o777 == 0o755, "a file's mode was lost")
            self.expect(not perform(top, ["append", "l.txt", "x"])[0] and (top / "l.txt").is_symlink(), "a link was written through or replaced")

    def test_hook(self) -> None:
        def answer(name: str, **more):
            return reply({"hook_event_name": name, "cwd": str(self.top), "session_id": "s", **more})
        self.lay({f"{n}.txt": "the total_sum\n" for n in "abcd"})
        for text in ("hello", "redo: x", "do: the thing we spoke of", "please do: tidy", "<task-notification>do: tidy</task-notification>"):
            self.expect(answer("UserPromptSubmit", prompt=text) is None, f"answered {text!r}, which is the model's")
        for text, want in (("do: replace 'the total_sum' \"a sum\" a.txt", "HANDS OK"), ("DO: undo", "undone"), ("do: replace \u201cthe total_sum\u201d x b.txt --dry", "a dry run"),
                           ("do: replace don't x", "a quote is left open"), ("do: tidyy", "near it: tidy"), ("do:", "chores.")):
            got = answer("UserPromptSubmit", prompt=text) or {}
            self.expect(got.get("decision") == "block" and want in got.get("reason", "") and got["reason"].endswith(FOOTER), f"{text!r}: {got}")
        start = answer("SessionStart", source="startup")["hookSpecificOutput"]["additionalContext"]
        self.expect(len(start.encode()) <= 330, f"the start line is {len(start.encode())} bytes")
        self.bad += [f"the start line names {n!r}, which is no chore" for n in start.split("): ")[1].split(".")[0].split() if n not in all_chores()]
        for file, old, speaks in (("a", "total_sum", False), ("a", "total_sum", False), ("b", "total_sum", True), ("c", "total_sum", False), ("a", "gone text", False), ("b", "gone text", False)):
            said = answer("PostToolUse", tool_name="Edit", tool_input={"file_path": str(self.top / f"{file}.txt"), "old_string": old, "new_string": "grand_total"})
            self.expect(("replace total_sum grand_total`" in str(said)) if speaks else said is None, f"after the edit of {old!r} in {file}.txt: {said}")


def selftest() -> int:
    os.environ.pop("CLAUDE_PROJECT_DIR", None)          # the throwaway repository is the project here
    ground = Ground()
    try:
        ground.test_chores()
        ground.test_git()
        ground.test_promises()
        ground.test_hook()
    finally:
        shutil.rmtree(ground.top, ignore_errors=True)
    return kit.report("route.hands", ground.bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:])) if sys.argv[1:2] != ["--hook"] else kit.run(reply)
