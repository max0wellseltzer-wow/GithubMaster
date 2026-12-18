"""route.pastecap: Finds big pasted blocks in a subagent brief that match a file in the repo, and names the path to send instead.

    PreToolUse (Task) hook:  python -S -B .claude/hooks/route_pastecap.py --hook     one line, only when a paste matches a file
    python -S -B .claude/hooks/route_pastecap.py --selftest

Card 164, bred from subagents.base x subagent-loadout-trim (crossover: base passes the brief through; loadout-trim says
paste less; this finds the pasted text and names the file the worker can read itself). A pasted block is a fenced block
or a run of over 40 lines outside fences (a blank line ends a run). It counts as a match when its first three non-blank lines occur, as they are,
in a file the git index holds under the checkout. The hook adds one line with the path and the bytes saved, and does
not change the brief. Silent when no block matches, for any other tool, and when no git index can be read.
Floor: right answers no worse on the wide task; the brief is not changed.
Builds the core only: it matches the opening of a block, not the whole block, so an edited paste can still match and an
unrelated file with the same three lines matches too. Cost every session: one hook run per spawn; 0 at start.
Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RUN = 40


def blocks(text: str) -> list:
    """The pasted blocks: every fenced body, and each run of more than 40 non-blank lines outside fences."""
    out, fence, run, inside = [], [], [], False
    for line in text.split("\n") + [""]:
        if line.lstrip().startswith("```"):
            if inside:
                out.append("\n".join(fence))
                fence = []
            inside = not inside
            continue
        if inside:
            fence.append(line)
        elif line.strip():
            run.append(line)
        else:
            if len(run) > RUN:
                out.append("\n".join(run))
            run = []
    return [b for b in out if b.strip()]


def opening(block: str) -> str:
    return "\n".join([line for line in block.split("\n") if line.strip()][:3])


def matches(top: Path, block: str) -> list:
    probe = opening(block)
    if not probe:
        return []
    found = []
    for name in kit.git(top, "ls-files").split("\n"):
        path = top / name
        if name and path.is_file():
            try:
                if probe in path.read_text(encoding="utf-8", errors="strict"):
                    found.append(name)
            except (OSError, UnicodeDecodeError):
                continue
    return found


def answer(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Task":
        return None
    ask = ev.get("tool_input")
    text = str(ask.get("prompt") or "") if isinstance(ask, dict) else ""
    top = kit.root(ev)
    hits = []
    for block in blocks(text):
        for name in matches(top, block)[:1]:
            hits.append(f"{name} ({len(block.encode('utf-8'))} bytes)")
    if not hits:
        return None
    return kit.context("PreToolUse", "route.pastecap: the brief pastes " + "; ".join(hits)
                       + ". Name the path to the worker instead of pasting it.")


def reply(ev: dict) -> dict | None:
    return answer(ev)


def selftest() -> int:
    top = kit.sandbox()
    body = "\n".join(f"def step_{n}(x):\n    return x + {n}" for n in range(30))     # 60 lines
    (top / "src").mkdir()
    (top / "src" / "big.py").write_text(body + "\n", encoding="utf-8")
    kit.git(top, "add", "src")
    ev = lambda text, tool="Task": {"hook_event_name": "PreToolUse", "tool_name": tool,
                                    "tool_input": {"prompt": text}, "cwd": str(top)}
    bad = []
    got = answer(ev("Fix this:\n```\n" + body + "\n```\n"))
    bad += ["a pasted fenced file was not named"] * (got is None or "src/big.py" not in str(got))
    got = answer(ev(body + "\n"))
    bad += ["a pasted unfenced run over 40 lines was not named"] * (got is None or "src/big.py" not in str(got))
    bad += ["a block matching no file was named"] * (answer(ev("```\n" + "\n".join(f"other {n}" for n in range(50))
                                                              + "\n```")) is not None)
    bad += ["a Bash call was checked"] * (answer(ev("cat x", "Bash")) is not None)
    return kit.report("route.pastecap", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
