"""A shell command's long output goes to a file; the session gets its head, its tail and the path.

    PostToolUse hook for the Bash tool:  python -S -B .claude/hooks/trim_pointer.py
    python trim_pointer.py --selftest

RTK shortens the commands it knows. This is the floor under it for every other command: when stdout or
stderr is over LIMIT bytes the whole text is written to scratch/out/<tool_use_id>.txt (stderr: .err.txt)
and the session is given one header line (lines, bytes, about how many tokens, and the path), then the
lines that fit in KEEP bytes, half from the start and half from the end, with one line between them
counting the lines and bytes left out (Claude Code's `updatedToolOutput`, which replaces what the model
sees after the command has run). The budget is in bytes, not lines, so one huge line cannot blow it; a
line over WIDE bytes is cut. Taken from OpenAI Codex (utils/string truncate.rs, output-truncation): the
middle is what is dropped, the original size is said up front, and the marker counts what is missing.
The command itself is never changed, so no permission rule, ask rule or guard sees anything different,
and its exit status is passed through as it was. Output under the limit, images, interrupted commands and
anything this hook does not understand are left exactly alone. Standard library only.
"""

import json
import re
import sys
from pathlib import Path

LIMIT, KEEP, WIDE = 6000, 4000, 400          # bytes before it acts; bytes kept, half from each end; bytes kept of one line


def size(text: str) -> int:
    return len(text.encode("utf-8", "replace"))


def cut(line: str) -> str:
    if size(line) <= WIDE:
        return line
    raw = line.encode("utf-8", "replace")                    # both ends of the line, as of the whole text
    return (raw[:WIDE // 2].decode("utf-8", "ignore") + f" …{len(raw) - WIDE} bytes left out… "
            + raw[-(WIDE // 2):].decode("utf-8", "ignore"))


def take(lines: list[str], budget: int) -> list[str]:
    """Whole lines from the front of `lines` while they fit in `budget` bytes; always at least one."""
    kept, used = [], 0
    for line in lines:
        line = cut(line)
        used += size(line) + 1
        if used > budget and kept:
            break
        kept.append(line)
    return kept


def shorten(text: str, where: str) -> str:
    lines = text.splitlines()
    head = take(lines, KEEP // 2)
    rest = lines[len(head):]
    tail = take(rest[::-1], KEEP // 2)[::-1] if rest else []
    left = rest[:len(rest) - len(tail)]
    told = f"{len(lines)} lines, {size(text)} bytes (~{size(text) // 4} tokens)"
    if not left:                                             # every line kept, but long ones cut (minified, base64)
        return "\n".join([f"[trim.pointer: {told}; long lines cut; the whole text is in {where}]", *head, *tail])
    gone = f"… {len(left)} lines, {size(chr(10).join(left))} bytes left out here …"
    return "\n".join([f"[trim.pointer: {told}; the middle is left out; the whole text is in {where}. "
                      f"Read it with offset and limit, or grep it; do not print it whole.]", *head, gone, *tail])


def reply(told: dict) -> dict | None:
    out = told.get("tool_response")
    if told.get("tool_name") != "Bash" or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    if out.get("isImage") or out.get("interrupted"):
        return None
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("tool_use_id") or "out"))[-24:] or "out"
    folder = Path(told.get("cwd") or ".") / "scratch" / "out"
    new = dict(out)
    for key, file in (("stdout", f"{name}.txt"), ("stderr", f"{name}.err.txt")):
        text = out.get(key)
        if not isinstance(text, str) or size(text) <= LIMIT:
            continue
        short = shorten(text, f"scratch/out/{file}")
        if size(short) >= size(text):
            continue
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file).write_text(text, encoding="utf-8", errors="replace")
        new[key] = short
    if new == out:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": new}}


def selftest() -> int:
    import tempfile
    bad, tmp = [], tempfile.mkdtemp()
    ask = lambda stdout, **more: reply({"tool_name": "Bash", "cwd": tmp, "tool_use_id": "toolu_01ABC",       # noqa: E731
                                        "tool_response": {"stdout": stdout, "stderr": "warn", "interrupted": False, "isImage": False, **more}})
    long = "\n".join(f"line {i} " + "x" * 60 for i in range(3000))
    got = ask(long)
    new = got["hookSpecificOutput"]["updatedToolOutput"] if got else {}
    short = new.get("stdout", "")
    kept = Path(tmp) / "scratch" / "out" / "toolu_01ABC.txt"
    bad += ["long output was left alone"] * (not got)
    bad += ["the whole output is not in the file"] * (not kept.is_file() or kept.read_text(encoding="utf-8") != long)
    bad += [f"the short form is {len(short.encode())} bytes, over the budget"] * (len(short.encode()) > KEEP + 2 * WIDE + 400)
    bad += ["the first or last line is gone"] * ("line 0 " not in short or "line 2999 " not in short)
    bad += ["the path is not named"] * ("scratch/out/toolu_01ABC.txt" not in short)
    bad += ["the header does not come first with lines, bytes and tokens"] * (
        not re.match(r"\[trim\.pointer: 3000 lines, \d+ bytes \(~\d+ tokens\)", short))
    bad += ["the marker does not count what was left out"] * (not re.search(r"… \d+ lines, \d+ bytes left out here …", short))
    bad += ["stderr or a flag was changed"] * (new.get("stderr") != "warn" or new.get("interrupted") is not False or new.get("isImage") is not False)
    bad += ["short output was changed"] * (ask("ok\n" * 50) is not None)
    bad += ["an image was changed"] * (ask(long, isImage=True) is not None)
    bad += ["an interrupted command's output was changed"] * (ask(long, interrupted=True) is not None)
    bad += ["another tool's output was changed"] * (reply({"tool_name": "Read", "tool_response": {"stdout": long}}) is not None)
    bad += ["a response that is not an object was changed"] * (reply({"tool_name": "Bash", "tool_response": long}) is not None)
    err = ask("ok", stderr=long)
    loud = err["hookSpecificOutput"]["updatedToolOutput"] if err else {}
    bad += ["long stderr was left alone, or stdout changed with it"] * (
        not err or loud.get("stdout") != "ok" or "line 2999 " not in loud.get("stderr", "") or len(loud.get("stderr", "")) > 6000)
    bad += ["the whole stderr is not in its own file"] * (not (Path(tmp) / "scratch" / "out" / "toolu_01ABC.err.txt").is_file())
    one = ask("y" * 50000 + "END")
    bad += ["one very long line was not cut, or lost its end"] * (
        not one or len(one["hookSpecificOutput"]["updatedToolOutput"]["stdout"]) > 1000
        or not one["hookSpecificOutput"]["updatedToolOutput"]["stdout"].endswith("END"))
    wide = ask("\n".join("z" * 5000 for _ in range(30)))
    bad += ["thirty very long lines blew the budget"] * (not wide or len(wide["hookSpecificOutput"]["updatedToolOutput"]["stdout"]) > KEEP + 2 * WIDE + 400)
    for item in bad:
        print("  " + item)
    print("TRIM POINTER FAILED" if bad else f"TRIM POINTER OK ({len(long.encode())} bytes -> {len(short.encode())})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        answer = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))   # UTF-8, not the codepage
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
