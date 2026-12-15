"""cache.price: Say what breaking the warm cache costs before /compact, /model or a tool-list change.

    UserPromptSubmit hook:  python -S -B .claude/hooks/cache_price.py --hook
    python cache_price.py --selftest

Why: card 014 (bred child `cachekeet`: a price at the decision point; extends cache.keep, which asks only at a
model switch and does not copy it). A prompt that starts with /compact, /model, /mcp, /plugin or /reload-plugins
gets one line: the dollars to write the conversation again cold, from `.claude/state/price.json` (budget.meter's
file, kept fresh by that piece's hook). Silent for any other prompt, and when that file is missing, has a fault
or has no price.
Builds the core only: it speaks only where Claude Code passes the slash command to UserPromptSubmit (not checked
for every built-in command); it does not test the 10 percent floor against a billed cache write.
Cost every session: 0 at start; one hook run a prompt (a prefix test; the file is read only for those prompts).
Measured: not measured.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

ACTIONS = ("/compact", "/model", "/mcp", "/plugin", "/reload-plugins")


def reply(ev: dict) -> dict | None:
    words = kit.prompt(ev).strip().split()
    if ev.get("hook_event_name") != "UserPromptSubmit" or not words or words[0] not in ACTIONS:
        return None
    try:
        got = json.loads((kit.root(ev) / ".claude" / "state" / "price.json").read_text(encoding="utf-8"))
        usd, tokens = float(got["next_turn_usd_cold"]), int(got["context_tokens"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return kit.context("UserPromptSubmit", f"[cache.price] {words[0]} breaks the warm cache: the next request writes "
                       f"{tokens:,} tokens again, about ${usd:.2f} at the cold price (cache.keep asks at a model switch).")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, name="UserPromptSubmit": {"hook_event_name": name, "cwd": str(top), "prompt": text}
    bad = ["spoke with no price file"] * (reply(ev("/compact")) is not None)
    (top / ".claude" / "state").mkdir(parents=True)
    (top / ".claude" / "state" / "price.json").write_text('{"context_tokens": 80000, "next_turn_usd_cold": 0.5}', encoding="utf-8")
    text = (reply(ev("/compact now")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"no price said: {text!r}"] * ("$0.50" not in text or "80,000" not in text)
    bad += ["spoke on a plain prompt"] * (reply(ev("fix the bug")) is not None)
    bad += ["spoke on /compactor"] * (reply(ev("/compactor")) is not None)
    bad += ["spoke on a Stop event"] * (reply(ev("/compact", "Stop")) is not None)
    (top / ".claude" / "state" / "price.json").write_text('{"fault": "no price"}', encoding="utf-8")
    bad += ["spoke on a fault"] * (reply(ev("/model")) is not None)
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "cache_price.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "cache_price.py").is_file())
    return kit.report("CACHE PRICE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
