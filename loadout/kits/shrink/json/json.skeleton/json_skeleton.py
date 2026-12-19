"""Replaces a shell output over 8,000 bytes that is JSON (or JSON lines) with its skeleton.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/json_skeleton.py
    python json_skeleton.py --selftest

The skeleton keeps every key, the type of every value, an array's length with the shape of its first element,
strings cut to CUT characters, and goes DEPTH levels down. Most of a big JSON answer is repeated shape; the
session sees the shape and reruns the command with ` # all` at its end for the whole. Output that is not JSON,
output under MIN bytes, an interrupted command and a command ending ` # all` pass untouched.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MIN = 8000          # bytes: a smaller output is left alone
CUT = 40            # characters of a string kept
DEPTH = 4           # levels shown


def shape(value, depth: int = 0):
    if isinstance(value, dict):
        if depth >= DEPTH:
            return f"{{...{len(value)} keys}}"
        return {key: shape(item, depth + 1) for key, item in value.items()}
    if isinstance(value, list):
        if not value:
            return "[]"
        if depth >= DEPTH:
            return f"[...{len(value)} items]"
        return {f"[{len(value)} items, first]": shape(value[0], depth + 1)}
    if isinstance(value, str):
        return "str:" + value[:CUT] + ("..." if len(value) > CUT else "")
    return "null" if value is None else type(value).__name__


def parse(text: str):
    try:
        return json.loads(text), ""
    except ValueError:
        pass
    rows = [line for line in text.splitlines() if line.strip()]
    try:
        items = [json.loads(line) for line in rows]
    except ValueError:
        return None, ""
    return (items, "lines") if len(items) > 1 else (None, "")


def reply(ev: dict) -> dict | None:
    out = ev.get("tool_response")
    if (ev.get("tool_name") not in ("Bash", "PowerShell") or kit.command(ev).rstrip().endswith("# all")
            or not isinstance(out, dict) or not isinstance(out.get("stdout"), str) or out.get("isImage")
            or out.get("interrupted")):
        return None
    text = out["stdout"]
    size = len(text.encode("utf-8", "replace"))
    if size <= MIN or not text.lstrip().startswith(("{", "[")):
        return None
    data, kind = parse(text)
    if data is None or not isinstance(data, (dict, list)):
        return None
    skeleton = json.dumps(shape(data), indent=1, ensure_ascii=False)
    if kind:
        skeleton = f"JSON lines, {len(data)} rows; first row:\n" + json.dumps(shape(data[0]), indent=1, ensure_ascii=False)
    note = (f"[json.skeleton: {size} bytes of JSON shown as its skeleton (keys, types, lengths, first element). "
            "Rerun the command with ` # all` at its end for the whole.]")
    return kit.replace(out, skeleton + "\n" + note) if len(skeleton) < size else None


def selftest() -> int:
    def hear(text, command="curl x", **more):
        return reply({"tool_name": "Bash", "tool_input": {"command": command}, "tool_response": {"stdout": text, **more}})
    def said(answer):
        return answer["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if answer else ""
    rows = [{"id": n, "name": "x" * 90, "ok": True, "tags": ["a", "b"], "deep": {"a": {"b": {"c": {"d": 1}}}}} for n in range(200)]
    text = said(hear(json.dumps({"items": rows, "total": 200, "next": None})))
    bad = ["not a skeleton"] * ("[200 items, first]" not in text or '"id": "int"' not in text or "null" not in text)
    bad += ["string not cut"] * ("x" * 41 in text or "str:" + "x" * 40 + "..." not in text)
    bad += ["depth not limited"] * ("{...1 keys}" not in text)
    bad += ["note missing"] * ("# all" not in text)
    lines = said(hear("\n".join(json.dumps(row) for row in rows)))
    bad += ["json lines not handled"] * ("200 rows" not in lines or len(lines) > 1500)
    bad += ["small json cut"] * (hear(json.dumps(rows[:3])) is not None)
    bad += ["non-json cut"] * (hear("{" + "plain text " * 1000) is not None)
    bad += [" # all cut"] * (hear(json.dumps(rows), "curl x # all") is not None)
    bad += ["interrupted cut"] * (hear(json.dumps(rows), interrupted=True) is not None)
    deep = shape({"a": {"b": {"c": {"d": {"e": 1}, "l": [1, 2, 3]}}}})["a"]["b"]["c"]
    bad += ["dict depth cut early or late"] * (deep["d"] != "{...1 keys}" or deep["l"] != "[...3 items]")
    bad += ["empty list not named"] * (shape([]) != "[]" or shape({"k": []}) != {"k": "[]"})
    bad += ["40-char string marked cut"] * (shape("x" * 40) != "str:" + "x" * 40 or not shape("x" * 41).endswith("..."))
    bad += ["non-string stdout not ignored"] * (hear(None) is not None or hear(["{"]) is not None)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire json_skeleton.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "json_skeleton.py").is_file()
            or "json_skeleton.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("JSON SKELETON", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
