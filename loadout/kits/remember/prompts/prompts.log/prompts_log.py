"""A ring of the last 30 prompts; after a clear or compact the session is shown the last three.

    UserPromptSubmit hook:  python -S -B .claude/hooks/prompts_log.py --hook     appends the prompt
    SessionStart hook:      python -S -B .claude/hooks/prompts_log.py --hook     source clear|compact: shows three
    python prompts_log.py [N]                                                    lists the last N (default 30)
    python prompts_log.py --selftest

Kept in the git folder (prompts-log.json), first 500 characters of each prompt, with time and session_id.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "prompts-log.json"
KEEP = 30


def line(item: dict) -> str:
    return f"{item['time']} {item['session'][:8]} {' '.join(item['prompt'].split())[:100]}"


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    items = kit.load(top, STATE).get("items", [])
    if ev.get("hook_event_name") == "UserPromptSubmit":
        if kit.prompt(ev).strip():
            items.append({"time": time.strftime("%Y-%m-%d %H:%M"), "session": str(ev.get("session_id") or ""),
                          "prompt": kit.prompt(ev)[:500]})
            kit.save(top, STATE, {"items": items[-KEEP:]})
        return None
    if ev.get("source") not in ("clear", "compact") or not items:
        return None
    return kit.context("SessionStart", "[prompts.log] last prompts before this:\n" + "\n".join(line(i) for i in items[-3:]))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), "session_id": "abcdefgh1", **kw}
    bad = ["spoke with empty log"] * (reply(ev("SessionStart", source="clear")) is not None)
    for n in range(35):
        reply(ev("UserPromptSubmit", prompt=f"p{n} " + "x" * 600))
    items = kit.load(top, STATE)["items"]
    bad += ["ring not 30"] * (len(items) != KEEP or items[-1]["prompt"][:3] != "p34" or len(items[0]["prompt"]) != 500)
    bad += ["spoke on startup"] * (reply(ev("SessionStart", source="startup")) is not None)
    got = kit.context("x", "")  # shape only
    said = (reply(ev("SessionStart", source="compact")) or got)["hookSpecificOutput"]["additionalContext"].splitlines()
    bad += ["not three lines"] * (len(said) != 4 or "p34" not in said[-1] or "p32" not in said[1])
    reply(ev("UserPromptSubmit", prompt="   "))
    bad += ["a blank prompt was logged"] * (len(kit.load(top, STATE)["items"]) != KEEP or kit.load(top, STATE)["items"][-1]["prompt"][:3] != "p34")
    bad += ["a prompt event spoke"] * (reply(ev("UserPromptSubmit", prompt="hello", source="clear")) is not None)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire prompts_log.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "prompts_log.py").is_file()
            or "prompts_log.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("PROMPTS LOG", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif "--hook" in sys.argv:
        kit.run(reply)
    else:
        n = int(sys.argv[1]) if sys.argv[1:2] and sys.argv[1].isdigit() else KEEP
        print("\n".join(line(i) for i in kit.load(kit.root({}), STATE).get("items", [])[-n:]))
