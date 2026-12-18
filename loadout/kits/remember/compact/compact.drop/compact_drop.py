"""Context garbage collection: before a compaction, the tool outputs nothing later referred to are named, to drop.

    PreCompact hook:  python -S -B .claude/hooks/compact_drop.py
    python compact_drop.py --selftest

A garbage collector frees what nothing points to any more. A session's context has the same garbage: a listing it
glanced at, a file it read and never named again, a search whose hits it ignored. When the context fills, the summary
that replaces it is written by a model that cannot tell the dead outputs from the live ones, and carries some of the
dead along, to be read back on every turn after. This hook reads the transcript (transcript_path) and, for each tool
output of at least SIZE bytes, takes its marks: the paths and long names (MARK characters or more) it holds that the
call that asked for it did not, and that the session had not written before it (a name it already knew proves
nothing about this output). An output none of whose marks appear in anything the session wrote afterwards (its
text, and the inputs of its later tool calls) was never used: nothing points to it. The newest RECENT outputs are
kept whatever they hold (they may be in use now). What this hook prints becomes instructions for the summary (the
Claude Code hooks reference, PreCompact): the SHOWN largest dead outputs, by tool, what was asked and size, to be
left out or cut to one line. An output with no mark (a bare number, a status) is never called dead: nothing could
point to it. nearest: compact.base (what the summary must keep); delta: here it is what the summary can drop, found
by reference, not by kind. index.bloom counts lines seen twice; this counts outputs never used once.
Cost: nothing but at a compaction, then at most SHOWN lines of instructions. Standard library only.
"""

import json
import re
import sys
from pathlib import Path

SIZE = 1500                                                # bytes: a smaller output is cheap to carry
MARK = 8                                                   # characters: a shorter name is too common to point
RECENT = 5
SHOWN = 15
NAMES = re.compile(r"[\w./\\-]*[/\\][\w./\\-]+|[A-Za-z_][A-Za-z0-9_]{%d,}" % (MARK - 1))


def marks(text: str, asked: str) -> set[str]:
    return {m.strip("./\\") for m in NAMES.findall(text) if len(m) >= MARK and m not in asked}


def block_text(content) -> str:
    """A tool result's content as plain text: a string, or the text parts of a list of blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(block_text(part.get("text") if part.get("type") == "text" else part.get("content"))
                         for part in content if isinstance(part, dict))
    return ""


def dead(lines: list[str]) -> list[tuple[str, str, int]]:
    """(tool, what was asked, bytes) for each large output nothing later refers to, largest first."""
    asks, outputs, written = {}, [], []                      # written: what the session wrote, in order
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        message = event.get("message") if isinstance(event, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if event.get("type") == "assistant" and part.get("type") == "tool_use":
                given = json.dumps(part.get("input") or {})
                asks[part.get("id")] = (str(part.get("name")), given)
                written.append(given)
            elif event.get("type") == "assistant" and part.get("type") == "text":
                written.append(str(part.get("text") or ""))
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in asks:
                outputs.append((asks[part["tool_use_id"]], block_text(part.get("content")), len(written)))
    out = []
    for (tool, given), body, at in outputs[:-RECENT] if RECENT else outputs:
        size = len(body.encode("utf-8", "replace"))
        before = "\n".join(written[:at])
        found = {mark for mark in marks(body, given) if mark not in before}     # a name known before proves nothing
        if size < SIZE or not found:
            continue
        later = "\n".join(written[at:])
        if not any(mark in later for mark in found):
            out.append((tool, given, size))
    return sorted(out, key=lambda row: -row[2])


def reply(told: dict) -> str:
    if told.get("hook_event_name") != "PreCompact":
        return ""
    try:
        lines = Path(str(told.get("transcript_path") or "")).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    found = dead(lines)
    if not found:
        return ""
    total = sum(row[2] for row in found)
    shown = "\n".join(f"- {tool} {given[:120]}  ({size:,} bytes)" for tool, given, size in found[:SHOWN])
    return (f"compact.drop: {len(found)} tool outputs ({total:,} bytes) were never referred to again: no path or name "
            f"in them appears in anything written after. Leave them out of the summary, or give each one line at most:\n{shown}")


def selftest() -> int:
    import tempfile
    bad = []
    def use(ident, name, given):
        return json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": ident, "name": name, "input": given}]}})
    def result(ident, body):
        return json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": ident, "content": body}]}})
    def said(text):
        return json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})
    listing = "\n".join(f"vendor/pkg_{n}/module_{n}.py" for n in range(100))
    source = "def compute_invoice_total(items):\n" + "    return sum(item.price for item in items)\n" * 40
    lines = [use("1", "Bash", {"command": "find vendor"}), result("1", listing),
             use("2", "Read", {"file_path": "src/billing.py"}), result("2", source),
             said("compute_invoice_total sums the prices; I will change it."),
             use("3", "Bash", {"command": "wc -l big.log"}), result("3", "1234567 big.log\n" * 200)]
    lines += [x for n in range(RECENT) for x in (use(f"r{n}", "Bash", {"command": f"ls {n}"}), result(f"r{n}", listing))]
    found = dead(lines)
    asked = [given for _, given, _ in found]
    bad += ["an output never referred to was kept"] * (not any("find vendor" in a for a in asked))
    bad += ["an output referred to later was dropped"] * any("billing.py" in a for a in asked)
    bad += ["a recent output was dropped"] * any('"ls ' in a for a in asked)
    bad += ["an output with no mark was dropped"] * any("big.log" in a for a in asked)
    path = Path(tempfile.mkdtemp()) / "t.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    text = reply({"hook_event_name": "PreCompact", "transcript_path": str(path)})
    bad += ["the instructions did not name the dead output"] * ("find vendor" not in text)
    bad += ["another event was answered"] * bool(reply({"hook_event_name": "Stop", "transcript_path": str(path)}))
    for item in bad:
        print("  " + item)
    print("COMPACT DROP FAILED" if bad else "COMPACT DROP OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        said = reply(event)
        if said:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(said)
    except Exception:                                        # no instruction is better than a wrong one
        pass
    sys.exit(0)
