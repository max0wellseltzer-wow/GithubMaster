"""reads.changed: At each new message, name the files this session has seen that someone else changed on disk since its last turn.

    UserPromptSubmit hook:  python -S -B .claude/hooks/reads_changed.py --hook
    python reads_changed.py --selftest

A file is named when it changed after the session's last reply and the session looked at it: its path (whole, or from the top of
the checkout, or from the folder the session is in) stands in a tool call, in a command's pattern (`cat *.txt`), before a line of its
text in what a tool gave back (grep, head, git diff), or in what the owner attached with @. A file only talked about or only listed (ls,
find) is not named: nothing of it is in the session's memory. Nothing changed, a first message, a missing transcript: silent.
Not seen: a file named only from inside a subfolder the session has since left, one that a script or a helper opened without naming
it, a change while the session itself is at work, and folders in SKIP. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from bisect import bisect_left
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "worktrees", "graphify-out"}
MOST = 12        # paths named; the rest are counted


def replied_at(text: str) -> float | None:
    """When the session last wrote something, from the newest assistant row."""
    for line in reversed(text.splitlines()):
        if '"assistant"' in line:
            try:
                row = json.loads(line)
                if row.get("type") == "assistant":
                    return datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp()
            except (ValueError, KeyError, AttributeError):
                continue
    return None


LISTS = re.compile(r"\s*(?:cd [^;&|\n]+&&\s*)?(?:ls|dir|gci|Get-ChildItem|find|tree|stat|du|git (?:status|ls-files))\b(?!.* -exec)[^;&|\n]*"
                   r"(?:\|\s*(?:head|tail|sort|wc)\b[^;&|\n]*)*$")            # names files and shows nothing of them
SHOWS = re.compile(r"^(?:==> (.+) <==$|(?:\+\+\+|---) [ab]/(.+)$|((?:[A-Za-z]:)?[^\s:][^:\n]{0,300}):\d+[:-]|((?:[A-Za-z]:)?[^\s:]{1,300}):)", re.M)
ATTACHED = re.compile(r"(?<!\S)@(\"[^\"\n]+\"|\S+)")


def looked(text: str) -> tuple[str, list[str]]:
    """(every place of the transcript that shows the session looked at a file, the patterns its commands used)."""
    out, globs = [], set()
    for line in text.splitlines():
        if '"tool_use"' not in line and '"tool_result"' not in line and '"attachment"' not in line and "@" not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        extra, msg = row.get("attachment"), row.get("message")
        if isinstance(extra, dict) and isinstance(extra.get("filename"), str):
            out.append(extra["filename"])
        parts = msg.get("content") if isinstance(msg, dict) else None
        for part in [{"type": "text", "text": parts}] if isinstance(parts, str) else parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use" and isinstance(part.get("input"), dict):
                command = part["input"].get("command")
                if isinstance(command, str) and LISTS.match(command):
                    continue
                said = [v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in part["input"].values()]
                out += said
                if isinstance(command, str):
                    globs.update(w for w in re.findall(r"[\w/.*?\[\]-]+", slashed(command)) if re.search(r"[*?]", w) and re.search(r"\w", w))
            elif part.get("type") == "tool_result":
                out += ["".join(found) for found in SHOWS.findall(kit.result_text(part) or "")]
            elif part.get("type") == "text" and row.get("type") == "user":
                out += [w.strip('"') for w in ATTACHED.findall(str(part.get("text") or ""))]
    return "\n".join(out), sorted(globs)


def slashed(text: str) -> str:
    """Windows paths with / as here; a \\ before a space or a quote only escapes it, and is no folder's end."""
    return re.sub(r"\\(?=\s)", "", re.sub(r"\\+(?=[\w.@+*?\[-])", "/", text))


class Named:
    """Whether a text names a path as a whole. The text is read once and each path is then looked up: a search of a long
    transcript for each of 100 changed files made the next message wait 11 s."""

    def __init__(self, text: str):
        self.text = slashed(text)
        self.words = sorted(set(re.findall(r"[\w/.-]+", self.text)))

    def word(self, plain: str) -> bool:
        """A word of the text is this, or this and a full stop with or without more behind it."""
        for want, fits in ((plain, plain.__eq__), (plain + ".", lambda word: word.startswith(plain + "."))):
            at = bisect_left(self.words, want)
            if at < len(self.words) and fits(self.words[at]):
                return True
        return False

    def __call__(self, path: str) -> bool:
        plain = re.search(r"[\w/.-]*$", path).group()       # what follows its last space or other odd sign: mostly all of it
        if plain == path or plain and not self.word(plain):
            return bool(plain) and self.word(plain)
        at = self.text.find(path)
        while at >= 0:
            end = at + len(path)
            if not re.match(r"[\w/.-]", self.text[max(at - 1, 0):at]) and not re.match(r"[\w/-]", self.text[end:end + 1]):
                return True
            at = self.text.find(path, at + 1)
        return False


def alike(path: str, pattern: str) -> bool:
    """As a shell reads it: a star does not cross a folder, two stars do."""
    pattern = pattern.removeprefix("./")
    return fnmatch(path, pattern) and ("**" in pattern or path.count("/") == pattern.count("/"))


def changed(top: Path, cwd: Path, text: str, since: float) -> list[str]:
    """Paths from top, newer than since, that the session looked at. Times first: the transcript is read only if a file changed.
    A path may be written from top, from the folder the session stands in, or through a link that leads there."""
    out, named, globs, stands = [], None, [], os.path.realpath(cwd)
    for folder, below, files in os.walk(top):
        below[:] = [d for d in below if d not in SKIP]
        fresh = []
        for name in files:
            try:
                if os.stat(os.path.join(folder, name)).st_mtime > since:
                    fresh.append(name)
            except OSError:
                continue
        if not fresh:
            continue
        if named is None:
            seen, globs = looked(text)
            named = Named(seen)
        start = lambda base: "" if (rel := os.path.relpath(folder, base).replace("\\", "/")) == "." else rel + "/"  # noqa: E731
        rel, near = start(top), start(stands)
        ways = {rel, folder.replace("\\", "/").rstrip("/") + "/"} | ({near, f"{cwd.as_posix()}/{near}"} if not near.startswith("../") else set())
        for name in fresh:
            if any(named(way + name) or named("./" + way + name) for way in ways) or any(alike(way + name, g) for way in ways for g in globs):
                out.append(rel + name)
    return sorted(out)


def reply(ev: dict) -> dict | None:
    page = Path(ev.get("transcript_path") or "")
    if ev.get("hook_event_name") != "UserPromptSubmit" or not page.is_file():
        return None
    text = page.read_text("utf-8", "replace")
    since = replied_at(text)
    files = changed(Path(os.path.realpath(kit.root(ev))), Path(ev.get("cwd") or "."), text, since) if since else []
    if not files:
        return None
    more = f" and {len(files) - MOST} more" if len(files) > MOST else ""
    return kit.context("UserPromptSubmit", "Changed on disk since your last turn, so what you remember of them is out of date; read again "
                       "before you use them: " + ", ".join(files[:MOST]) + more)


def selftest() -> int:
    top, bad = kit.sandbox(), []
    page = top.parent / (top.name + ".jsonl")
    ev = {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": "go on", "transcript_path": str(page)}
    bad += ["spoke with no transcript"] * (reply(ev) is not None)
    row = lambda kind, text, at: json.dumps({"type": kind, "timestamp": datetime.fromtimestamp(at).astimezone().isoformat(),  # noqa: E731
                                             "message": {"role": kind, "content": [{"type": "text", "text": text}]}})
    call = lambda at, **ask: json.dumps({"type": "assistant", "timestamp": datetime.fromtimestamp(at).astimezone().isoformat(),  # noqa: E731
                                         "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "x", "input": ask}]}})
    gave = lambda text: json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": text}]}})  # noqa: E731
    now = time.time()

    def put(name: str, at: float) -> None:
        (top / name).parent.mkdir(exist_ok=True)
        (top / name).write_text("x", encoding="utf-8")
        os.utime(top / name, (at, at))

    put("price.txt", now - 100)
    put("sub/seen.txt", now - 100)
    put("unseen.txt", now)
    put("sub/README.md", now)
    page.write_text("\n".join([row("user", "see README.md", now - 60), call(now - 58, command="cat price.txt"), call(now - 57, file_path=f"{top}/sub/seen.txt"), row("assistant", "410", now - 50)]), encoding="utf-8")
    os.utime(top / "README.md", (now - 100, now - 100))
    bad += ["spoke when nothing it knows had changed"] * (reply(ev) is not None)
    put("price.txt", now - 10)
    put("sub/seen.txt", now - 10)
    said = json.dumps(reply(ev) or {})
    bad += [f"did not name {f}" for f in ("price.txt", "sub/seen.txt") if f not in said]
    bad += [f"named {f}, which the session never saw" for f in ("unseen.txt", "README.md") if f in said]
    if hasattr(os, "symlink") and os.name != "nt":        # macOS: /tmp is a link, and the session writes the link's path
        link = top.parent / (top.name + "-link")
        os.symlink(top, link)
        page.write_text("\n".join([call(now - 60, file_path=f"{link}/sub/seen.txt"), row("assistant", "x", now - 50)]), encoding="utf-8")
        bad += ["missed a file read through a link"] * ("sub/seen.txt" not in json.dumps(reply({**ev, "cwd": str(link)}) or {}))
    page.write_text("\n".join([call(now - 60, command="cat seen.txt"), row("assistant", "x", now - 50)]), encoding="utf-8")
    bad += ["missed a file named from the session's own folder"] * ("sub/seen.txt" not in json.dumps(reply({**ev, "cwd": str(top / "sub")}) or {}))
    page.write_text(page.read_text(encoding="utf-8") + "\n" + row("assistant", "455", now), encoding="utf-8")
    bad += ["said the same change twice"] * (reply(ev) is not None)
    for i in range(MOST + 3):
        put(f"many{i}.txt", now + 5)
    page.write_text(call(now, command="cat " + " ".join(f"many{i}.txt" for i in range(MOST + 3))), encoding="utf-8")
    bad += ["a long list is not cut and counted"] * ("and 3 more" not in json.dumps(reply(ev) or {}))
    for name in ("my notes+.txt", "a b/c d.txt", "odd+"):      # a space or another odd sign in the name
        put(name, now + 5)
    page.write_text(call(now, command="cat 'my notes+.txt' \"a b/c d.txt\" odd+"), encoding="utf-8")
    said = json.dumps(reply(ev) or {})
    bad += [f"did not name {f}" for f in ("my notes+.txt", "a b/c d.txt", "odd+") if f not in said]
    put("say.txt", now + 5)
    put("sub/say.txt", now + 5)
    spoke = lambda *rows: [f for f in changed(top, top, "\n".join(rows), now) if f.endswith("say.txt")]  # noqa: E731
    for how, rows in {"talked about": [row("user", "say.txt holds 410; do not open say.txt", now)], "listed": [call(now, command="ls -l *.txt | head"), gave("-rw-r--r-- 1 me me 1 Dec 1 10:30 say.txt\nsay.txt\n./say.txt")],
                      "found by name": [call(now, command="find . -name say.txt"), gave("./say.txt")], "named in a reply": [row("assistant", "I left say.txt alone", now)]}.items():
        bad += [f"named a file that was only {how}"] * (spoke(*rows) != [])
    for how, rows in {"grep -rn": [call(now, command="grep -rn port ."), gave("./say.txt:12:port = 1")], "grep's context lines": [call(now, pattern="port"), gave("say.txt-3-x\nsay.txt:4:port")],
                      "head on several": [call(now, command="head -3 *"), gave("==> say.txt <==\nport")], "git diff": [call(now, command="git diff"), gave("--- a/say.txt\n+++ b/say.txt\n@@ -1 +1 @@")],
                      "a pattern": [call(now, command="cat ./*.txt")], "@": [row("user", "look at @say.txt please", now)], "an attachment": [json.dumps({"type": "attachment", "attachment": {"type": "file", "filename": str(top / "say.txt")}})],
                      "a listing that also shows": [call(now, command="ls; cat say.txt")], "Edit": [call(now, file_path="say.txt", old_string="a", new_string="b")]}.items():
        bad += [f"did not name a file seen by {how}"] * (spoke(*rows) != ["say.txt"])
    for text, path in ((r"C:\repo\sub\seen.txt", "C:/repo/sub/seen.txt"), (r"type sub\seen.txt", "sub/seen.txt"), (r"C:\repo/sub\.env", "C:/repo/sub/.env"),
                       ("[{\"file\": \"C:\\\\repo\\\\a.py\"}]", "C:/repo/a.py"), (r"open(\"a.py\")", "a.py"), (r"cat my\ notes.txt", "my notes.txt")):
        bad += [f"did not read {path} in {text}"] * (not Named(text)(path))
    bad += ["took another Windows path for it"] * Named(r"C:\repo\sub\unseen.txt")("seen.txt")
    bad += ["a pattern with a Windows folder was not read"] * (looked(call(now, command=r"type sub\*.txt"))[1] != ["sub/*.txt"])
    long = "".join(f"src/part{i % 900}/file{i}.py has {i} lines, " for i in range(120_000)) + "many3.txt."
    began = time.process_time()                         # processor time, so a busy machine does not fail it
    names = [f for f in map(Named(long), [f"many{i}.txt" for i in range(400)] + ["file7.py", "src/part7/file7.py"])]
    bad += ["a long transcript was misread"] * ([i for i, yes in enumerate(names) if yes] != [3, 401])
    bad += ["a long transcript is searched again for each changed file"] * (time.process_time() - began > 4)
    folder = top / "crowd"
    folder.mkdir()
    for i in range(3000):
        (folder / f"f{i}.txt").touch()
    page.write_text("\n".join([call(now - 60, file_path="crowd/f7.txt"), row("assistant", "x", now - 50)]), encoding="utf-8")
    real, counted = os.path.realpath, []
    os.path.realpath = lambda path, **kw: counted.append(path) or real(path, **kw)
    try:
        said = json.dumps(reply(ev) or {})
    finally:
        os.path.realpath = real
    bad += ["a file among 3,000 changed ones was not named, or a neighbour was"] * ("crowd/f7.txt" not in said or "crowd/f8.txt" in said)
    bad += [f"the session's folder is looked up again for each changed file ({len(counted)} times)"] * (len(counted) > 100)
    page.write_text("not json\n{\"type\": \"assistant\"}\n", encoding="utf-8")
    bad += ["spoke on a broken transcript"] * (reply(ev) is not None)
    return kit.report("reads.changed", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
