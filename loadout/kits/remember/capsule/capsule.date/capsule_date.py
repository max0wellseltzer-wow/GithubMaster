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
MSG, DONE = 2000, 20      # characters kept of one message; delivered capsules kept (the file never grows without end)


def trimmed(items: list) -> list:
    """Every waiting capsule, and only the newest DONE delivered ones."""
    gone = [i for i in items if i["done"]]
    return [i for i in items if not i["done"] or i in gone[-DONE:]]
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
        items.append({"date": got.group(1), "msg": got.group(2).strip()[:MSG], "made": today, "done": False})
        kit.save(top, STATE, {"items": trimmed(items)})
        return kit.context("UserPromptSubmit", f"[capsule] stored for {got.group(1)}: {got.group(2).strip()}")
    due = [i for i in items if not i["done"] and i["date"] <= today]
    if not due:
        return None
    for i in due:
        i["done"] = True
    kit.save(top, STATE, {"items": trimmed(items)})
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
    said = text(reply(ev("UserPromptSubmit", prompt="capsule: 2026-06-01 on the day"), "2026-04-01"))
    bad += ["store not confirmed"] * (said != "[capsule] stored for 2026-06-01: on the day")
    bad += ["not shown on its own date"] * ("on the day" not in text(reply(ev("SessionStart"), "2026-06-01")))
    for n in range(30):
        reply(ev("UserPromptSubmit", prompt=f"capsule: 2026-01-01 m{n}"), "2026-01-01")
    reply(ev("UserPromptSubmit", prompt="capsule: 2099-01-01 " + "z" * 5000), "2026-01-01")
    reply(ev("SessionStart"), "2026-02-01")
    kept = kit.load(top, STATE)["items"]
    bad += ["delivered capsules pile up without end"] * (sum(i["done"] for i in kept) > DONE)
    bad += ["a waiting capsule was dropped"] * (not any(i["date"] == "2099-01-01" for i in kept))
    bad += ["a huge capsule message was kept whole"] * any(len(i["msg"]) > MSG for i in kept)
    bad += ["the newest delivered capsule was dropped"] * (not any(i["msg"] == "m29" for i in kept))
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire capsule_date.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "capsule_date.py").is_file()
            or "capsule_date.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("CAPSULE DATE", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif sys.argv[1:2] == ["list"]:
        for i in kit.load(kit.root({}), STATE).get("items", []):
            print(i["date"], "delivered" if i["done"] else "waiting", i["msg"])
    else:
        kit.run(reply)
