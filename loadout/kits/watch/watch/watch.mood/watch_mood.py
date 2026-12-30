"""When the owner's prompt sounds frustrated or repeats a recent one, the session is told to stop and rethink.

    UserPromptSubmit hook:  python -S -B .claude/hooks/watch_mood.py
    python watch_mood.py --selftest

Frustration: phrases like "still broken", "doesn't work", "again", "wtf", "why does", "not working",
"same error"; "!!"; two or more ALL CAPS words, all in the person's own words (hookkit.own_words: not in a long paste);
or the same prompt as one of the last 3. Prompts are kept per
session_id in the git folder (watch-mood.json). Speaks at most once per 3 prompts; silent otherwise.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "watch-mood.json"
SAID = ("[watch.mood] The owner sounds stuck. Stop and restate the problem in one line, re-read the last error in "
        "full, say what you will try differently, then act.")
SIGNS = re.compile(r"still broken|doesn'?t work|does not work|not working|same error|\bagain\b|\bwtf\b|why does|!!", re.I)
SHOUT = re.compile(r"\b[A-Z]{4,}\b")


def reply(ev: dict) -> dict | None:
    text = kit.prompt(ev).strip()
    if not text:
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "none")
    book = kit.load(top, STATE)
    mine = book.get(sid) or {"seen": [], "gap": 3}
    norm = " ".join(text.lower().split())
    own = kit.own_words(text)
    upset = bool(SIGNS.search(own)) or len(SHOUT.findall(own)) >= 2 or norm in mine["seen"]
    gap = min(mine["gap"] + 1, 9)
    speak = upset and gap >= 3
    book.pop(sid, None)
    book[sid] = {"seen": (mine["seen"] + [norm])[-3:], "gap": 0 if speak else gap}
    kit.save(top, STATE, {k: book[k] for k in list(book)[-20:]})
    return kit.context("UserPromptSubmit", SAID) if speak else None


def selftest() -> int:
    top = kit.sandbox()

    def ask(text, sid="s1"):
        return reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": sid, "prompt": text})

    bad = ["spoke on a calm prompt"] * (ask("please add a test") is not None)
    got = ask("it is still broken, wtf")
    bad += ["missed frustration"] * (not got or "stuck" not in got["hookSpecificOutput"]["additionalContext"])
    bad += ["spoke twice in 3 prompts"] * (ask("this doesn't work!!") is not None or ask("NOTHING WORKS HERE") is not None)
    bad += ["silent after 3 prompts"] * (ask("same error again") is None)
    bad += ["missed repeated prompt"] * (ask("run the build", "s2") is not None or ask("Run the  build", "s2") is None)
    bad += ["missed shouting"] * (ask("NOTHING WORKS HERE", "s3") is None)
    bad += ["one shouted word spoke"] * (ask("BUILD quietly please", "s5") is not None)
    bad += ["two shouted words missed"] * (ask("BUILD FAILED so check", "s6") is None)
    paste = "\n".join(f"- again: NOTHING WORKS, same error {n}" for n in range(50))
    bad += ["words in a pasted list were read as the owner's mood"] * (ask("Please sort these.\n\n" + paste, "s7") is not None)
    bad += ["frustration above a pasted list was missed"] * (ask("This is still broken.\n\n" + paste, "s8") is None)
    bad += ["sessions mixed"] * (ask("fine, thanks", "s4") is not None)
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_mood.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['UserPromptSubmit'] if "watch_mood.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['UserPromptSubmit'] and bool(wired))
    return kit.report("WATCH MOOD", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
