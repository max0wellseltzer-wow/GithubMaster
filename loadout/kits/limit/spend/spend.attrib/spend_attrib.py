"""spend.attrib: Bytes of tool calls by top directory, top three at turn end.

    Stop hook:  python -S -B .claude/hooks/spend_attrib.py --hook     one systemMessage line, to the owner
    python spend_attrib.py --selftest

Reads the transcript; for each tool call takes its path (file_path, path or notebook_path), maps it to its top
directory under the repo, and adds the bytes of the call plus its result. Calls with no path go to '(none)', paths
outside the repo to '(outside)', so the directory bytes sum to the tool bytes. Prints the top 3 with shares, for the
whole session so far; silent when there are no tool calls or when everything is one directory (the split says nothing).
Builds the core only: bytes of calls and results, not their token cost.
Why: card 130, bred from budget.bill x the found Alchemy compute-governor skill: a split by workload (top directory
touched) that neither the bill nor the skill gives alone.
Cost every session: 0 at start; one hook run per turn.
Measured: not measured. Dies if every call touches the same directory.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


def blocks(path: str):
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    for line in lines:
        try:
            content = json.loads(line)["message"]["content"]
        except (ValueError, KeyError, TypeError):
            continue
        yield from (b for b in content if isinstance(b, dict)) if isinstance(content, list) else ()


def where(top: Path, call: dict) -> str:
    ask = call.get("input") or {}
    raw = next((str(ask[k]) for k in ("file_path", "path", "notebook_path") if ask.get(k)), "")
    if not raw:
        return "(none)"
    p = Path(raw)
    try:
        rel = (p if p.is_absolute() else top / p).relative_to(top)
    except ValueError:
        return "(outside)"
    return rel.parts[0] if len(rel.parts) > 1 else "(root)"


def split(top: Path, transcript: str) -> dict:
    calls, total = {}, {}
    for b in blocks(transcript):
        size = len(json.dumps(b).encode("utf-8"))
        if b.get("type") == "tool_use":
            calls[b.get("id")] = where(top, b)
            key = calls[b.get("id")]
        elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
            key = calls[b["tool_use_id"]]
        else:
            continue
        total[key] = total.get(key, 0) + size
    return total


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    total = split(kit.root(ev), str(ev.get("transcript_path") or ""))
    if len(total) < 2:
        return None
    whole = sum(total.values())
    top3 = sorted(total.items(), key=lambda kv: -kv[1])[:3]
    return {"systemMessage": "spend.attrib: " + ", ".join(f"{d} {n * 100 // whole}% ({n} B)" for d, n in top3)}


def selftest() -> int:
    top = kit.sandbox().resolve()
    tr = top / "t.jsonl"
    use = lambda i, **inp: json.dumps({"message": {"content": [{"type": "tool_use", "id": i, "name": "Read", "input": inp}]}})
    res = lambda i, text: json.dumps({"message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": text}]}})
    ev = {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(tr)}
    bad = []
    tr.write_text("\n".join([use("1", file_path=str(top / "src" / "a.py")), res("1", "x" * 3000),
                             use("2", file_path="docs/b.md"), res("2", "y" * 500),
                             use("3", command="ls"), res("3", "z"),
                             use("4", file_path="/etc/hosts"), res("4", "w")]) + "\n", encoding="utf-8")
    total = split(top, str(tr))
    bad += [f"wrong dirs {sorted(total)}"] * (sorted(total) != ["(none)", "(outside)", "docs", "src"])
    every = sum(len(json.dumps(b).encode()) for b in blocks(str(tr)))
    bad += ["directory bytes do not sum to the tool bytes"] * (sum(total.values()) != every)
    out = reply(ev)
    bad += ["top dir not first"] * (not out or not out["systemMessage"].startswith("spend.attrib: src"))
    tr.write_text("\n".join([use("1", file_path="src/a.py"), res("1", "x"), use("2", file_path="src/b.py"), res("2", "y")])
                  + "\n", encoding="utf-8")
    bad += ["spoke with one directory"] * (reply(ev) is not None)
    tr.write_text("", encoding="utf-8")
    bad += ["spoke with no calls"] * (reply(ev) is not None)
    return kit.report("spend.attrib", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
