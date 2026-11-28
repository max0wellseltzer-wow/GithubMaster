"""A shell command's long output goes to a file; the session gets its head, its tail and the path.

    PostToolUse hook for the Bash and PowerShell tools:  python -S -B .claude/hooks/trim_pointer.py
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
anything this hook does not understand are left exactly alone. Standard library only. A pytest run is told apart: its
tally goes to scratch/out/last-test.txt (the state packet names it), and a failing run over TEST_LIMIT bytes is cut
to its evidence (each failure's header, the line it failed at, its E lines, the FAILED lines and the tally), never
to head and tail, which can cut a failure in half. Standard library only.

PowerShell since 2026-11-23: in every transcript on Max's PC (2026-10-04 to 2026-11-23) reply() would have cut 2,903
Bash outputs by 18,308,510 bytes and, had it covered PowerShell, 264 more by 1,646,807. The hooks page says
updatedToolOutput "also works for built-in tools"; it has not been seen acting on PowerShell in a live session.
"""

import json
import os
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


TALLY = re.compile(r"\b\d+ (passed|failed|errors?|skipped|xfailed|xpassed)\b")
EVIDENCE = re.compile(r"^(E |FAILED |ERROR |_{3,} .+ _{3,}$|={3,} .+ ={3,}$|\S+\.py:\d+:|>\s)")
TEST_LIMIT = 1500


SUMMARY = re.compile(r"^=*\s*\d+ (passed|failed|errors?|skipped|xfailed|xpassed|deselected|warnings?)"
                     r"(, \d+ \w+)*\s+in \d+(\.\d+)?s\b.*?=*\s*$")


def test_run(text: str) -> str | None:
    """pytest's tally line ("2 failed, 40 passed in 3.1s"), or None when this is not a pytest run. The whole line
    must be pytest's summary and stand among the last three lines: a protocol or a source file printed with cat
    that mentions "FAILED" or "3 passed" is not a test run (2026-11-25, a handoff cut to nothing)."""
    tail = [line for line in text.splitlines() if line.strip()][-3:]
    tallies = [line.strip(" =") for line in tail if SUMMARY.match(line.strip()) and TALLY.search(line)]
    return tallies[-1] if tallies else None


def squeeze_tests(text: str, where: str) -> str:
    """A pytest run cut to its evidence: every failure's header, the line it failed at, its E lines and the tally.
    Tracebacks and test output are the evidence a fix is made from (arXiv 2607.12161: cut redundant retrieval,
    keep dense evidence), so nothing of a failure's own lines is dropped; only passing noise and frame bodies are."""
    kept = [line if len(line) <= WIDE else line[:WIDE] + " …" for line in text.splitlines() if EVIDENCE.match(line)]
    kept.append(f"[trim.pointer: pytest cut to its failures; the whole {len(text.encode())} bytes are in {where}]")
    return "\n".join(kept)


def reply(told: dict) -> dict | None:
    out = told.get("tool_response")
    if told.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    if out.get("isImage") or out.get("interrupted"):
        return None
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("tool_use_id") or "out"))[-24:] or "out"
    # Into the session's folder, whose ignore or exclude file covers scratch/, not the folder a command ran in: in a
    # session with several repos a cd into one of them left untracked files in that repo (2026-11-24, brain).
    here = Path(told.get("cwd") or ".")
    folder = Path(os.environ.get("CLAUDE_PROJECT_DIR") or here) / "scratch" / "out"
    tally = test_run(out["stdout"])
    if tally:                                                 # the state packet names the last test run
        folder.mkdir(parents=True, exist_ok=True)
        command = str((told.get("tool_input") or {}).get("command") or "")[:120]
        (folder / "last-test.txt").write_text(f"{tally}  ({command})", encoding="utf-8", errors="replace")
    failing = bool(tally and re.search(r"^(FAILED|ERROR) ", out["stdout"], re.M))
    new = dict(out)
    for key, file in (("stdout", f"{name}.txt"), ("stderr", f"{name}.err.txt")):
        text, squeeze = out.get(key), failing and key == "stdout"
        if not isinstance(text, str) or size(text) <= (TEST_LIMIT if squeeze else LIMIT):
            continue
        where = f"scratch/out/{file}" if folder.parent.parent == here else (folder / file).as_posix()
        short = squeeze_tests(text, where) if squeeze else shorten(text, where)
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
    session = os.environ.pop("CLAUDE_PROJECT_DIR", None)    # the cases below are a session in tmp itself
    top, repo = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())    # a multi-repo session folder, a cd into a repo
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    far = reply({"tool_name": "Bash", "cwd": str(repo), "tool_use_id": "toolu_01FAR",
                 "tool_response": {"stdout": "\n".join("y" * 70 for _ in range(3000)), "stderr": ""}})
    del os.environ["CLAUDE_PROJECT_DIR"]
    bad += ["after a cd into a repo the output landed in that repo, not the session's folder"] * (
        (repo / "scratch").exists() or not (top / "scratch" / "out" / "toolu_01FAR.txt").is_file()
        or (top / "scratch" / "out" / "toolu_01FAR.txt").as_posix() not in str(far))
    ask = lambda stdout, **more: reply({"tool_name": "Bash", "cwd": tmp, "tool_use_id": "toolu_01ABC",       # noqa: E731
                                        "tool_response": {"stdout": stdout, "stderr": "warn", "interrupted": False, "isImage": False, **more}})
    long = "\n".join(f"line {i} " + "x" * 60 for i in range(3000))
    got = ask(long)
    new = got["hookSpecificOutput"]["updatedToolOutput"] if got else {}
    short = new.get("stdout", "")
    shell = reply({"tool_name": "PowerShell", "cwd": tmp, "tool_use_id": "toolu_01PS", "tool_response": {"stdout": long, "stderr": ""}})
    bad += ["a long PowerShell output was left whole"] * (shell is None)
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
    frames = "\n".join(f"    frame {i} body line" for i in range(60))
    failing = ("============ FAILURES ============\n____ test_rsi ____\n" + frames + "\n>       assert r.value == 57.92\n"
               "E       assert 59.81 == 57.92\ntests/market/test_bars.py:40: AssertionError\n" + "PASSED x\n" * 40 +
               "FAILED tests/market/test_bars.py::test_rsi - assert 59.81 == 57.92\n==== 1 failed, 41 passed in 2.1s ====")
    cut = ask(failing)
    told = (cut or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    for want in ("E       assert 59.81 == 57.92", "tests/market/test_bars.py:40:", "FAILED tests/market", "1 failed, 41 passed",
                 "assert r.value == 57.92", "____ test_rsi ____"):
        bad += [f"the squeezed test run lost {want!r}"] * (want not in told)
    bad += ["frame bodies were kept"] * ("frame 30 body" in told)
    last = Path(tmp) / "scratch" / "out" / "last-test.txt"
    bad += ["the last test run was not recorded"] * (not last.is_file() or "1 failed, 41 passed" not in last.read_text(encoding="utf-8"))
    prose = ("# Protocol\n\n" + "\n".join(f"Step {i}: if the run FAILED, say so; 3 passed means go on." for i in range(200))
             + "\nFAILED tests/x.py::t - an example in a doc\nOnce a run said 2 failed, 40 passed in 3.1s.\n## End\nmore prose\n")
    doc = (ask(prose) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    bad += ["a markdown file naming FAILED and passed was taken for a pytest run"] * (
        "pytest cut" in doc or "Step 0:" not in doc or "more prose" not in doc)
    bad += ["a markdown file was recorded as the last test run"] * ("Protocol" in last.read_text(encoding="utf-8")
                                                                     or "2 failed, 40" in last.read_text(encoding="utf-8"))
    bad += ["a short passing run was changed"] * (ask("..........\n10 passed in 0.5s\n") is not None)
    for item in bad:
        print("  " + item)
    print("TRIM POINTER FAILED" if bad else f"TRIM POINTER OK ({len(long.encode())} bytes -> {len(short.encode())})")
    if session is not None:
        os.environ["CLAUDE_PROJECT_DIR"] = session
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
