"""trim.jsonkeys: replaces a big JSON result with its key skeleton and first array item; the whole goes to the git folder.

    PostToolUse hook (Bash and mcp__ tools):  python -S -B .claude/hooks/trim_jsonkeys.py --hook
    python trim_jsonkeys.py --selftest

Card 232, bred from trim.novel x tools.codemode (grafting). Keeps the shape of a big JSON result: every key path, its
type, each array's length, and the first item of each array. The whole text is stored at
<git folder>/scratch/json/<hash>.json, named in the note. Results of 6,000 bytes or less, and text that is not JSON,
pass untouched. A Bash result is replaced through updatedToolOutput; an mcp__ result through updatedMCPToolOutput.
Cost every session: one hook run per big result, nothing read at start.
Measured: not measured.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FLOOR = 6000


def skeleton(value, path: str = "$", out: list | None = None) -> list:
    out = [] if out is None else out
    if isinstance(value, dict):
        out.append(f"{path}: object, {len(value)} keys")
        for key, item in value.items():
            skeleton(item, f"{path}.{key}", out)
    elif isinstance(value, list):
        out.append(f"{path}: array, {len(value)} items")
        if value:
            skeleton(value[0], f"{path}[0]", out)
    else:
        out.append(f"{path}: {type(value).__name__}")
    return out


def body(response) -> str:
    if isinstance(response, str):
        return response
    if isinstance(response, dict) and "stdout" in response:
        return str(response["stdout"] or "")
    return json.dumps(response)


def reply(ev: dict) -> dict | None:
    response = ev.get("tool_response")
    raw = body(response)
    size = len(raw.encode("utf-8"))
    if size <= FLOOR:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    top = kit.root(ev)
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
    whole = kit.home(top) / "scratch" / "json" / f"{digest}.json"
    whole.parent.mkdir(parents=True, exist_ok=True)
    whole.write_text(raw, encoding="utf-8")
    text = f"[trim.jsonkeys] {size} bytes of JSON; skeleton below, the whole is at {whole}\n" + "\n".join(skeleton(data))
    if str(ev.get("tool_name") or "").startswith("mcp__"):
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedMCPToolOutput": text}}
    return kit.replace(response, text)


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, tool="Bash": {"cwd": str(top), "tool_name": tool, "tool_response": {"stdout": text, "stderr": ""}}
    doc = {"meta": {"version": 3}, "items": [{"id": n, "name": "n" * 40} for n in range(200)]}
    raw = json.dumps(doc)
    skel = skeleton(doc)
    bad = []
    for path in ("$.meta.version", "$.items[0].id", "$.items[0].name"):
        bad += [f"key path {path} is missing from the skeleton"] * (not any(line.startswith(path + ":") for line in skel))
    bad += ["an array length is missing"] * ("$.items: array, 200 items" not in skel)
    out = reply(ev(raw))
    bad += ["a big JSON result was not replaced"] * (out is None)
    bad += ["the whole was not stored"] * (not any((kit.home(top) / "scratch" / "json").glob("*.json")))
    mcp = reply(ev(raw, "mcp__x__y")) or {}
    bad += ["an mcp result went to the Bash field"] * ("updatedMCPToolOutput" not in mcp.get("hookSpecificOutput", {}))
    bad += ["a small JSON result was replaced"] * (reply(ev('{"a": 1}')) is not None)
    bad += ["text that is not JSON was replaced"] * (reply(ev("x" * 9000)) is not None)
    return kit.report("TRIM JSONKEYS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
