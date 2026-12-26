"""A file read again after it changed reaches the session as its diff against the copy already in the context.

    PostToolUse hook for Read, and SessionStart / PreCompact:  python -S -B .claude/hooks/trim_diff.py
    python trim_diff.py --selftest

A re-read of a changed file (the session's own edits, a script's, a pull) brings the whole file again. This hook keeps, per session and per agent, the text
each Read returned for one (file, offset, limit). When the same read returns different
text, the session is given the unified diff against the kept copy instead, its hunk line numbers the file's own
(the read's startLine added), when the diff is at most half the text. A first read, an unchanged one,
an image, a notebook, a text over CAP bytes pass untouched. A compaction or a /clear takes the kept copy out
of the context, so SessionStart (compact, clear) and PreCompact forget. The line always says how
to get the whole text: Read with another offset or limit. State: one folder per session in the system temp folder,
one file per read key holding its text, written whole beside it and swapped in (os.replace): Read hooks run in
parallel, and a sibling read never writes back another key's old text; nothing is written in the repo. Standard library only.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

CAP = 1_000_000
HOME = Path(tempfile.gettempdir()) / "ghm-trim-diff"


def ledger(session: str, home: Path) -> Path:
    return home / (re.sub(r"[^A-Za-z0-9_-]", "", session)[:80] or "none")


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def cut(text: str) -> list[str]:
    """The text's lines, ends kept, as Read, git and an editor count them: only "\n" ends one. str.splitlines() also cuts at
    a form feed, U+2028 and seven more: each one above a hunk put its numbers 1 too high, and one in it said "No newline"."""
    return re.findall(r"[^\n]*\n|[^\n]+", text)


def reply(told: dict, home: Path = HOME) -> dict | None:
    session = str(told.get("session_id") or "")
    if told.get("hook_event_name") in ("PreCompact", "SessionStart"):
        if told.get("hook_event_name") == "PreCompact" or told.get("source") in ("compact", "clear"):
            shutil.rmtree(ledger(session, home), ignore_errors=True)
        return None
    out, ask = told.get("tool_response"), told.get("tool_input") or {}
    if told.get("tool_name") != "Read" or not isinstance(out, dict) or out.get("type") != "text":
        return None
    file = out.get("file")
    if not isinstance(file, dict) or not isinstance(file.get("content"), str) or len(file["content"]) > CAP:
        return None
    text = file["content"]
    key = json.dumps([str(told.get("agent_id") or ""), os.path.normcase(str(file.get("filePath") or ask.get("file_path"))),
                      ask.get("offset"), ask.get("limit")])
    path = ledger(session, home) / hashlib.sha1(key.encode()).hexdigest()
    before = load(path).get("text")
    path.parent.mkdir(parents=True, exist_ok=True)
    whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    whole.write_text(json.dumps({"text": text}), encoding="utf-8")
    for attempt in range(100):           # Windows refuses the swap while a parallel Read hook of the same key has the
        try:                             # copy open (ticket 49): wait it out, as graphify.base's lock does
            os.replace(whole, path)
            break
        except PermissionError:
            if attempt == 99:
                raise                    # always refused: no diff this time, rather than a diff against a stale copy
            time.sleep(0.05)
    if before is None or before == text:
        return None
    shift = int(file.get("startLine") or 1) - 1
    hunks = "".join(row if row.endswith("\n") else row + "\n\\ No newline at end of file\n"   # git's own marker: without
                    for row in difflib.unified_diff(cut(before), cut(text),   # it the next row joins this one
                                                    "before", "now", n=2))
    hunks = re.sub(r"^@@ -(\d+)(.*?) \+(\d+)", lambda m: f"@@ -{int(m[1]) + shift}{m[2]} +{int(m[3]) + shift}", hunks, flags=re.M)
    if len(hunks) > len(text) // 2:
        return None
    note = (f"[trim.diff: {Path(str(file.get('filePath'))).name} changed since you last read it in this context "
            f"({file.get('numLines', '?')} lines now). Below is the diff against that copy; the file now is that copy "
            f"with it applied. If that copy is not in your context, Read it with another offset or limit.]\n")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "file": {**file, "content": note + hunks}}}}


def rebuilt(before: str, diff: str) -> str:
    """The text a unified diff (as reply() writes it, ---/+++ lines first) makes of `before`."""
    lines, out, at, inside, added = cut(before), [], 0, False, False
    for row in cut(diff):
        inside = inside or row.startswith("@@")
        if not inside:
            continue
        if row.startswith("\\"):                        # "\ No newline at end of file": it speaks of the row above
            if added and out and out[-1].endswith("\n"):
                out[-1] = out[-1][:-1]
            continue
        added = row.startswith("+")
        if row.startswith("@@"):
            start = int(row.split()[1].split(",")[0][1:])
            out += lines[at:max(start - 1, at)]
            at = max(start - 1, at)
        elif row.startswith("-"):
            at += 1
        elif row.startswith("+"):
            out.append(row[1:])
        elif row.startswith(" "):
            out.append(lines[at])
            at += 1
    return "".join(out + lines[at:])


def commits_read(repo: Path, count: int, home: Path) -> dict:
    """Real data: each text file the last `count` commits modified, read before and after, as the hook would see it."""
    import subprocess

    def git(*a):
        return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    tally = dict(files=0, acted=0, exact=0, whole=0, shown=0)
    for sha in git("log", f"-{count}", "--no-merges", "--format=%H").split():
        for name in git("diff", "--name-only", "-z", "--diff-filter=M", f"{sha}~1", sha).split("\0")[:-1]:   # -z: git quotes an odd name (é, a tab) without it, and the file was left out
            before, after = git("show", f"{sha}~1:{name}"), git("show", f"{sha}:{name}")
            if not before or not after or before == after or len(after) > 200_000:
                continue
            tally["files"] += 1
            told = {"hook_event_name": "PostToolUse", "session_id": f"{sha}{tally['files']}", "tool_name": "Read", "tool_input": {"file_path": name}}
            for text in (before, after):
                got = reply({**told, "tool_response": {"type": "text", "file": {"filePath": name, "content": text, "startLine": 1}}}, home)
            tally["whole"] += len(after.encode())
            shown = got["hookSpecificOutput"]["updatedToolOutput"]["file"]["content"] if got else after
            tally["shown"] += len(shown.encode())
            if got:
                tally["acted"] += 1
                tally["exact"] += rebuilt(before, shown.split("]\n", 1)[1]) == after
    return tally


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())

    def read(content, session="s1", agent=None, offset=None, start=1):
        told = {"hook_event_name": "PostToolUse", "session_id": session, "tool_name": "Read",
                "tool_input": {"file_path": "C:/r/a.py", **({"offset": offset} if offset else {})},
                "tool_response": {"type": "text", "file": {"filePath": "C:/r/a.py", "content": content, "numLines": 9, "startLine": start}}}
        if agent:
            told["agent_id"] = agent
        got = reply(told, home)
        return got and got["hookSpecificOutput"]["updatedToolOutput"]["file"]
    body = "".join(f"line {i}\n" for i in range(1, 201))
    changed = body.replace("line 150\n", "line 150 edited\n")
    bad += ["a first read was changed"] * (read(body) is not None)
    bad += ["an unchanged read was changed (it is not this piece's job)"] * (read(body) is not None)
    got = read(changed) or {}
    shown = got.get("content", "")
    bad += ["a changed re-read was not given as its diff"] * ("+line 150 edited" not in shown or "-line 150\n" not in shown)
    bad += ["the hunk does not carry the file's line numbers"] * ("@@ -148,5 +148,5 @@" not in shown)
    bad += ["the way to get the whole text is not said"] * ("another offset or limit" not in shown)
    bad += ["the file's other fields were lost"] * (got.get("numLines") != 9 or got.get("filePath") != "C:/r/a.py")
    sliced = read(body[:900], offset=101, start=101) or read(body[:900].replace("line 5\n", "line 5 x\n"), offset=101, start=101) or {}
    bad += ["a read with an offset did not shift its hunk to the file's lines"] * ("@@ -103," not in sliced.get("content", ""))
    bad += ["a subagent was given the parent's copy"] * (read(body, agent="sub1") is not None)
    bad += ["another session was given this one's copy"] * (read(body, session="s2") is not None)
    fed = body.replace("line 10\n", "\x0cline 10\n").replace("line 149\n", "line\u2028149\n")
    read(fed, session="ff")
    old, fed = fed, (read(fed.replace("line 150\n", "line 150 edited\n"), session="ff") or {}).get("content", "")
    bad += ["a form feed or U+2028 in the file shifted the hunk or was taken for its end"] * ("@@ -148,5 +148,5 @@" not in fed or "No newline" in fed)
    bad += ["a diff of a text with a form feed did not rebuild it"] * (rebuilt(old, fed) != old.replace("line 150\n", "line 150 edited\n"))
    third = (read(changed.replace("line 60\n", "line 60 again\n")) or {}).get("content", "")
    bad += ["a third read was not diffed against the second"] * ("-line 150" in third or "+line 60 again" not in third)
    halved = "".join(f"line {i}{' x' * (i % 2)}\n" for i in range(1, 201))     # a diff of about 1.5 times the text
    bad += ["a rewrite was given as a diff bigger than half the text"] * (read(halved) is not None or read(body.upper()) is not None)
    bad += ["the ledger was not kept in the folder given"] * (not any(home.iterdir()))
    # the edges of the rule: a diff between a third and a half of the text is given, one over a half is not
    rows = lambda k: [f"{i:03d} " + ("y" if i % 3 == 0 and i // 3 < k else "x") * 30 + "\n" for i in range(40)]
    for session, k, given in (("e1", 4, True), ("e2", 5, False)):
        read("".join(rows(0)), session=session)
        got = read("".join(rows(k)), session=session)
        bad += [f"a diff of {k} changed lines of 40 was {'not given' if given else 'given'}"] * ((got is not None) != given)
    # what is not a text Read of a file is never touched, however it changed
    def told(name="Read", out=None, session="o1"):
        return {"hook_event_name": "PostToolUse", "session_id": session, "tool_name": name,
                "tool_input": {"file_path": "C:/r/o.py"}, "tool_response": out}

    def shaped(content, **more):
        return {"type": "text", "file": {"filePath": "C:/r/o.py", "content": content, "numLines": 3, **more}}
    for label, name, first, second in (
            ("another tool", "Grep", shaped(body), shaped(changed)),
            ("a reply that is not a dict", "Read", "text", "other text"),
            ("an image", "Read", {**shaped(body), "type": "image"}, {**shaped(changed), "type": "image"}),
            ("a file that is not a dict", "Read", {"type": "text", "file": "a"}, {"type": "text", "file": "b"}),
            ("a content that is not text", "Read", {"type": "text", "file": {"filePath": "x", "content": 1}},
             {"type": "text", "file": {"filePath": "x", "content": 2}})):
        reply(told(name, first), home)
        bad += [f"{label} was changed"] * (reply(told(name, second), home) is not None)
    huge = "line\n" * (CAP // 5 + 1)                          # over CAP bytes: kept nowhere, never diffed
    reply(told(out=shaped(huge)), home)
    bad += ["a text over the cap was diffed"] * (reply(told(out=shaped(huge + "more\n")), home) is not None)
    reply(told(out=shaped(body), session="o2"), home)
    bare = reply(told(out=shaped(changed), session="o2"), home)["hookSpecificOutput"]["updatedToolOutput"]["file"]["content"]
    bad += ["a read with no startLine did not number its hunk from 1"] * ("@@ -148,5 +148,5 @@" not in bare)
    reply({"hook_event_name": "SessionStart", "session_id": "o2", "source": "startup"}, home)
    bad += ["a plain start forgot the copy"] * (reply(told(out=shaped(body), session="o2"), home) is None)
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    bad += ["after a compaction the copy was still assumed"] * (read(changed) is not None)
    reply({"hook_event_name": "PreCompact", "session_id": "s1"}, home)
    bad += ["PreCompact did not forget"] * (read(body) is not None)
    import subprocess
    repo = Path(tempfile.mkdtemp())
    run = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                       "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", *a], capture_output=True, check=True)
    run("init", "-q", "--template=")      # a machine's signing, hooks, template and line-end config stay out of the fixture (2026-12-04)
    (repo / "a.txt").write_text(body, encoding="utf-8")
    (repo / "b.txt").write_text(body, encoding="utf-8")
    odd = "\u00e9.txt" if sys.getfilesystemencoding().lower().startswith("utf") else 'a"b.txt'      # LC_ALL=C writes no \u00e9 in a name; git quotes both
    (repo / odd).write_text(body, encoding="utf-8")          # git quotes this name unless asked with -z
    run("add", "."), run("commit", "-qm", "one")
    (repo / "a.txt").write_text(body.replace("line 20\n", "line 20 edited\nline 20b\n").replace("line 180\n", ""), encoding="utf-8")
    (repo / odd).write_text(changed, encoding="utf-8")
    (repo / "b.txt").write_text(body.upper(), encoding="utf-8")      # a rewrite: too big a diff, passes whole
    run("commit", "-qam", "two")
    got = commits_read(repo, 5, home)
    bad += [f"a real commit was not read as planted (2 of 3 files diffed, rebuilt exactly): {got}"] * (
        (got["files"], got["acted"], got["exact"]) != (3, 2, 2) or not 0 < got["shown"] < got["whole"] * 2)
    bad += ["a diff did not rebuild the new text"] * (rebuilt("a\nb\nc\n", "--- before\n+++ now\n@@ -1,3 +1,3 @@\n a\n-b\n+B\n c\n") != "a\nB\nc\n")
    mark = "\\ No newline at end of file\n"       # found on real commits, 2026-11-30: 2 of 224 rebuilds lost their last line
    bad += ["a last line that gains its newline was lost"] * (
        rebuilt("a\nb", "--- before\n+++ now\n@@ -1,2 +1,2 @@\n a\n-b\n" + mark + "+b\n") != "a\nb\n")
    bad += ["a last line that loses its newline kept it"] * (
        rebuilt("a\nb\n", "--- before\n+++ now\n@@ -1,2 +1,2 @@\n a\n-b\n+b\n" + mark) != "a\nb")
    bad += ["an unchanged last line with no newline was changed"] * (
        rebuilt("a\nb", "--- before\n+++ now\n@@ -1,2 +1,2 @@\n-a\n+A\n b\n" + mark) != "A\nb")
    # Windows refuses the swap while a parallel Read hook of the same key holds the copy (ticket 49)
    real, nap, slept, tries, left = os.replace, time.sleep, [], [], [0]
    def held(src, dst):
        tries.append(dst)
        if left[0]:
            left[0] -= 1
            raise PermissionError(13, "Permission denied")
        real(src, dst)
    os.replace, time.sleep = held, slept.append
    try:
        read(body, session="w1")
        left[0] = 3
        try:
            swapped = read(changed, session="w1") or {}
        except PermissionError:
            swapped, left[0] = {}, 0
        bad += ["a swap refused 3 times was not taken on the retry"] * ("+line 150 edited" not in swapped.get("content", ""))
        bad += ["the retry did not wait 0.05 s or more before each try"] * (len(slept) != 3 or min(slept, default=0) < 0.05)
        bad += ["the copy taken on the retry is not the one kept"] * (read(changed, session="w1") is not None)
        left[0], tries[:], slept[:] = 10 ** 6, [], []
        try:
            read(body, session="w1")
            bad += ["a swap always refused was swallowed, so the next diff is against a stale copy"]
        except PermissionError:
            bad += [f"a swap always refused gave up after {len(tries)} tries, not 100"] * (len(tries) != 100)
        bad += [f"a swap always refused held the Read hook {sum(slept):.1f} s, naps up to {max(slept, default=0)} s "
                "(at most 0.1 s each, 6 s in all)"] * (max(slept, default=0) > 0.1 or sum(slept) > 6)
    finally:
        os.replace, time.sleep = real, nap
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("TRIM DIFF FAILED" if bad else f"TRIM DIFF OK ({len(changed.encode())} bytes -> {len(shown.encode())})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--real"]:                          # python trim_diff.py --real <repo> [commits]: the hook on a repo's own history
        got = commits_read(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 100, Path(tempfile.mkdtemp()))
        print(f"{got['files']} modified files; acted on {got['acted']}; rebuilt exactly {got['exact']} of {got['acted']}; "
              f"bytes the session reads {got['whole']} -> {got['shown']}")
        sys.exit(0 if got["exact"] == got["acted"] else 1)
    try:
        answer = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
