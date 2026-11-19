"""A shell command's long output goes to a file; the session gets its head, its tail and the path.

    PostToolUse hook for the Bash tool:  python -S -B .claude/hooks/trim_pointer.py
    python trim_pointer.py --selftest

RTK shortens the commands it knows. This is the floor under it for every other command: when stdout is
over LIMIT bytes the whole text is written to scratch/out/<tool_use_id>.txt and the session is given the
first HEAD and last TAIL lines with one line between them saying how much was left out and where it is
(Claude Code's `updatedToolOutput`, which replaces what the model sees after the command has run). The
command itself is never changed, so no permission rule, ask rule or guard sees anything different, and
its exit status and stderr are passed through as they were. Output under the limit, images, interrupted
commands and anything this hook does not understand are left exactly alone. Standard library only.
"""

import json
import re
import sys
from pathlib import Path

LIMIT, HEAD, TAIL, WIDE = 6000, 40, 40, 400          # bytes before it acts; lines kept; bytes kept of one line


def shorten(text: str, where: str) -> str:
    lines = text.splitlines()
    cut = lambda line: line if len(line) <= WIDE else line[:WIDE] + f" …(+{len(line) - WIDE} chars)"     # noqa: E731
    if len(lines) <= HEAD + TAIL:                            # few lines, but long ones (minified, base64)
        kept = [cut(line) for line in lines]
        note = f"[trim.pointer: long lines cut; the whole {len(text.encode())} bytes are in {where}]"
        return "\n".join(kept + [note])
    left = len(lines) - HEAD - TAIL
    note = f"[trim.pointer: {left} lines left out here; the whole {len(text.encode())} bytes are in {where}. " \
           f"Read it with offset and limit, or grep it; do not print it whole.]"
    return "\n".join([*map(cut, lines[:HEAD]), note, *map(cut, lines[-TAIL:])])


def reply(told: dict) -> dict | None:
    out = told.get("tool_response")
    if told.get("tool_name") != "Bash" or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    text = out["stdout"]
    if len(text.encode("utf-8", "replace")) <= LIMIT or out.get("isImage") or out.get("interrupted"):
        return None
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("tool_use_id") or "out"))[-24:] or "out"
    folder = Path(told.get("cwd") or ".") / "scratch" / "out"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.txt").write_text(text, encoding="utf-8", errors="replace")
    short = shorten(text, f"scratch/out/{name}.txt")
    if len(short.encode()) >= len(text.encode()):
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": short}}}


def selftest() -> int:
    import tempfile
    bad, tmp = [], tempfile.mkdtemp()
    ask = lambda stdout, **more: reply({"tool_name": "Bash", "cwd": tmp, "tool_use_id": "toolu_01ABC",       # noqa: E731
                                        "tool_response": {"stdout": stdout, "stderr": "warn", "interrupted": False, "isImage": False, **more}})
    long = "\n".join(f"line {i} " + "x" * 60 for i in range(3000))
    got = ask(long)
    new = got["hookSpecificOutput"]["updatedToolOutput"] if got else {}
    kept = Path(tmp) / "scratch" / "out" / "toolu_01ABC.txt"
    bad += ["long output was left alone"] * (not got)
    bad += ["the whole output is not in the file"] * (not kept.is_file() or kept.read_text(encoding="utf-8") != long)
    bad += [f"the short form is {len(new.get('stdout', '').encode())} bytes"] * (len(new.get("stdout", "").encode()) > 8000)
    bad += ["the first or last line is gone"] * ("line 0 " not in new.get("stdout", "") or "line 2999 " not in new.get("stdout", ""))
    bad += ["the path is not named"] * ("scratch/out/toolu_01ABC.txt" not in new.get("stdout", ""))
    bad += ["stderr or a flag was changed"] * (new.get("stderr") != "warn" or new.get("interrupted") is not False or new.get("isImage") is not False)
    bad += ["short output was changed"] * (ask("ok\n" * 50) is not None)
    bad += ["an image was changed"] * (ask(long, isImage=True) is not None)
    bad += ["an interrupted command's output was changed"] * (ask(long, interrupted=True) is not None)
    bad += ["another tool's output was changed"] * (reply({"tool_name": "Read", "tool_response": {"stdout": long}}) is not None)
    bad += ["a response that is not an object was changed"] * (reply({"tool_name": "Bash", "tool_response": long}) is not None)
    one = ask("y" * 50000)
    bad += ["one very long line was not cut"] * (not one or len(one["hookSpecificOutput"]["updatedToolOutput"]["stdout"]) > 1000)
    for item in bad:
        print("  " + item)
    print("TRIM POINTER FAILED" if bad else f"TRIM POINTER OK ({len(long.encode())} bytes -> {len(new['stdout'].encode())})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
