"""Refuses a Write, Edit or MultiEdit of more than 1,000,000 bytes, or of content with NUL bytes, outside scratch/ and data/.

    PreToolUse hook (Write):  python -S -B .claude/hooks/bigwrite_cap.py
    python bigwrite_cap.py --selftest

Codex's apply_patch is read too: the lines it adds, file by file. A model that writes a megabyte into a source file, or binary bytes into text, has gone wrong; the refusal says
where such content belongs. Paths are judged relative to the checkout.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LIMIT = 1_000_000
FREE = ("scratch", "data")


def exempt(top: Path, path: str) -> bool:
    try:
        rel = (Path(path) if Path(path).is_absolute() else top / path).resolve().relative_to(top.resolve())
    except (ValueError, OSError):
        return False
    return rel.parts[:1] in [(name,) for name in FREE]


def patched(patch: str) -> list:
    """(path, added text) for each file of an apply_patch: only its `+` lines are written; a moved file's go where it moves."""
    files: list = []
    for line in patch.split("\n"):
        head = re.match(r"\*\*\* (?:Add File|Update File|Move to): (.+)", line.rstrip())
        if head:
            files.append((head.group(1), []))
        elif files and line.startswith("+"):
            files[-1][1].append(line[1:])
    return [(path, "\n".join(added)) for path, added in files]


def fault(body: str) -> str:
    return "over 1,000,000 bytes" if len(body.encode("utf-8", "replace")) > LIMIT else "with NUL bytes" if "\0" in body else ""


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input")
    if not isinstance(ask, dict):
        return None
    if ev.get("tool_name") == "apply_patch":                    # Codex: {"command": the patch}, paths inside it
        parts = patched(str(ask.get("command") or ""))
    else:
        texts = [ask.get("content"), ask.get("new_string"), ask.get("new_source")] + [e.get("new_string") for e in ask.get("edits") or [] if isinstance(e, dict)]
        parts = [(str(ask.get("file_path") or ask.get("notebook_path") or ""), "".join(x for x in texts if isinstance(x, str)))]
    why = fault("".join(text for _, text in parts))
    if why:                                                     # asked only now: finding the checkout costs a git process
        top = kit.root(ev)
        why = fault("".join(text for path, text in parts if not exempt(top, path)))
    if not why:
        return None
    return kit.deny(f"[bigwrite.cap] Content {why} is not written into the repo's files. Put it in scratch/ or "
                    "data/ (generate it with a script, or write a pointer).")


def selftest() -> int:
    top = kit.sandbox()
    bad = []

    def ask(path: str, content: str) -> dict | None:
        return reply({"cwd": str(top), "tool_input": {"file_path": path, "content": content}})

    bad += ["small write refused"] * (ask(str(top / "a.py"), "x = 1\n") is not None)
    bad += ["big write passed"] * (ask(str(top / "a.py"), "x" * (LIMIT + 1)) is None)
    bad += ["exactly the limit refused"] * (ask(str(top / "a.py"), "x" * LIMIT) is not None)
    bad += ["NUL passed"] * (ask("a.bin", "a\0b") is None)
    bad += ["scratch refused"] * (ask(str(top / "scratch" / "big.txt"), "x" * (LIMIT + 1)) is not None)
    bad += ["data refused"] * (ask("data/blob", "a\0b") is not None)
    bad += ["lookalike folder exempt"] * (ask(str(top / "data2" / "b"), "a\0b") is None)
    bad += ["literal limit moved"] * (ask("a.py", "x" * 1_000_000) is not None or ask("a.py", "x" * 1_000_001) is None)
    bad += ["a path outside the checkout exempt or crashed"] * (ask("/elsewhere/dir/b.py", "a\0b") is None)
    bad += ["big Edit/MultiEdit passed"] * any(reply({"cwd": str(top), "tool_input": t}) is None for t in (
        {"file_path": "a.py", "new_string": "x" * (LIMIT + 1)}, {"file_path": "a.py", "edits": [{"new_string": "a\0b"}]}))
    bad += ["small Edit/MultiEdit refused"] * any(reply({"cwd": str(top), "tool_input": t}) is not None for t in (
        {"file_path": "a.py", "new_string": "x = 1"}, {"file_path": "a.py", "edits": [{"new_string": "y"}, 5]}))
    def patch(*body: str) -> dict | None:       # Codex's editing tool: the whole patch is one `command` string
        return reply({"cwd": str(top), "tool_name": "apply_patch", "tool_input": {"command": "\n".join(["*** Begin Patch", *body, "*** End Patch"])}})

    bad += ["NUL in a Codex patch passed"] * (patch("*** Add File: a.bin", "+a\0b") is None)
    bad += ["big Codex patch passed"] * (patch("*** Update File: a.py", "@@", "+" + "x" * (LIMIT + 1)) is None)
    bad += ["big patch into scratch/ refused"] * (patch("*** Add File: scratch/big.txt", "+" + "x" * (LIMIT + 1)) is not None)
    bad += ["a file moved out of scratch/ passed"] * (patch("*** Update File: scratch/a", "*** Move to: src/a", "@@", "+a\0b") is None)
    bad += ["removing NUL bytes refused"] * (patch("*** Update File: a.py", "@@", "-a\0b", " a\0c", "+ab") is not None)
    bad += ["spoke on no input"] * (reply({}) is not None)
    return kit.report("BIGWRITE.CAP", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
