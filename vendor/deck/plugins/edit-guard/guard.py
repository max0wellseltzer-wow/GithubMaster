"""PreToolUse hook for Edit, MultiEdit and Write: gauge first (an edit that would break a .py, .json or .toml file is
refused with the line), then editfix (old text off by whitespace is matched to the file; a miss comes back with the
closest lines). Fails open: any error lets the call through untouched. Output per code.claude.com/docs/en/hooks,
PreToolUse decision control."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class Event:
    def __init__(self, data: dict):
        self.tool = str(data.get("tool_name") or "")
        inp = data.get("tool_input")
        self.inp = inp if isinstance(inp, dict) else {}
        self.sid = str(data.get("session_id") or "")


def answer(data: dict) -> tuple:
    """(hook output, what fired as "brace:kind"), or ("", "") when the call goes through untouched."""
    from edit_guard import editfix, gauge
    ev = Event(data)
    for brace in (gauge, editfix):
        got = brace.pre_tool(ev)
        if not got:
            continue
        if got.get("deny"):
            return json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": f"edit-guard {brace.NAME}: {got['deny']}"}}), f"{brace.NAME}:deny"
        if got.get("input"):  # no permissionDecision: the user's own permission rules still decide the edit
            out = {"hookEventName": "PreToolUse", "updatedInput": got["input"],
                   "additionalContext": "edit-guard matched your edit's old text to the file's exact whitespace."}
            return json.dumps({"hookSpecificOutput": out}), f"{brace.NAME}:rewrite"
    return "", ""


def note_fired(fired: str, tool: str) -> None:
    """One line per call the guard changed, in EDIT_GUARD_HOME (or CLAUDE_PLUGIN_DATA)/fired.jsonl, so a head-to-head
    can show the guard ran in its own arm."""
    import time
    base = os.environ.get("EDIT_GUARD_HOME") or os.environ.get("CLAUDE_PLUGIN_DATA")
    if not base:
        return
    brace, kind = fired.split(":")
    try:
        os.makedirs(base, exist_ok=True)
        with open(os.path.join(base, "fired.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time(), 3), "brace": brace, "kind": kind, "tool": tool}) + "\n")
    except OSError:
        pass


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        out, fired = answer(data) if isinstance(data, dict) else ("", "")
    except Exception:  # noqa: BLE001 a broken guard never blocks an edit
        return 0
    if out:
        note_fired(fired, str(data.get("tool_name") or ""))
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
