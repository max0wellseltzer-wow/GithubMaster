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
Carries the brief size note (a brief over 4000 bytes, or naming no file path) from route.briefsize (folded 2026-12-18).
Carries the relative-to-absolute path rewrite from route.cwdpin (folded 2026-12-18). Both are off unless
GHM_PASTECAP_EXTRA lists them ("size", "abs", or "size,abs"); the abs mode answers with updatedInput, so see
route's README: only one piece per stack should rewrite the Task prompt. Cost: unchanged when the variable is unset.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RUN = 40
LIMIT = 4000
FILE = re.compile(r"[\w.-]+/[\w./-]+|[\w-]+\.(?:py|md|txt|json|tsv|toml|yaml|yml|ts|js|go|rs|sh|sql|html|css)\b")
REL = re.compile(r"(?<![\w./-])((?:\.{1,2}/)?[\w.-]+(?:/[\w.-]+)+)")


def extra() -> set:
    return {w.strip() for w in os.environ.get("GHM_PASTECAP_EXTRA", "").split(",") if w.strip()}


def size_note(text: str) -> str:
    """Why a brief is flagged ("" when it passes), worded to follow 'this brief'."""
    size = len(text.encode("utf-8"))
    why = ([f"is {size} bytes, over {LIMIT}"] if size > LIMIT else []) + ([] if FILE.search(text) else ["names no file path"])
    return " and ".join(why)


def absolute(text: str, cwd: Path) -> tuple:
    """The brief with each relative path that exists under cwd made absolute, and the (old, new) pairs."""
    done = []

    def fix(match: re.Match) -> str:
        found = cwd / match.group(1)
        if not found.exists():
            return match.group(1)
        done.append((match.group(1), str(found.resolve())))
        return str(found.resolve())

    return REL.sub(fix, text), done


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
    top, more = kit.root(ev), extra()
    hits = []
    for block in blocks(text):
        for name in matches(top, block)[:1]:
            hits.append(f"{name} ({len(block.encode('utf-8'))} bytes)")
    lines = ["route.pastecap: the brief pastes " + "; ".join(hits) + ". Name the path to the worker instead of pasting it."] if hits else []
    why = size_note(text) if "size" in more and text else ""
    lines += [f"route.pastecap: this brief {why}. Spawn not blocked."] * bool(why)
    out = {"additionalContext": "\n".join(lines)} if lines else {}
    if "abs" in more and text:
        new, done = absolute(text, Path(ev.get("cwd") or os.getcwd()).resolve())
        if done:
            out["updatedInput"] = {**ask, "prompt": new}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", **out}} if out else None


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
    os.environ["GHM_PASTECAP_EXTRA"] = "size,abs"
    (top / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    got = answer(ev("x" * 5000 + " see src/a.py")) or {}
    out = got.get("hookSpecificOutput", {})
    bad += ["size note missing or ungrammatical"] * ("this brief is 5" not in out.get("additionalContext", ""))
    bad += ["existing path not made absolute"] * (str((top / "src" / "a.py").resolve()) not in str((out.get("updatedInput") or {}).get("prompt")))   # the text, not a repr: Windows' \ is doubled in one
    got = answer(ev("please tidy things up")) or {}
    text = got.get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["no-file note ungrammatical"] * ("this brief names no file path." not in text)
    bad += ["missing path rewritten"] * ("updatedInput" in str(got))
    os.environ["GHM_PASTECAP_EXTRA"] = ""
    bad += ["extras spoke while off"] * (answer(ev("tidy up, see src/a.py and " + "y" * 5000)) is not None)
    return kit.report("route.pastecap", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
