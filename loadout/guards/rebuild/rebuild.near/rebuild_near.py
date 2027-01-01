"""rebuild.near: is this new file a second version of the one beside it? The owner is asked before it is written.

    PreToolUse hook (Write, Bash, PowerShell):  python -S -B .claude/hooks/rebuild_near.py --hook
    python rebuild_near.py --selftest

    version   `parser_v2.py`, `parser_new.py` or `parser2.py`, new, in a folder that holds `parser.py`
    package   the first file of `src/shop_feed/`, where `src/shop/` is a package already: its whole name is in the new one

Two of a thing drift apart, and the next session does not know which one runs. Claude makes them when an edit looks
risky. The owner alone knows whether a second one is wanted, so he is asked, and only when his own words in this session
do not already name it. Allowed, Claude is told nothing: no bytes. It needs no graph and no model. Not seen: a second
copy under an unlike name (dupes.graph), and one made with cp or by a program.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".c", ".h", ".cc", ".cpp",
        ".hpp", ".cs", ".swift", ".scala", ".sh", ".ps1", ".vue", ".svelte", ".css", ".html"}
ENDS = re.compile(r"[ _.-]?(?:v?\d{1,2}|[ _.-](?:new|old|copy|backup|bak|final|fixed|improved|updated|rewrite|rewritten|refactored|temp|tmp))$|(?<=[a-z])(?:New|Old|Copy|V\d)$")
SAYS = re.compile(r"\bversions?\b|\bsecond\b|\bnew (?:file|package|module|copy)\b|\bcopy\b|\bbackup\b|\brewrite\b|\bbeside\b|\bseparate\b|\bside by side\b", re.I)


def name_bits(name: str) -> set:
    return set(re.findall(r"[a-z]+|\d+", re.sub(r"([a-z])([A-Z])", r"\1 \2", name).lower()))


def twin_of(path: Path) -> str:
    """The file or package already there that `path`, not there yet, would be a second one of; else ""."""
    if path.exists():
        return ""
    base = ENDS.sub("", path.stem)
    if base and base != path.stem and path.suffix.lower() in CODE and (path.parent / (base + path.suffix)).is_file():
        return base + path.suffix
    here = next((p for p in path.parents if p.parent.name == "src" and p.parent.is_dir()), None)
    if not here or here.exists():
        return ""
    new = name_bits(here.name)
    have = [p.name for p in here.parent.iterdir() if p.is_dir() and name_bits(p.name) and name_bits(p.name) < new]
    return f"src/{max(have, key=len)}/" if have else ""


def reply(ev: dict) -> dict | None:
    given = ev.get("tool_input")
    if ev.get("hook_event_name") != "PreToolUse" or not isinstance(given, dict):
        return None
    if ev.get("tool_name") in kit.SHELL_TOOLS:               # `cat > parser_v2.py`; a copy beside it (cp) is a backup more often than a rewrite
        asks = (reply({**ev, "tool_name": "Write", "tool_input": {"file_path": name}}) for name in kit.writes(ev["tool_name"], given)[:5])
        return None if re.search(r"\b(?:cp|mv|copy|move)\b", str(given.get("command"))) else next(filter(None, asks), None)
    if ev.get("tool_name") != "Write" or not given.get("file_path"):
        return None
    path = Path(str(ev.get("cwd") or ".")) / str(given["file_path"])
    try:
        near = twin_of(path)
        text = kit.said_by_person(kit.transcript(ev)) if near else ""
    except (OSError, ValueError):
        return None
    new = path.name if not near.endswith("/") else f"src/{path.relative_to(next(p for p in path.parents if p.name == 'src')).parts[0]}/" if near else ""
    if not near or SAYS.search(text) or path.name.lower() in text.lower() or name_bits(new.removesuffix(path.suffix).removeprefix("src/")) <= name_bits(text):
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
            f"{new} would be a second {near}, which is there already. You did not ask for a second one. No: Claude changes {near} instead."}}


def selftest() -> int:
    top, bad = kit.sandbox(), []
    for name in ("src/shop/shop.py", "src/shop/uuid.py", "src/shop/step_1.py", "web/app.js"):
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text("x = 1\n", encoding="utf-8")
    log = top / "log.jsonl"
    for name, said, want in (("src/shop/shop_v2.py", "make status faster", True), ("src/shop/shop_new.py", "", True), ("src/shop/shop2.py", "tidy up", True),
                             ("web/appNew.js", "tidy up", True), ("src/shop_feed/core.py", "add a feed", True), ("src/shop_feed/core.py", "add a shop feed package", False),
                             ("src/shop/shop_v2.py", "write shop_v2.py", False), ("src/shop/shop_v2.py", "keep the old one and write a second version", False),
                             ("src/shop/step_2.py", "add the next step", False), ("src/shop/shop.py", "tidy up", False), ("src/shop/renew.py", "tidy up", False),
                             ("src/bill/core.py", "add billing", False), ("web/app.test.js", "test it", False), ("docs/plan.md", "plan it", False)):
        log.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": said}}) + "\n", encoding="utf-8")
        got = reply({"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": str(top), "transcript_path": str(log),
                     "tool_input": {"file_path": str(top / name), "content": "x"}})
        bad += [f"{name} after {said!r}: asked {bool(got)}, not {want}"] * (bool(got) != want)
    for line, want in (("cat > src/shop/shop_v2.py <<'E'\nx = 2\nE", True), ("cp src/shop/shop.py src/shop/shop_old.py", False), ("cat src/shop/shop.py", False)):
        log.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": "make status faster"}}) + "\n", encoding="utf-8")
        got = reply({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(top), "transcript_path": str(log), "tool_input": {"command": line}})
        bad += [f"{line[:40]!r}: asked {bool(got)}, not {want}"] * (bool(got) != want)
    return kit.report("rebuild.near", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if "--selftest" in sys.argv else kit.run(reply)
