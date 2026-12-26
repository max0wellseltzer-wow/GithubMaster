"""trim.jsonkeys: replaces a big JSON answer of a connected app with its key skeleton and first item; the whole goes to the git folder.

    PostToolUse hook (mcp__ tools; it reads a Bash output too):  python -S -B .claude/hooks/trim_jsonkeys.py --hook
    python trim_jsonkeys.py --selftest

Card 232, bred from trim.novel x tools.codemode (grafting). Keeps the shape of a big JSON result: every key path, its
type, each array's length with every key its items have, a map of like things as one entry ($.*), and the first item
of the first array or map as it stands. The whole text is stored at <git folder>/scratch/json/<hash>.json (the newest
KEEP), named in the note. A connector's answer comes wrapped, a list with one text block: the text inside is read, and
an answer of several blocks passes untouched. So do results of 10,000 bytes or less (a session that wants the values
pays a turn to fetch them), text that is not JSON, one the skeleton does not make at least a third shorter, and a
command ending ` # all`. A Bash result is replaced through updatedToolOutput; an mcp__ result through
updatedMCPToolOutput. The installer wires the mcp__ tools only: json.skeleton does the shell.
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

FLOOR = 10_000
FIRST = 300                 # characters of the first item shown
LIKE = 8                    # an object with this many keys, all holding objects of one shape, is a map of like things
KEEP = 50                   # saved answers kept


def like(value) -> bool:
    """A map from names to things of one kind ({"ana": {...}, "ben": {...}}): one entry says what they all are."""
    if not isinstance(value, dict) or len(value) < LIKE or not all(isinstance(item, dict) for item in value.values()):
        return False
    first = set(next(iter(value.values())))
    return all(2 * len(first & set(item)) >= max(len(first), len(item)) for item in value.values())


def joined(items: list):
    """The first item with the keys only later items have added to it; the first item itself when they are not all objects."""
    if not all(isinstance(item, dict) for item in items):
        return items[0]
    out = {}
    for item in items:
        for key, held in item.items():
            out.setdefault(key, held)
    return out


def first_item(value, path: str = "$"):
    """(path, item) of the first item of the first array, or first entry of the first map of like things; None without one."""
    if isinstance(value, list):
        return (f"{path}[0]", value[0]) if value else None
    if like(value):
        key = next(iter(value))
        return f"{path}.{key}", value[key]
    for key, item in value.items() if isinstance(value, dict) else ():
        found = first_item(item, f"{path}.{key}")
        if found:
            return found
    return None


def skeleton(value, path: str = "$", out: list | None = None) -> list:
    out = [] if out is None else out
    if like(value):
        names = ", ".join(str(key)[:30] for key in list(value)[:3])
        out.append(f"{path}: object, {len(value)} keys ({names}, ...) that hold like things")
        skeleton(joined(list(value.values())), f"{path}.*", out)
    elif isinstance(value, dict):
        out.append(f"{path}: object, {len(value)} keys")
        for key, item in value.items():
            skeleton(item, f"{path}.{key}", out)
    elif isinstance(value, list):
        out.append(f"{path}: array, {len(value)} items")
        if value:
            skeleton(joined(value), f"{path}[0]", out)
    else:
        out.append(f"{path}: {type(value).__name__}")
    return out


def body(response) -> str:
    if isinstance(response, str):
        return response
    if isinstance(response, dict) and "stdout" in response:
        return str(response["stdout"] or "")
    blocks = response.get("content") if isinstance(response, dict) else response
    if isinstance(blocks, list) and len(blocks) == 1 and isinstance(blocks[0], dict) and isinstance(blocks[0].get("text"), str):
        return blocks[0]["text"]
    return ""                                                # several blocks, or a picture: nothing to open


def reply(ev: dict) -> dict | None:
    response = ev.get("tool_response")
    raw = body(response)
    size = len(raw.encode("utf-8", "replace"))
    if size <= FLOOR or kit.command(ev).rstrip().endswith("# all"):
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, (dict, list)):
        return None
    lines = "\n".join(skeleton(data))
    if 3 * len(lines.encode("utf-8", "replace")) > 2 * size:
        return None
    first = first_item(data)
    if first:
        shown = json.dumps(first[1], ensure_ascii=False)
        lines += f"\n{first[0]} is " + shown[:FIRST] + ("..." if len(shown) > FIRST else "")
    top = kit.root(ev)
    digest = hashlib.sha1(raw.encode("utf-8", "replace")).hexdigest()[:12]
    whole = kit.home(top) / "scratch" / "json" / f"{digest}.json"
    whole.parent.mkdir(parents=True, exist_ok=True)
    whole.write_text(raw, encoding="utf-8", errors="replace")
    for old in sorted(whole.parent.glob("*.json"), key=lambda p: p.stat().st_mtime)[:-KEEP]:
        old.unlink(missing_ok=True)
    text = (f"[trim.jsonkeys] {size} bytes of JSON: its keys and types below, no values but the first item's. The whole is in "
            f"{whole}: take the values you need from there (jq, grep, python).\n" + lines)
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
    def told(response, tool="mcp__x__y", **ask):
        got = reply({"cwd": str(top), "tool_name": tool, "tool_input": ask, "tool_response": response}) or {}
        return got.get("hookSpecificOutput", {}).get("updatedMCPToolOutput", "")
    block = [{"type": "text", "text": raw}]
    for shape in (block, {"content": block}, raw):
        bad += [f"a connector's answer was described by its wrapper ({type(shape).__name__})"] * (
            "$.items: array, 200 items" not in told(shape) or '"id": 0' not in told(shape))
    bad += ["two blocks were read as one"] * (told(block + [{"type": "text", "text": "note"}]) != "")
    users = {f"user{n}": {"mail": f"u{n}@example.invalid", "age": n} for n in range(300)}
    text = told([{"type": "text", "text": json.dumps(users)}])
    bad += ["a map of like things was listed key by key"] * (not text or len(text) > 900 or "300 keys" not in text or "$.*.mail" not in text)
    bad += ["an output the skeleton does not shorten was replaced"] * (told(json.dumps({f"key {n} of a flat map": n for n in range(3)} | {"x": {f"k{n}": [n] if n % 2 else n for n in range(900)}})) != "")
    bad += ["' # all' did not pass whole"] * (reply({**ev(raw), "tool_input": {"command": "curl x # all"}}) is not None)
    bad += ["a small JSON result was replaced"] * (reply(ev('{"a": 1}')) is not None)
    bad += ["text that is not JSON was replaced"] * (reply(ev("x" * 9000)) is not None)
    return kit.report("TRIM JSONKEYS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
