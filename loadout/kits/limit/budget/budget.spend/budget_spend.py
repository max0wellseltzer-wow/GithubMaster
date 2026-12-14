"""budget.spend: a call to a paid generation service is refused until the owner sets a spend allowance.

    PreToolUse hook:        python -S -B .claude/hooks/budget_spend.py --hook     Bash, WebFetch, mcp__*
    UserPromptSubmit hook:  python -S -B .claude/hooks/budget_spend.py --hook     `spend: <calls>`
    python budget_spend.py --selftest

Image, video, voice and 3D generators bill per call, and a session told "make any images you need" can spend money
nobody counted. A tool call that names one of SERVICES (in a shell command, a fetched URL, or an MCP tool's name) is
refused with the way to allow it, unless the owner started a message with `spend: <n>`: then n such calls pass, each
counted down, and the session is told how many are left. `spend: 0` stops them again. The allowance lives in the git
folder, never tracked. It cannot see a paid call a script makes on its own; it sees the commands the session types.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "budget-spend.json"
SERVICES = {
    "higgsfield": r"higgsfield", "replicate": r"api\.replicate\.com|\breplicate\b", "fal": r"\bfal\.(ai|run|media)\b",
    "kie.ai": r"\bkie\.ai\b", "openai images": r"api\.openai\.com/v1/(images|videos)", "elevenlabs": r"elevenlabs",
    "runway": r"runwayml|api\.dev\.runwayml", "stability": r"api\.stability\.ai", "luma": r"lumalabs",
    "ideogram": r"ideogram\.ai", "leonardo": r"leonardo\.ai", "midjourney": r"midjourney", "suno": r"\bsuno\b",
    "meshy": r"meshy\.ai", "heygen": r"heygen",
}


def service(ev: dict) -> str:
    """The paid service a tool call names, or ''."""
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    text = " ".join([str(ev.get("tool_name") or ""), kit.command(ev), str(ask.get("url") or "")]).lower()
    return next((name for name, pattern in SERVICES.items() if re.search(pattern, text)), "")


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "UserPromptSubmit":
        found = re.match(r"\s*spend:\s*(\d+)\b", kit.prompt(ev), re.I)
        if not found:
            return None
        kit.save(top, STATE, {"left": int(found.group(1))})
        return kit.context("UserPromptSubmit", f"[budget.spend] allowance set: {found.group(1)} paid generation call(s).")
    name = service(ev)
    if not name:
        return None
    left = int(kit.load(top, STATE).get("left") or 0)
    if left <= 0:
        return kit.deny(f"[budget.spend] this calls {name}, a paid service, and no spend allowance is left. Ask the owner "
                        "what it is worth and how many calls; they allow n calls by starting a message with `spend: <n>`.")
    kit.save(top, STATE, {"left": left - 1})
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "additionalContext": f"[budget.spend] {name}: allowed, {left - 1} paid call(s) left."}}


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bash = lambda cmd: reply(ev("PreToolUse", tool_name="Bash", tool_input={"command": cmd}))
    decision = lambda out: (out or {}).get("hookSpecificOutput", {}).get("permissionDecision", "allow")
    bad = ["spoke on a free command"] * (bash("ls -la") is not None)
    bad += ["let a paid call through with no allowance"] * (
        decision(bash("curl -X POST https://api.replicate.com/v1/predictions -d @a.json")) != "deny")
    bad += ["missed an MCP tool"] * (decision(reply(ev("PreToolUse", tool_name="mcp__higgsfield__generate_video",
                                                          tool_input={}))) != "deny")
    bad += ["missed a fetched URL"] * (decision(reply(ev("PreToolUse", tool_name="WebFetch",
                                                          tool_input={"url": "https://fal.run/fal-ai/flux"}))) != "deny")
    bad += ["did not set"] * ("2 paid" not in str(reply(ev("UserPromptSubmit", prompt="spend: 2 for hero images"))))
    first, second = bash("curl https://api.stability.ai/v2/generate"), bash("curl https://api.stability.ai/v2/generate")
    bad += ["did not count down"] * (not ("1 paid call(s) left" in str(first) and "0 paid" in str(second)))
    bad += ["passed past the allowance"] * (decision(bash("curl https://api.stability.ai/v2/x")) != "deny")
    bad += ["spoke on a plain prompt"] * (reply(ev("UserPromptSubmit", prompt="spend the afternoon on css")) is not None)
    return kit.report("budget.spend", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
