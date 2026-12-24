"""ghm-find's parity cases: events that reach every branch of each ported hook. parity.py loads CASES from here.

read_outline is not ported (it outlines Python files with Python's own parser, ast), so it has no case.
again.py reads a folder of transcripts: both sides read the same folder (built in the system temp folder, the same
bytes for both), so its cache file, named after the folder, has the same name on both sides. again.py marks a
session it has answered with an empty file; the last step writes JSON into those marks on both sides alike, so
parity's state reader (JSON only) can compare which sessions were marked.
"""

from __future__ import annotations

import json
import os
import subprocess
import shutil
import tempfile
import time
from pathlib import Path

from parity import POSIX, git


def tmp(top: Path) -> Path:
    """The temp folder parity gives this side's hooks (TMPDIR)."""
    return top.parent / (top.name + "-tmp")


# ---- coupling.git ------------------------------------------------------------------------------------------
def coupled(top: Path) -> None:
    """Commits where a.py and b.py, and a.py and c.py, change together; one 31-file commit that must be ignored."""
    rounds = [("a.py", "b.py", "c.py"), ("a.py", "b.py", "c.py"), ("a.py", "b.py"), ("a.py", "d.py"),
              ("a.py", "b.py", *[f"w/f{n}.txt" for n in range(29)]), ("a.py", "c.py")]
    (top / "w").mkdir()
    for n, names in enumerate(rounds):
        for name in names:
            (top / name).write_text(f"{n} {name}\n", encoding="utf-8")
        git(top, "add", *names)
        git(top, "commit", "-qm", f"round {n}")


def touched(p: str, sid="s1", **more) -> dict:
    return {"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": sid,
            "tool_input": {"file_path": p, "old_string": "x", "new_string": "y"}, **more}


def coupling_events(t: Path) -> list:
    def recommit():
        for name in ("a.py", "b.py"):
            (t / name).write_text("again\n", encoding="utf-8")
        git(t, "add", "a.py", "b.py")
        git(t, "commit", "-qm", "together again")
    return [touched(str(t / "a.py")), touched(str(t / "a.py")), touched(str(t / "b.py")), touched(str(t / "d.py")),
            touched(str(t / "a.py"), "s2"), touched("c.py"), touched("/etc/hosts"), touched(str(t)),
            {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {}},
            {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": "a.py"},
            {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": 5}},
            touched(str(t / "b.py"), None), recommit, touched(str(t / "a.py"), "s3"),
            *[touched(str(t / "d.py"), f"x{n}") for n in range(22)], touched(str(t / "d.py"), "x0"),
            *([touched(str(t / "a.a\0bpy"), "s9"), touched(str(t / "a\udfff.py"), "s9"),   # paths Python cannot use
               touched(str(t / "a.py") + "/", "s8")] if POSIX else [])]                   # Path("a.py/") is a.py (fuzz)


# ---- recent.files ------------------------------------------------------------------------------------------
def aged(top: Path) -> None:
    """Files of many ages, ones it must skip (scratch/out, .scratch/out by Python's lstrip, node_modules ...), a tie."""
    now = time.time()
    for name, age in [("old.txt", 3.5 * 86400), ("hours.md", 5.5 * 3600), ("mins.py", 10.5 * 60), ("new.txt", 0),
                      ("docs/deep/x.txt", 2 * 86400 + 100), ("scratch/out/skip.txt", 0), ("scratch/keep.txt", 0),
                      (".scratch/out/quirk.txt", 0), ("node_modules/m.js", 0), ("__pycache__/c.pyc", 0),
                      ("graphify-out/g.json", 0), ("sub/node_modules/n.js", 0), (".hidden/h.txt", 7 * 86400),
                      ("tie1.txt", 4 * 3600), ("tie2.txt", 4 * 3600)]:
        path = top / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")
        os.utime(path, (now - age, now - age))


def aged_hot(top: Path) -> None:
    """aged(), and commits: one file in three of them, two in two (a tie, one with a space and an accent), one since
    deleted, one in a single commit."""
    aged(top)
    for n, names in enumerate((["hot.py", "gone.py"], ["b.txt", "caf\u00e9 x.md"], ["hot.py", "gone.py", "b.txt"], ["hot.py", "caf\u00e9 x.md"])):
        for name in names:
            (top / name).write_text("x" * (n + 1), encoding="utf-8")      # a new size: git trusts an unchanged time
            os.utime(top / name, (time.time() - 9 * 86400,) * 2)
        for ask in (["add", "--", *names], ["commit", "-q", "--no-verify", "-m", f"c{n}"]):
            subprocess.run(["git", "-C", str(top), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                            "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", *ask], check=True, capture_output=True)
    (top / "gone.py").unlink()


def recent_events(t: Path) -> list:
    return [{"hook_event_name": "SessionStart", "source": "startup"},
            {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(t / "docs")},
            {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(tmp(t))},
            *[{"hook_event_name": "SessionStart", "source": "startup", "cwd": no} for no in (0, -0.0)]]   # "." (fuzz)


# ---- reads.once --------------------------------------------------------------------------------------------
BIG = "a line of text that repeats\n" * 20
BIG2 = "another line, other bytes\n" * 20


def read(path, content=BIG, sid="s1", lines: object = 20, ask: object = None, keep_path=True, **more) -> dict:
    file = {"filePath": path, "content": content, "numLines": lines, "startLine": 1, "totalLines": 20}
    if not keep_path:
        del file["filePath"]
    if lines is ...:
        del file["numLines"]
    return {"hook_event_name": "PostToolUse", "tool_name": "Read", "session_id": sid,
            "tool_input": {"file_path": path} if ask is None else ask,
            "tool_response": {"type": "text", "file": file}, **more}


def read_once_events(t: Path) -> list:
    a = str(t / "a.txt")
    def garbage():
        (tmp(t) / "ghm-read-once").mkdir(parents=True, exist_ok=True)
        (tmp(t) / "ghm-read-once" / "s5").write_text("not json", encoding="utf-8")
    return [read(a), read(a), read(a, lines=...), read(a, BIG2), read(a, BIG2, lines=None), read(a, "small"),
            read(a, "small"), read(a, agent_id="ag1"), read(a, agent_id="ag1"),
            read(a, ask={"file_path": a, "offset": 1.0, "limit": 5}), read(a, ask={"file_path": a, "offset": 1.0, "limit": 5}),
            read(a, ask={"file_path": a, "offset": "10"}), read(str(t / "é ü.txt")), read(str(t / "é ü.txt")),
            read(a, keep_path=False, ask={"file_path": str(t / "b.txt")}),
            read(a, keep_path=False, ask={"file_path": str(t / "b.txt")}),
            read(a, keep_path=False, ask={}), read(a, keep_path=False, ask={}),
            {**read(a), "tool_name": "Grep"}, {**read(a), "tool_response": {"type": "image", "file": {}}},
            {**read(a), "tool_response": {"type": "text", "file": "x"}},
            {**read(a), "tool_response": {"type": "text", "file": {"content": 5}}}, read(a, ask="a.txt"),
            {"hook_event_name": "SessionStart", "source": "startup"}, read(a),
            {"hook_event_name": "SessionStart", "source": "compact"}, read(a), read(a),
            {"hook_event_name": "PreCompact"}, read(a, sid="s2"), read(a, sid="s2"), read(a, sid="a/b c"),
            read(a, sid="a/b c"), garbage, read(a, sid="s5"), read(a, sid="s5"), read(a, sid=None),
            # hashed and measured as .encode("utf-8", "replace"): a lone surrogate is one "?" (fuzz, 2026-12-13)
            read(a, "\ud800", sid="s6"), read(a, "\ud800" + BIG[:398] + "\udfff", sid="s7"),
            read(a, "\ud800" + BIG[:398] + "\udfff", sid="s7"),
            # a change of at most 3 lines is given as a unified diff (reads.since, folded 2026-12-18); more passes whole
            read(a, ROWS, sid="s8"), read(a, ROWS.replace("row 7\n", "seven\n"), sid="s8"),
            read(a, ROWS.replace("row 7\n", "seven\n").replace("row 0\n", "zero\n"), sid="s8"),
            read(a, ROWS.replace("row 199\n", "last\n"), sid="s8"),
            read(a, ROWS.replace("row 9", "nine").replace("row 5", "five"), sid="s8"),
            read(a, ROWS + "tail", sid="s8"), read(a, ROWS, sid="s8"),
            read(str(t / "x" / ".." / "a.txt"), ROWS, sid="s8"),
            # repetitive lines: where a prefix-and-suffix shortcut and difflib pair lines differently
            read(a, REPEAT, sid="s9"), read(a, REPEAT.replace("y\nx\n", "y\nz\nx\n", 1), sid="s9"),
            read(a, REPEAT.replace("x\nx\n", "x\n", 2), sid="s9"), read(a, "\n" * 250 + "a\n", sid="s10"),
            read(a, "\n" * 120 + "b\n" + "\n" * 130 + "a\n", sid="s10"), read(a, "---\n" * 150, sid="s11"),
            read(a, "---\n" * 149 + "--x\n", sid="s11"),
            *read_once_diffs(t)]


REPEAT = "".join(("x\n", "y\n", "x\n", "x\n", "\n")[n % 5] for n in range(300))


ROWS = "".join(f"row {n}\n" for n in range(200))


def read_once_diffs(t: Path) -> list:
    """Changed re-reads: the diff difflib.unified_diff gives (3 lines or fewer moved), the realpath key, the kept text."""
    import random
    rng = random.Random(20261218)
    d, e = str(t / "d.txt"), str(t / "e.txt")
    rows = [f"row {n}\n" for n in range(60)]
    def one(lines, sid="d1", path=d, **more):
        return read(path, "".join(lines), sid=sid, **more)
    def swap(lines, at, *put):
        return lines[:at] + list(put) + lines[at + 1:]
    def link():
        (t / "sub").mkdir(exist_ok=True)
        (t / "a.txt").write_text("x", encoding="utf-8")
        if POSIX:
            os.symlink(t / "a.txt", t / "link.txt")
    def odd_ledger():                           # a kept text that is not text, an entry with no sha, a text with no n
        home = tmp(t) / "ghm-read-once"
        home.mkdir(parents=True, exist_ok=True)
        key = lambda p: json.dumps(["", os.path.normcase(os.path.realpath(p)), None, None])
        home.joinpath("d9").write_text(json.dumps({key(d): {"sha": "x", "n": 1, "text": 5},
                                                   key(e): {"sha": "x", "text": "".join(rows)}}), encoding="utf-8")
    many = [f"line {n % 7}\n" if n % 3 else f"only {n}\n" for n in range(260)]       # autojunk: 200+ lines, repeats
    few = many[:199]                                                                   # one short of autojunk
    events = [
        one(rows), one(swap(rows, 7, "seven\n")), one(swap(rows, 7, "seven\n")),         # one line; then unchanged
        one(swap(rows, 7)), one(["new first\n"] + swap(rows, 7)), one(swap(rows, 7) + ["new last\n"]),
        one(swap(rows, 7) + ["no newline at the end"]), one(swap(rows, 7) + ["now with one\n"]),
        one(swap(swap(rows, 7), 30, "a\n", "b\n")), one(rows[:20] + rows[40:]),         # 3 moved; then 20: whole
        one(swap(swap(swap(rows, 3, "x\n"), 30, "y\n"), 55, "z\n") + rows[:1]),        # 4 moved in three hunks: whole
        one(rows), one(swap(swap(rows, 2, "two\n"), 50, "fifty\n")[:-1]),                # two hunks and the end cut
        one(rows, sid="d2"), one(swap(rows, 5, "--- not a header\n"), sid="d2"),         # "---" lines are not counted
        one(swap(rows, 5, "++ plus\n", "++ plus\n", "++ plus\n", "++ plus\n"), sid="d2"),
        one(["x" * 300 + "\n", "y" * 300 + "\n"], sid="d3"), one(["x" * 300 + "\n", "z" * 300 + "\n"], sid="d3"),
        one([], sid="d4"), one(["x" * 300 + "\n", "y" * 300], sid="d4"), one([], sid="d4"),   # from and to nothing
        one(["x" * 300 + "\n", "y" * 300], sid="d4"), one(["small\n"], sid="d4"),
        one(["k\r\n"] * 90 + ["form\x0cfeed\x1c\x1d\x1e\x0b\x85\u2028\u2029end\r", "é\n"] * 20, sid="d5"),
        one(["k\r\n"] * 90 + ["form\x0cfeed\x1c\x1d\x1e\x0b\x85\u2028\u2029end\r", "é\n"] * 19 + ["form\x0cfeed\r", "é\n"], sid="d5"),
        one(["\ud800 lone\n"] * 50 + ["tail\n"], sid="d5"), one(["\ud800 lone\n"] * 50 + ["tail \udfff\n"], sid="d5"),
        one(many, sid="d6"), one(swap(many, 100, "changed\n"), sid="d6"), one(swap(many, 101, "changed\n"), sid="d6"),
        one(swap(many, 101), sid="d6"), one(many[:130] + ["line 3\n"] + many[130:], sid="d6"),
        one(few, sid="d7"), one(swap(few, 100, "changed\n"), sid="d7"), one(swap(few, 101, "changed\n"), sid="d7"),
        one(few[:130] + ["line 3\n"] + few[130:], sid="d7"), one(few + ["line 3\n"], sid="d7"),
        # the text is kept under 40,000 characters (not bytes): at and over it a change passes whole
        read(d, "é" * 39_999, sid="d8"), read(d, "é" * 39_998 + "\n!", sid="d8"), read(d, "é" * 40_000, sid="d8"),
        read(d, "é" * 39_999 + "!", sid="d8"), read(d, "é" * 39_999, sid="d8"), read(d, "é" * 39_999 + "\n", sid="d8"),
        odd_ledger, one(rows, sid="d9"), one(rows, sid="d9", path=e), one(swap(rows, 1), sid="d9", path=e),
        # one real path, many spellings: the key is os.path.realpath
        link, read(str(t / "a.txt"), sid="p1"), read(str(t / "sub" / ".." / "a.txt"), sid="p1"),
        read(str(t) + "/./a.txt", sid="p1"), read(str(t) + "//a.txt", sid="p1"), read(str(t / "gone" / ".." / "a.txt"), sid="p1"),
        read(str(t / "nowhere" / "deep" / "f.txt"), sid="p1"), read(str(t / "nowhere" / "deep" / "x" / ".." / "f.txt"), sid="p1"),
        read("", sid="p2"), read(".", sid="p2"), read(5, sid="p2"), read(None, sid="p2", ask={}),
        *([read(str(t / "link.txt"), sid="p1"), read(str(t / "link.txt" / ".." / "a.txt"), sid="p1"),
           read(str(t / "a.txt") + "/", sid="p1"), read(str(t / "a\0.txt"), sid="p3"), read(str(t / "a\udfff.txt"), sid="p3"),
           read(str(t / "a\udc80.txt"), sid="p3"), read(str(t / "a\udc80.txt"), sid="p3")] if POSIX else []),
    ]
    # edits made by chance (fixed seed) to a file of repeating lines, under and over autojunk's 200 lines
    for sid, size in (("r1", 40), ("r2", 150), ("r3", 230), ("r4", 420)):
        lines = [rng.choice(["a\n", "b\n", "{\n", "}\n", "    pass\n", "\n"]) if rng.random() < 0.6 else f"u{n}\n"
                 for n in range(size)]
        events.append(one(lines, sid=sid))
        for _ in range(12):
            for _ in range(rng.choice([1, 1, 1, 2, 2, 3, 5])):
                at, how = rng.randrange(len(lines)), rng.random()
                if how < 0.35:
                    lines = swap(lines, at)
                elif how < 0.7:
                    lines = lines[:at] + [rng.choice(lines)] + lines[at:]
                else:
                    lines = swap(lines, at, rng.choice(["a\n", "}\n", f"new {at}\n"]))
            events.append(one(lines, sid=sid))
    return events


# ---- reads.search ------------------------------------------------------------------------------------------
NAMES = [f"src/module_{n}/file_{n}.py" for n in range(30)]


def found(tool="Glob", ask: object = "default", out: object = "default", sid="s1", **more) -> dict:
    if ask == "default":
        ask = {"pattern": "**/*.py"} if tool == "Glob" else {"pattern": "def x", "output_mode": "content"}
    if out == "default":
        out = {"filenames": NAMES, "durationMs": 12, "numFiles": 30, "truncated": False}
    return {"hook_event_name": "PostToolUse", "tool_name": tool, "session_id": sid, "tool_input": ask,
            "tool_response": out, **more}


def read_search_events(t: Path) -> list:
    lines = {"mode": "content", "numFiles": 3, "filenames": [], "content": "a.py:1:def x(): pass\n" * 30, "numLines": 30}
    nested = {"z": 1, "a": {"y": 2, "b": "é ü \u2028"}, "filenames": NAMES[:20], "f": 1.5, "g": 1e20, "h": 1e-7}
    shuffled = {"filenames": NAMES[:20], "a": {"b": "é ü \u2028", "y": 2}, "h": 1e-7, "g": 1e20, "f": 1.5, "z": 1}
    return [found(), found(out={**found()["tool_response"], "durationMs": 99}),
            found("Grep", out=lines), found(), found("Grep", out=lines),
            found(ask={"pattern": "*.md"}, out={"filenames": NAMES, "durationMs": 3}),
            found(ask={"pattern": "*.md"}, out={"filenames": NAMES, "durationMs": 4}),
            found(ask={"pattern": "n"}, out=nested), found(ask={"pattern": "n"}, out=shuffled),
            found(out={"filenames": ["a.py"], "numFiles": 1}), found(out={"filenames": ["a.py"], "numFiles": 1}),
            found(ask=None), found(ask=None), found(agent_id="ag1"), found(agent_id="ag1"),
            found(out={**found()["tool_response"], "numFiles": None}),
            found(hook_event_name="PreToolUse"), found("Read"), found(out=["x"]),
            {"hook_event_name": "SessionStart", "source": "startup"}, found(),
            {"hook_event_name": "SessionStart", "source": "clear"}, found(), found(),
            {"hook_event_name": "PreCompact"}, found(), found(sid="s2"), found(sid="s2")]


# ---- recall.again ------------------------------------------------------------------------------------------
FOLDER = Path(tempfile.gettempdir()) / "ghm-parity-again" / "-home-u-proj"
ASK = "refactor the database migration scripts for postgres connection pooling now"


def line(**event) -> str:
    return json.dumps(event) + "\n"


def said(text: str, when="", **more) -> str:
    return line(type="assistant", message={"content": [{"type": "text", "text": text}]},
                **({"timestamp": when} if when else {}), **more)


def wrote(tool: str, path: str, key="file_path") -> str:
    return line(type="assistant", message={"content": [{"type": "tool_use", "name": tool, "input": {key: path}}]})


TRANSCRIPTS = {
    "old1": (line(type="user", timestamp="2026-03-01T09:00:00Z", message={"content": [
                 {"type": "text", "text": "Please refactor the database migration scripts"},
                 {"type": "image"}, {"type": "text", "text": "for postgres connection pooling"}]})
             + said("  Done: pooled.  ", "2026-03-01T10:00:00Z") + wrote("Edit", "/r/db.py") + wrote("Write", "/r/pool.py")
             + wrote("Edit", "/r/db.py") + wrote("Read", "/r/x.py") + said("   ")),
    "old2": (line(type="user", message={"content": "  refactor database migration scripts postgres connection pooling today  "})
             + "{broken json with \"assistant\"\n"
             + said("first answer", "2026-04-01T08:00:00Z")
             + "".join(wrote("Edit", f"/r/f{n}.py") for n in range(8)) + wrote("NotebookEdit", "/r/n.ipynb", "notebook_path")
             + said("x" * 890 + "   \t  " + "y" * 50 + " ü\r\n")),
    "old3": (line(type="user", isMeta=True, message={"content": ASK})
             + line(type="user", message={"content": "<command-name>/clear</command-name>"})
             + line(type="user", message={"content": "Refactor the database migration scripts for the postgres connection pooling"})
             + said("no date here")),
    "old4": (line(type="user", message={"content": "write a poem about autumn leaves falling softly"})
             + said("A poem.", "2026-05-01T00:00:00Z")),
    "old5": line(type="user", message={"content": ASK}) + line(type="user", message={"content": "more"}),
    "bad": "not json \"user\"\n[1, 2]\n" + line(type="user", message="") + line(type="user", message={"content": 5}),
    "cur": line(type="user", message={"content": ASK}) + said("current session, skipped"),
}


def transcripts() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, text in TRANSCRIPTS.items():
        (FOLDER / f"{name}.jsonl").write_bytes(text.encode("utf-8"))
    (FOLDER / "notes.txt").write_text("not a transcript", encoding="utf-8")


def asked(text: str, sid: str, transcript: object = None, **more) -> dict:
    path = str(FOLDER / "cur.jsonl") if transcript is None else transcript
    return {"hook_event_name": "UserPromptSubmit", "prompt": text, "session_id": sid, "transcript_path": path, **more}


def again_events(t: Path) -> list:
    transcripts()
    def poem_becomes_db():
        (FOLDER / "old4.jsonl").write_bytes((line(type="user", message={"content": ASK + " please"})
                                             + said("Pooled with pgbouncer.", "2026-06-01T00:00:00Z")).encode("utf-8"))
    def marks_as_json():
        for flag in (tmp(t) / "ghm-again" / "asked").glob("*"):
            flag.write_text(json.dumps(["marked", flag.read_text(encoding="utf-8")]), encoding="utf-8")
    return [asked(ASK, "a1"), asked(ASK, "a1"), asked("write me a poem about autumn leaves falling softly", "a2"),
            asked("hello", "a2b"), poem_becomes_db, asked(ASK, "a3"),
            asked(ASK, "a4", hook_event_name="PreToolUse"), asked(ASK, "a5", ""), asked(ASK, "a6", str(FOLDER / "nodir" / "x.jsonl")),
            asked(ASK, "a/7 x"), asked(ASK, "a8", str(FOLDER) + "//./cur.jsonl"), asked("", "a9"),
            asked(ASK, None), marks_as_json, lambda: shutil.rmtree(FOLDER.parent, ignore_errors=True)]


# ---- memory.errors -----------------------------------------------------------------------------------------
ERROR = ("Traceback (most recent call last):\n  File \"/r/app.py\", line 3, in <module>\n    main()\n"
         "ValueError: invalid literal for int() with base 10: 'abc' at /r/app.py:12 0x7ffd1234 deadbeef1 3.14\n")
ERROR2 = "ValueError:   invalid literal for int() with base 10: \"xyz\" at /q/other.py:99 0x1 abcdef12 2.71"


def tool(event: str, name="Bash", command="python3 app.py", sid="s1", **more) -> dict:
    ask = {"command": command} if name in ("Bash", "PowerShell") else {"file_path": command}
    return {"hook_event_name": event, "tool_name": name, "session_id": sid, "tool_input": ask, **more}


def atlas_events(t: Path) -> list:
    def atlas_as_json():
        path = t / ".claude" / "error-atlas.jsonl"
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else None
        (tmp(t) / "atlas-copy.json").write_text(json.dumps(rows), encoding="utf-8")
    return [tool("PostToolUse", command="ls", tool_response={"stdout": "ok", "stderr": ""}),
            tool("PostToolUseFailure", command="python3 app.py --fast", error=ERROR),
            tool("PostToolUse", "Edit", "/r/app.py"), tool("PostToolUse", "Write", "/r/conf.json"),
            tool("PostToolUse", "MultiEdit", ""), tool("PostToolUse", "Edit", "/r/app.py"),
            tool("PostToolUse", command="npm test", tool_response={"stdout": "fail", "stderr": ""}),
            tool("PostToolUse", command="printf x > conf.json && sudo python3 app.py --fast"),
            tool("PostToolUseFailure", command="python3 app.py", sid="s2", error=ERROR2),
            tool("PostToolUse", command="python3 app.py; echo done", sid="s3",
                 tool_response={"stdout": "starting\n" + ERROR2 + "\ndone", "stderr": ""}),
            tool("PostToolUse", command="echo", sid="s3", tool_response={"stdout": "all fine", "stderr": "no error"}),
            tool("PostToolUseFailure", sid="s4", error=ERROR, is_interrupt=True),
            tool("PostToolUseFailure", command="\ud800 x", sid="z9", error="the last line"),   # a str keeps it (fuzz)
            tool("PostToolUseFailure", sid="s4", error="  \n \n"),
            *[tool("PostToolUseFailure", sid="z" + str(n), error=e)        # no letter: not an error (fuzz, 2026-12-13)
              for n, e in enumerate([".", "0", "12 3\n-- 4", "\U00000663\U00000664", "_", "\xb2x"])],
            tool("PostToolUseFailure", "PowerShell", "Get-Item C:\\x\\y.txt", sid="s5",
                 error="Get-Item : Cannot find path 'C:\\x\\y.txt' because it does not exist."),
            tool("PostToolUse", "Read", "/r/a.py", sid="s5"), tool("PostToolUse", "Edit", "/r/b.py", sid="s9"),
            tool("PostToolUseFailure", command="cd sub && FOO=1 node build.js", sid="s6",
                 error="node:internal\nError: Cannot find module './x'\n    at Module._resolve (node:1:2)"),
            tool("PostToolUse", "Edit", "/r/build.js", sid="s6"),
            tool("PostToolUse", command="cd sub && node build.js", sid="s6"),
            tool("PostToolUseFailure", command="node build.js", sid="s7", error="Error: Cannot find module './zz'"),
            tool("PostToolUse", command="git status", sid="s8", tool_response="fatal: not a git repository"),
            tool("PostToolUse", command="git status", sid="s8"),
            tool("PostToolUse", command="python3 app.py", sid="s2"),
            tool("PostToolUseFailure", command="python3 app.py", sid="s10", error=ERROR),
            tool("PostToolUseFailure", command="make", sid="s11", error="just some words\nthe last line"),
            atlas_as_json]


NO_PROJECT = {"CLAUDE_PROJECT_DIR": ""}            # the atlas goes in each side's repo, not in the real project

CASES = {
    "coupling_git": ("kits/find/coupling/coupling.git/coupling_git.py", [], coupled, coupling_events, {}),
    "coupling_git (no commits)": ("kits/find/coupling/coupling.git/coupling_git.py", [], lambda t: None,
                                  lambda t: [touched(str(t / "a.py")), touched(str(t / "a.py"), "s2")], {}),
    "recent_files": ("kits/find/recent/recent.files/recent_files.py", [], aged, recent_events, {}),
    "recent_files (files in several commits)": ("kits/find/recent/recent.files/recent_files.py", [], aged_hot, recent_events, {}),
    "read_once": ("kits/find/reads/reads.once/read_once.py", [], lambda t: None, read_once_events, {}),
    "read_search": ("kits/find/reads/reads.search/read_search.py", [], lambda t: None, read_search_events, {}),
    "again": ("kits/find/recall/recall.again/again.py", [], lambda t: None, again_events, {}),
    "error_atlas": ("kits/remember/memory/memory.errors/error_atlas.py", [], lambda t: None, atlas_events, NO_PROJECT),
}


def selftest() -> int:
    """Every case here reaches its Python hook, and the hook answers each event (parity.check_cases)."""
    import parity
    return parity.check_cases(CASES, "CASES_FIND")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if sys.argv[1:] == ["--selftest"]:
        if not sys.flags.utf8_mode:      # the cases hold non-ASCII text (commit messages, prompts); a C locale cannot pass it on
            import subprocess
            sys.exit(subprocess.run([sys.executable, "-B", "-X", "utf8", __file__, "--selftest"]).returncode)
        sys.exit(selftest())
