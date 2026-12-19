"""PreToolUse hook for Read: let the read through, with its `limit` cut to at most the number of lines given as
the first argument (40 when none is given). Used by the live model `cap`; wired to nothing else."""
import json
import sys

try:
    call = json.load(sys.stdin)
    lines = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    asked = dict(call.get("tool_input") or {})
    asked["limit"] = min(int(asked.get("limit") or lines), lines)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                             "updatedInput": asked}}))
except (ValueError, TypeError, OSError):
    pass        # a hook that cannot read its input changes nothing
