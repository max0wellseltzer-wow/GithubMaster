"""Time capsules: 'capsule: <YYYY-MM-DD> <message>' is stored and shown in the first session on or after that date.

    UserPromptSubmit hook:  python -S -B .claude/hooks/capsule_date.py --hook     stores the capsule, confirms
    SessionStart hook:      python -S -B .claude/hooks/capsule_date.py --hook     shows each due capsule once
    python capsule_date.py list                                                   all capsules, delivered or not
    python capsule_date.py --selftest

Capsules live in the git folder (capsule-date.json); nothing is tracked.
"""

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "capsule-date.json"
ASK = re.compile(r"^capsule:\s*(\d{4}-\d{2}-\d{2})\s+(\S.*)$", re.S)


def reply(ev: dict, today: str = "") -> dict | None:
    top, today = kit.root(ev), today or datetime.date.today().isoformat()
    items = kit.load(top, STATE).get("items", [])
    if ev.get("hook_event_name") == "UserPromptSubmit":
        got = ASK.match(kit.prompt(ev).strip())
        if not got:
            return None
        try:
            datetime.date.fromisoformat(got.group(1))
        except ValueError:
            return kit.context("UserPromptSubmit", f"[capsule] '{got.group(1)}' is not a date; nothing stored. Use capsule: YYYY-MM-DD message.")
        items.append({"date": got.group(1), "msg": got.group(2).strip(), "made": today, "done": False})
        kit.save(top, STATE, {"items": items})
        return kit.context("UserPromptSubmit", f"[capsule] stored for {got.group(1)}: {got.group(2).strip()}")
    due = [i for i in items if not i["done"] and i["date"] <= today]
    if not due:
        return None
    for i in due:
        i["done"] = True
    kit.save(top, STATE, {"items": items})
    return kit.context("SessionStart", "\n".join(f"[capsule from {i['made']}] {i['msg']}" for i in due))


def text(ev: dict) -> str:
    return ((ev or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = ["spoke on a plain prompt"] * (reply(ev("UserPromptSubmit", prompt="hello")) is not None)
    bad += ["bad date stored"] * ("not a date" not in text(reply(ev("UserPromptSubmit", prompt="capsule: 2026-13-45 x"))))
    reply(ev("UserPromptSubmit", prompt="capsule: 2026-05-01 call Ann"), "2026-04-01")
    reply(ev("UserPromptSubmit", prompt="capsule: 2099-01-01 far"), "2026-04-01")
    bad += ["silent before due"] * (reply(ev("SessionStart"), "2026-04-30") is not None)
    got = text(reply(ev("SessionStart"), "2026-05-02"))
    bad += ["did not show due capsule"] * (got != "[capsule from 2026-04-01] call Ann")
    bad += ["shown twice"] * (reply(ev("SessionStart"), "2026-05-03") is not None)
    return kit.report("CAPSULE DATE", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif sys.argv[1:2] == ["list"]:
        for i in kit.load(kit.root({}), STATE).get("items", []):
            print(i["date"], "delivered" if i["done"] else "waiting", i["msg"])
    else:
        kit.run(reply)
