"""The hook behind the arm hook:names. After an edit that takes a function's name away, it lists lines elsewhere that may still
reach it by a part of that name: `clean-rows` for clean_rows, `app.py sync` or 'do_' for do_sync. Silent when there are none.
"""
import json
import os
import re
import sys

DEF = re.compile(r"(?:\bdef|\bclass|\bfunction)\s+(\w+)|^(\w+)\s*\(\)\s*\{", re.M)
SKIP = {".git", "node_modules", "__pycache__", ".venv", "dist", "build"}


def defined(text: str) -> set[str]:
    return {a or b for a, b in DEF.findall(text)}


def pattern(name: str) -> re.Pattern:
    words = [w.lower() for w in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", name)]
    ways = [r"[\W_]?".join(words)]                                                    # clean-rows, cleanRows
    ways += [w for w in words[1:] if len(w) > 3]                                       # sync
    ways += [re.escape(name[:m.end()]) + r"['\"{$%]" for m in re.finditer("_", name)]   # 'do_' + ..., f"do_{...}"
    return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(ways) + r")(?![A-Za-z0-9])|" + ways[-1], re.I)


def near(top: str, name: str, new: str) -> list[str]:
    out, find = [], pattern(name)
    for folder, below, files in os.walk(top):
        below[:] = [d for d in below if d not in SKIP]
        for f in sorted(files):
            full = os.path.join(folder, f)
            if os.path.getsize(full) > 300_000:
                continue
            with open(full, encoding="utf-8", errors="replace") as h:
                out += [f"{os.path.relpath(full, top)}:{n}: {line.strip()[:110]}" for n, line in enumerate(h, 1) if find.search(line) and new not in line]
    return out


if __name__ == "__main__":
    ask = json.load(sys.stdin)
    old, new = ask["tool_input"].get("old_string", ""), ask["tool_input"].get("new_string", "")
    for name in sorted(defined(old) - defined(new)):
        lines = near(ask["cwd"], name, next(iter(defined(new) - defined(old)), "\0"))
        if lines:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
                  f"{name} is gone. These lines may still reach it by a part of its name; check each before you call the rename done:\n" + "\n".join(lines[:8])}}))
            break
