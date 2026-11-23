"""A shell command's long output goes to a file; the session gets its head, its tail and the path.

    PostToolUse hook for the Bash and PowerShell tools:  python -S -B .claude/hooks/trim_pointer.py
    python trim_pointer.py --selftest

RTK shortens the commands it knows. This is the floor under it for every other command: when stdout is
over LIMIT bytes the whole text is written to scratch/out/<tool_use_id>.txt and the session is given the
first HEAD and last TAIL lines with one line between them saying how much was left out and where it is
(Claude Code's `updatedToolOutput`, which replaces what the model sees after the command has run). The
command itself is never changed, so no permission rule, ask rule or guard sees anything different, and
its exit status and stderr are passed through as they were. Output under the limit, images, interrupted
commands and anything this hook does not understand are left exactly alone. A pytest run is told apart: its
tally goes to scratch/out/last-test.txt (the state packet names it), and a failing run over TEST_LIMIT bytes is cut
to its evidence (each failure's header, the line it failed at, its E lines, the FAILED lines and the tally), never
to head and tail, which can cut a failure in half. Standard library only.

PowerShell since 2026-11-23: in every transcript on Max's PC (2026-10-04 to 2026-11-23) reply() would have cut 2,903
Bash outputs by 18,308,510 bytes and, had it covered PowerShell, 264 more by 1,646,807. The hooks page says
updatedToolOutput "also works for built-in tools"; it has not been seen acting on PowerShell in a live session.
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


TALLY = re.compile(r"\b\d+ (passed|failed|errors?|skipped|xfailed|xpassed)\b")
EVIDENCE = re.compile(r"^(E |FAILED |ERROR |_{3,} .+ _{3,}$|={3,} .+ ={3,}$|\S+\.py:\d+:|>\s)")
TEST_LIMIT = 1500


def test_run(text: str) -> str | None:
    """pytest's last tally line ("2 failed, 40 passed in 3.1s"), or None when this is not a pytest run."""
    tallies = [line.strip(" =") for line in text.splitlines() if TALLY.search(line)]
    return tallies[-1] if tallies and ("FAILED" in text or "passed" in tallies[-1] or "failed" in tallies[-1]) else None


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
    text = out["stdout"]
    if out.get("isImage") or out.get("interrupted"):
        return None
    folder = Path(told.get("cwd") or ".") / "scratch" / "out"
    tally, size = test_run(text), len(text.encode("utf-8", "replace"))
    if tally:                                                 # the state packet names the last test run
        folder.mkdir(parents=True, exist_ok=True)
        command = str((told.get("tool_input") or {}).get("command") or "")[:120]
        (folder / "last-test.txt").write_text(f"{tally}  ({command})", encoding="utf-8", errors="replace")
    if size <= (TEST_LIMIT if tally and "FAILED" in text else LIMIT):
        return None
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("tool_use_id") or "out"))[-24:] or "out"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.txt").write_text(text, encoding="utf-8", errors="replace")
    where = f"scratch/out/{name}.txt"
    short = squeeze_tests(text, where) if tally and "FAILED" in text else shorten(text, where)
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
    shell = reply({"tool_name": "PowerShell", "cwd": tmp, "tool_use_id": "toolu_01PS", "tool_response": {"stdout": long, "stderr": ""}})
    bad += ["a long PowerShell output was left whole"] * (shell is None)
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
    bad += ["a short passing run was changed"] * (ask("..........\n10 passed in 0.5s\n") is not None)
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
