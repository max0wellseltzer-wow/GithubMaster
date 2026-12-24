"""The dead weight of a session: the bytes of file reads it never named again, times the turns they stayed in context.

    python <repo>/.claude/hooks/dead_weight.py [<transcript.jsonl> ...]      no file: this project's newest session
    python dead_weight.py --selftest

Every request re-reads the whole context, so a file read at turn 3 and never mentioned again is paid for on every
turn to the end. A compaction or a /clear is the only thing that takes it out; a hook cannot edit the context that is
already cached. This meter says how much is carried for nothing, so the owner can see whether a /compact would pay.
It changes nothing and runs only when asked.

Rule (the only evidence used is what the session later did): a Read result is LIVE when a later tool call or a later
line of the assistant's own text names the file's base name as a whole word, in either slash form and any case;
otherwise it is DEAD. A later Read of the same file counts as use, so it makes the earlier read live. Several
transcripts given on one command line are read as one session, in the order given. A dead read carries
bytes x (turns in the session after the read) byte-turns. Turns are assistant messages. Shell output is not counted:
a command's output names no file reliably, so the meter says so instead of guessing.
Limits, stated because they bias the answer: a base name common to many files (README.md) can make a dead read look
live, so dead weight is understated there. A turn is one assistant message, counted by its message id, since Claude
Code writes one message as several lines.
Standard library only. Reads a transcript; writes nothing.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


def project_folder() -> Path:
    """Where Claude Code keeps the transcripts of the project this is run in: every sign of its path but letters and
    digits becomes `-` in the folder's name."""
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(top))


def newest(last: int = 1) -> list:
    """The project's `last` newest transcripts: the first is the session that is running, or ran last."""
    return sorted(project_folder().glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:last]


def base_name(path: str) -> str:
    """The file's name, for a path written with either slash: a Windows path read on Linux still has one."""
    return re.split(r"[\\/]", path)[-1].lower()


def named(base: str, text: str) -> bool:
    """The base name as a whole word: a.py is not named by data.py. Case does not matter (Windows)."""
    return re.search(r"(?<![\w.-])" + re.escape(base) + r"(?![\w.-])", text.lower()) is not None


def meter(paths: list[Path]) -> dict:
    turns = 0                                    # one turn per assistant MESSAGE: Claude Code writes a message as several lines
    seen: set[str] = set()
    uses: dict[str, tuple[str, dict, int]] = {}
    results: list[tuple[str, int, int]] = []     # (tool_use_id, bytes, turn it arrived in)
    later: list[tuple[int, str]] = []            # (turn, text) of every tool input and assistant text
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                message = json.loads(line).get("message") or {}
            except (ValueError, AttributeError):
                continue
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if message.get("role") == "assistant" and isinstance(content, list):
                key = message.get("id")
                if key is None or key not in seen:
                    turns += 1
                    if key is not None:
                        seen.add(key)
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") == "tool_use":
                        uses[block.get("id", "")] = (block.get("name", ""), block.get("input") or {}, turns)
                        later.append((turns, json.dumps(block.get("input") or {})))
                    elif block.get("type") == "text":
                        later.append((turns, str(block.get("text", ""))))
            elif message.get("role") == "user" and isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_result":
                        body = block.get("content")
                        text = body if isinstance(body, str) else " ".join(
                            str(x.get("text", "")) for x in body or [] if isinstance(x, dict))
                        results.append((block.get("tool_use_id", ""), len(text.encode("utf-8", "replace")), turns))
    live_reads = dead_reads = 0
    read_bytes = dead_bytes = byte_turns = 0
    dead_files: list[str] = []
    for tool_use_id, size, arrived in results:
        name, given, _ = uses.get(tool_use_id, ("", {}, 0))
        if name != "Read" or not given.get("file_path"):
            continue
        read_bytes += size
        base = base_name(str(given["file_path"]))
        if any(t > arrived and named(base, text) for t, text in later):
            live_reads += 1
            continue
        dead_reads += 1
        dead_bytes += size
        byte_turns += size * (turns - arrived)
        dead_files.append(str(given["file_path"]))
    return {"turns": turns, "reads": live_reads + dead_reads, "dead_reads": dead_reads, "read_bytes": read_bytes,
            "dead_bytes": dead_bytes, "byte_turns": byte_turns, "dead_files": dead_files}


def selftest() -> int:
    import tempfile
    bad = []
    lines = [
        {"message": {"role": "assistant", "id": "m0", "content": [{"type": "text", "text": "reading"}]}},
        {"message": {"role": "assistant", "id": "m0", "content": [{"type": "tool_use", "id": "r1", "name": "Read", "input": {"file_path": "/w/a.py"}}]}},
        {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "r1", "content": "x" * 100}]}},
        {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "r2", "name": "Read", "input": {"file_path": "/w/b.py"}}]}},
        {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "r2", "content": "y" * 200}]}},
        {"message": {"role": "assistant", "content": [{"type": "text", "text": "b.py has the bug"}]}},
        {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": "ls"}}]}},
        {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "b1", "content": "z" * 50}]}},
        {"message": {"role": "assistant", "content": [{"type": "text", "text": "done"}]}},
        {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "r3", "name": "Read", "input": {"file_path": "C:\\repo\\data.py"}}]}},
        {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "r3", "content": "w" * 10}]}},
        {"message": {"role": "assistant", "content": [{"type": "text", "text": "the new data.py is fine"}]}},
        {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "r4", "name": "Read", "input": {"file_path": "/w/c.py"}}]}},
        {"message": {"role": "user", "content": ["a stray string block", {"type": "tool_result", "tool_use_id": "r4", "content": [{"type": "text", "text": "v" * 20}]}]}},
        {"message": "not a message"},
        {"message": {"role": "system", "content": [{"type": "tool_result", "tool_use_id": "r4", "content": "only user lines carry results"}]}},
        {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": "/w/c.py"}}]}},
        {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "e1"}]}},
        {"message": {"role": "assistant", "content": ["a stray string", {"type": "tool_use", "id": "r5", "name": "Read", "input": {"file_path": "/w/d.py"}}]}},
        {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "r5", "content": "u" * 30}]}},
        {"message": {"role": "assistant", "content": [{"type": "thinking", "text": "d.py, outside any text block"}]}},
        {"message": {"role": "assistant", "content": [{"type": "text", "text": "end"}]}},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "s.jsonl"
        f.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
        got = meter([f])
        root = Path(tmp).resolve()
        os.environ["CLAUDE_CONFIG_DIR"], os.environ["CLAUDE_PROJECT_DIR"] = str(root / "cfg"), str(root / "my.repo_x")
        mine = project_folder()
        mine.mkdir(parents=True)
        (mine / "a.jsonl").write_text("{}", encoding="utf-8")
        bad += [f"a project path with a dot or an underscore finds {mine.name}"] * (not mine.name.endswith("-my-repo-x") or [p.name for p in newest()] != ["a.jsonl"])
    # c.py is named again only in a later tool input (the Edit), so it is live; d.py only in a thinking block, so it
    # is dead, carried 2 turns. A non-dict block and a non-dict message are skipped, not a crash; an Edit's
    # result is no read; a result's text may be a list of blocks or absent; a
    # tool_result outside a user line is not a read.
    want = {"turns": 12, "reads": 5, "dead_reads": 2, "read_bytes": 360, "dead_bytes": 130,
            "byte_turns": 100 * 11 + 30 * 2, "dead_files": ["/w/a.py", "/w/d.py"]}
    for key, value in want.items():
        bad += [f"{key} is {got[key]}, want {value}"] * (got[key] != value)
    for line in bad:
        print("  " + line)
    print("DEAD WEIGHT FAILED" if bad else "DEAD WEIGHT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    files = [Path(a) for a in sys.argv[1:]] or newest()
    if not files:
        print("no transcript of this project; give a file")
        sys.exit(0)
    got = meter(files)
    share = got["dead_bytes"] / got["read_bytes"] if got["read_bytes"] else 0.0
    sys.stdout.reconfigure(errors="replace")     # a path a cp1252 console cannot print is shown, not a crash
    print(f"turns {got['turns']}; read results {got['reads']}, {got['read_bytes']} bytes; "
          f"dead (never named again) {got['dead_reads']}, {got['dead_bytes']} bytes ({share:.0%} of read bytes)")
    print(f"dead weight: {got['byte_turns']} byte-turns, about {got['byte_turns'] // 4} token-turns (tokens that each "
          f"later turn re-reads from the cache); shell output not counted")
    for f in got["dead_files"]:
        print(f"  dead: {f}")
