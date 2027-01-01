"""trim.ansi: strips terminal colour and cursor escapes from Bash output and keeps the last state of each carriage-return line.

    PostToolUse (Bash) hook:  python -S -B .claude/hooks/trim_ansi.py --hook
    python trim_ansi.py --selftest

Card 231, bred from trim.quiet x trim.echo (crossover). Those two drop banners and echoed input; neither removes colour
codes or progress bars, which this does. Text outside the escapes is unchanged byte for byte, and an output with
nothing to strip passes untouched. A carriage return that ends a line stays (a CRLF file and a diff about line ends say
so with it), and one inside a line hides what stands before it only where a terminal was redrawing the line (redrawn):
an old Mac file, whose lines end in a bare return, keeps them all. When NOTE or more characters of old progress states
are dropped, one line at the end says how to see them; a command ending ` # all` passes whole. Saved bytes are added up in the git folder (trim-ansi.json) for the 2 percent test.
Cost every session: one hook run per Bash call, nothing read at start.
Measured: Replayed 2026-12-19 (trim_bench.py, 147 transcripts, workshop/research/2026-12-18_burst-control/trim-tournament.md):
saves 5,147 B net of trim.pointer and hides no error line; installed here, before trim.pointer.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "trim-ansi.json"
NOTE = 200                  # characters of dropped progress states worth a line of their own
MOVES = re.compile(r"\x1b\[[0-9;]*[A-HJK]")                 # the cursor moved or a line was erased: colour alone is no redraw
STATE_OF = re.compile(r"\d ?%|\b\d+/\d+\b|[\u2800-\u28ff\u2588-\u258f\u2501]")   # 40%, 3/10, a spinner's or a bar's sign
ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")


def redrawn(body: str) -> bool:
    """A line a terminal drew over itself: a cursor code beside its returns, or two or more returns between states of progress."""
    parts = body.split("\r")
    return len(parts) > 1 and bool(MOVES.search(body) or (len(parts) > 2 and sum(bool(STATE_OF.search(p)) for p in parts) >= len(parts) - 1))


def plain(text: str) -> str:
    out = []
    for line in text.split("\n"):
        body, end = (line[:-1], "\r") if line.endswith("\r") else (line, "")
        clean = ESCAPE.sub("", body)
        out.append((clean.rsplit("\r", 1)[-1] if redrawn(body) else clean) + end)
    return "\n".join(out)


def reply(ev: dict) -> dict | None:
    response = ev.get("tool_response")
    if not isinstance(response, dict) or not isinstance(response.get("stdout"), str) or kit.command(ev).rstrip().endswith("# all"):
        return None
    text = response["stdout"]
    clean = plain(text)
    if clean == text:
        return None
    dropped = len(ESCAPE.sub("", text)) - len(clean)
    if dropped >= NOTE:
        clean += "\n" * (not clean.endswith("\n")) + (f"[trim.ansi: {dropped} characters of progress lines drawn over are not shown; "
                                                     "the same command with ` # all` on the end shows them]")
    top = kit.root(ev)
    state = kit.load(top, STATE)
    state["saved"] = int(state.get("saved", 0)) + len(text.encode("utf-8", "replace")) - len(clean.encode("utf-8", "replace"))
    kit.save(top, STATE, state)
    return kit.replace(response, clean)


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text: {"cwd": str(top), "tool_response": {"stdout": text, "stderr": ""}}
    bad = []
    colour = reply(ev("\x1b[31mred\x1b[0m plain"))
    bad += ["colour codes were kept"] * (colour is None or colour["hookSpecificOutput"]["updatedToolOutput"]["stdout"] != "red plain")
    progress = reply(ev("10%\r50%\r100%"))
    bad += ["carriage-return line kept an old state"] * (progress is None or progress["hookSpecificOutput"]["updatedToolOutput"]["stdout"] != "100%")
    bad += ["text outside the escapes changed"] * (plain("\x1b[1m✓ ok\x1b[0m\nline two") != "✓ ok\nline two")
    for name, same in (("a CRLF file", "one\r\ntwo\r\n"), ("a diff of two line ends", "1c1\n< one\n---\n> one\r\n"),
                       ("an old Mac file", "alpha\rbeta\rgamma"), ("an old Mac file with numbers", "row 1\rrow 2\rrow 3"),
                       ("one bare return", "50% of it\rthe rest")):
        bad += [f"{name} lost a carriage return or a line"] * (plain(same) != same)
    bad += ["the closing return of a coloured line was lost"] * (plain("\x1b[31m> one\x1b[0m\r\nx") != "> one\r\nx")
    bad += ["a line redrawn with an erase code kept its old state"] * (plain("\x1b[2K\rold\x1b[2K\rnew") != "new")
    bar = "".join(f"fetch {n:3}% [{'#' * (n // 5):20}]\r" for n in range(0, 101, 2)) + "fetched\nnext\n"
    long = reply(ev(bar))
    shown = long["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if long else ""
    bad += ["dropped progress states were not mentioned"] * ("fetched\nnext" not in shown or "trim.ansi" not in shown or "10%" in shown or len(shown) > 250)
    bad += ["' # all' did not pass whole"] * (reply({**ev(bar), "tool_input": {"command": "make # all"}}) is not None)
    bad += ["a clean output was rewritten"] * (reply(ev("hello\nworld")) is not None)
    bad += ["the saved bytes were not counted"] * (kit.load(top, STATE).get("saved", 0) <= 0)
    return kit.report("TRIM ANSI", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
