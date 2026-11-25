"""ask.py: one claude -p call with no tools, no settings, no MCP; returns the reply and modelUsage (list cost).
Used by every step of ticket 21-e2. A context is given in the prompt, so tokens in context = what the call reads."""
import json
import shutil
import subprocess

SYSTEM = "You answer from the context you are given."


def ask(prompt: str, model: str = "haiku", system: str = SYSTEM) -> tuple[str, dict]:
    out = subprocess.run([shutil.which("claude"), "-p", "--model", model, "--tools", "", "--setting-sources", "",
                          "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
                          "--system-prompt", system, "--output-format", "json"],
                         input=prompt, capture_output=True, text=True, timeout=900)
    d = json.loads(out.stdout)
    u = {"in": 0, "out": 0, "cr": 0, "cw": 0, "usd": 0.0}
    for m in d.get("modelUsage", {}).values():
        u["in"] += m["inputTokens"]; u["out"] += m["outputTokens"]; u["cr"] += m["cacheReadInputTokens"]
        u["cw"] += m["cacheCreationInputTokens"]; u["usd"] += m["costUSD"]
    return d.get("result", ""), u


def load_focus():
    """longrun's focus.py, as recall.focus's installer reads it off the language page (not a copy)."""
    import sys, types
    from pathlib import Path
    kit = Path(__file__).resolve().parents[5] / "loadout" / "kits" / "recall" / "recall.focus"
    sys.path.insert(0, str(kit)); sys.path.insert(0, str(kit.parents[2]))
    import install
    mod = types.ModuleType("focus"); exec(compile(install.focus_source(), "focus.py", "exec"), mod.__dict__)
    sys.modules["focus"] = mod
    return mod
