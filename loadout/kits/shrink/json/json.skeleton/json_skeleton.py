"""Replaces a shell output over 8,000 bytes that is JSON (or JSON lines) with its skeleton.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/json_skeleton.py
    python json_skeleton.py --selftest

The skeleton keeps every key, the type of every value, an array's length with the shape of its first element,
strings cut to CUT characters, and goes DEPTH levels down. Most of a big JSON answer is repeated shape, but the one
item that differs is often the answer: so where an array's items hold FEW or fewer different values at one place, all
of them are listed with their counts ("str:ok (199), str:FAILED: disk full (1)"), more than FEW different strings are
counted, and a key that only later items have is shown with how many have it. The whole output is saved in the git
folder (scratch/json/, the newest KEEP) and named under the skeleton; the command with ` # all` at its end prints it
too. Output that is not JSON, output under MIN bytes, an interrupted command and a command ending ` # all` pass
untouched.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MIN = 8000          # bytes: a smaller output is left alone
CUT = 40            # characters of a string kept
DEPTH = 4           # levels shown
FEW = 5             # different values at one place of an array's items: this many or fewer are all listed
KEEP = 50           # saved outputs kept


def plain(value) -> str:
    """A number, true, false or null as it is, a string cut to CUT characters."""
    return "str:" + value[:CUT] + ("..." if len(value) > CUT else "") if isinstance(value, str) else json.dumps(value)


def shape(value, depth: int = 0, others: tuple | list = ()):
    """The shape of `value`; `others`: what stands at the same place in the other items of the array it is in."""
    if isinstance(value, dict):
        if depth >= DEPTH:
            return f"{{...{len(value)} keys}}"
        rows = [o for o in others if isinstance(o, dict)]
        out = {key: shape(item, depth + 1, [o[key] for o in rows if key in o]) for key, item in value.items()}
        late = Counter(key for o in rows for key in o if key not in value)
        for key, n in late.most_common(FEW):                 # keys only later items have: an error's, often
            held = [o[key] for o in rows if key in o]
            out[f"{key} (in {n} of {len(others) + 1})"] = shape(held[0], depth + 1, held[1:])
        if len(late) > FEW:
            out[f"... {len(late) - FEW} more keys"] = "in later items"
        return out
    if isinstance(value, list):
        if not value:
            return "[]"
        if depth >= DEPTH:
            return f"[...{len(value)} items]"
        rest = value[1:] + [x for o in others if isinstance(o, list) for x in o]
        return {f"[{len(value)} items, first]": shape(value[0], depth + 1, rest)}
    seen = Counter(plain(v) for v in (value, *others) if not isinstance(v, (dict, list)))
    if 1 < len(seen) <= FEW:
        return ", ".join(f"{text} ({n})" for text, n in seen.items())
    more = f" ({len(seen)} different)" if len(seen) > 1 and any(isinstance(v, str) for v in others) else ""
    return (plain(value) if isinstance(value, str) else "null" if value is None else type(value).__name__) + more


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


def store(top: Path, text: str) -> Path:
    """The whole output in the git folder, never in the work tree; only the newest KEEP stay."""
    path = kit.home(top) / "scratch" / "json" / f"{hashlib.sha1(text.encode('utf-8', 'replace')).hexdigest()[:12]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", errors="replace")
    for old in sorted(path.parent.glob("*.json"), key=lambda p: p.stat().st_mtime)[:-KEEP]:
        old.unlink(missing_ok=True)
    return path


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
        skeleton = f"JSON lines, {len(data)} rows; first row:\n" + json.dumps(shape(data[0], 0, data[1:]), indent=1, ensure_ascii=False)
    if len(skeleton.encode("utf-8", "replace")) + 300 >= size:   # with its note it would be no shorter
        return None
    note = (f"[json.skeleton: {size} bytes of JSON shown as its skeleton (keys, types, lengths, first element, counts of "
            f"values that differ). The whole output is in {store(kit.root(ev), text)}: search it there, or rerun the "
            "command with ` # all` at its end.]")
    return kit.replace(out, skeleton + "\n" + note)


def selftest() -> int:
    top = kit.sandbox()
    def hear(text, command="curl x", **more):
        return reply({"cwd": str(top), "tool_name": "Bash", "tool_input": {"command": command}, "tool_response": {"stdout": text, **more}})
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
    odd = [{"id": n, "status": "ok", "ok": True, "note": None, "run": {"exit": 0}} for n in range(200)]
    odd[150] = {"id": 150, "status": "FAILED: disk full", "ok": False, "note": "see log", "run": {"exit": 3}, "trace": "boom"}
    text = said(hear(json.dumps(odd)))
    bad += ["another value of a field was hidden behind the first item's"] * (
        not all(x in text for x in ("FAILED: disk full (1)", "ok (199)", "false (1)", "see log (1)", "3 (1)")))
    bad += ["a key only a later item has was not shown"] * ("trace" not in text or "1 of 200" not in text)
    bad += ["the skeleton of a list with an odd item grew long"] * (len(text) > 1500)
    names = said(hear(json.dumps([{"name": f"user {n}", "pad": "x" * 60} for n in range(200)])))
    bad += ["many different strings look like one"] * ("200 different" not in names)
    whole = sorted((kit.home(top) / "scratch" / "json").glob("*.json"))
    bad += ["the whole output was not saved, or its file not named"] * (
        not any(f.read_text(encoding="utf-8") == json.dumps(odd) and str(f) in text for f in whole))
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
