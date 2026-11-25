"""The fractal map of every variable that can move Claude Code's output or bill: group -> lever -> row -> verdict.

Usage: levers.py [CLAUDE_BINARY] [SETTINGS_JSON]   writes levers.tsv beside this file and prints counts per group
       levers.py --selftest

Source of truth is the installed binary (its strings name every environment variable it reads), not docs or
memory: docs lag the binary. A lever is kept when its name says it touches tokens, model, effort, thinking,
compaction, cache, output, tools, subagents, skills, memory, context, prompts or timing. SETTINGS_JSON (default
the session folder's .claude/settings.local.json) marks what lean-long already sets. Verdicts come from VERDICTS
below (one line each, with the experiment that decided it); everything else is 'untested' and is a bench row
waiting to be run.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"\b(CLAUDE_CODE_[A-Z0-9_]+|CLAUDE_[A-Z0-9_]+|ANTHROPIC_[A-Z0-9_]+|MAX_[A-Z_]*TOKENS|BASH_[A-Z_]+"
                  r"|DISABLE_[A-Z_]+|ENABLE_[A-Z_]+|MCP_[A-Z_]+)\b")
DROP = re.compile(r"TOKEN_FILE|OAUTH|AUTH_TOKEN|API_KEY|IDENTITY_TOKEN|_URL$|SECRET|SHA256|SOCKET|_PATH$|[a-z]|\d$")
# group, words in the name that put a lever in it (first match wins, so order matters)
GROUPS = [("thinking+effort", "THINK EFFORT"), ("model", "MODEL FAST"), ("compaction", "COMPACT"),
          ("cache", "CACHE"), ("output caps", "MAX_ OUTPUT TOKENS"), ("tools+mcp", "TOOL MCP BASH"),
          ("subagents+background", "SUBAGENT AGENT BACKGROUND BG_ COORDINATOR"), ("skills", "SKILL"),
          ("memory+claude.md", "MEMORY CLAUDE_MD"), ("prompt+context", "PROMPT CONTEXT ATTACHMENT SUGGEST SUMMAR"),
          ("auto mode", "AUTO"), ("timing", "TIMEOUT")]
SETTINGS_LEVERS = ["autoMemoryEnabled", "awaySummaryEnabled", "outputStyle", "promptCacheTtl",
                   "skillListingBudgetFraction", "enabledPlugins", "model", "effortLevel", "alwaysThinkingEnabled",
                   "includeCoAuthoredBy", "cleanupPeriodDays", "permissions.defaultMode", "hooks", "statusLine"]
# lever -> (verdict, decided by). Only levers a bench run actually measured.
VERDICTS = {
    "ENABLE_TOOL_SEARCH": ("SAVES: deferred tools cost ~0 until loaded", "E6 / ticket 15"),
    "skillListingBudgetFraction": ("SAVES: each listed skill ~136 tokens every request", "E6"),
    "CLAUDE_CODE_SUBAGENT_MODEL": ("part of lean-long -24%", "ticket 20; leave-one-out not run (w-ablate)"),
    "CAVEMAN_DEFAULT_MODE": ("COSTS once its load is counted", "E3"),
    "enabledPlugins": ("16 plugins COST; context7 COSTS", "ticket 17"),
    "outputStyle": ("TIE (saved prompts tie a plain ask)", "E7, provisional for output styles"),
}
KW = re.compile(r"TOKEN|MODEL|EFFORT|THINK|COMPACT|CACHE|OUTPUT|TOOL|SUBAGENT|AGENT|SKILL|MEMORY|CONTEXT|BUDGET|PROMPT"
                r"|AUTO|TIMEOUT|BACKGROUND|FAST|ATTACHMENT|CLAUDE_MD|SUGGEST|SUMMAR|MCP|BASH")


def group(name):
    for g, words in GROUPS:
        if any(w in name for w in words.split()):
            return g
    return "other"


def binary_names(binary):
    """(levers, every name): levers pass the keyword filter; every name is all the binary reads."""
    out = subprocess.run(["strings", "-n", "8", str(binary)], capture_output=True, text=True, errors="replace").stdout
    every = {n for n in NAME.findall(out) if not DROP.search(n)}
    return sorted(n for n in every if KW.search(n)), every


def build(names, settings, every=None):
    env = settings.get("env", {})
    every = set(names) if every is None else every
    names = sorted(set(names) | {n for n in env if n in every})   # whatever lean-long sets is a lever
    rows = []
    for n in names + SETTINGS_LEVERS:
        top = n.split(".")[0]
        kind = "setting" if n in SETTINGS_LEVERS else "env"
        sets = env.get(n) if kind == "env" else settings.get(top)
        verdict, by = VERDICTS.get(n, ("untested", ""))
        rows.append(dict(group=group(n.upper()) if kind == "env" else "settings", lever=n, kind=kind,
                         lean_long="" if sets is None else json.dumps(sets)[:40], verdict=verdict, decided_by=by))
    for n in env:                       # set by lean-long but not read by the binary: a plugin's, or a dead name
        if n not in every:
            rows.append(dict(group="not in binary", lever=n, kind="env", lean_long=json.dumps(env[n])[:40],
                             verdict=VERDICTS.get(n, ("not read by Claude Code itself (plugin or dead)", ""))[0],
                             decided_by=VERDICTS.get(n, ("", ""))[1]))
    rows.sort(key=lambda r: (r["group"], r["lever"]))
    return rows


def write(rows, path):
    cols = ["group", "lever", "kind", "lean_long", "verdict", "decided_by"]
    path.write_text("\t".join(cols) + "\n" + "".join("\t".join(str(r[c]) for c in cols) + "\n" for r in rows),
                    encoding="utf-8")


def selftest():
    rows = build(["CLAUDE_CODE_SUBAGENT_MODEL", "MAX_THINKING_TOKENS"],
                 {"env": {"CLAUDE_CODE_SUBAGENT_MODEL": "haiku", "GHM_HOME": "/x", "CLAUDE_CODE_GOAL_X": "0"},
                  "autoMemoryEnabled": False},
                 {"CLAUDE_CODE_SUBAGENT_MODEL", "MAX_THINKING_TOKENS", "CLAUDE_CODE_GOAL_X"})
    by = {r["lever"]: r for r in rows}
    assert by["MAX_THINKING_TOKENS"]["group"] == "thinking+effort" and by["MAX_THINKING_TOKENS"]["verdict"] == "untested"
    assert by["CLAUDE_CODE_SUBAGENT_MODEL"]["lean_long"] == '"haiku"'
    assert by["GHM_HOME"]["group"] == "not in binary"
    assert by["CLAUDE_CODE_GOAL_X"]["group"] == "other"      # read by the binary, missed by the keyword filter
    assert by["autoMemoryEnabled"]["lean_long"] == "false"
    assert not DROP.search("CLAUDE_CODE_SUBAGENT_MODEL") and DROP.search("CLAUDE_CODE_OAUTH_TOKEN")
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit()
    if sys.argv[1:] == ["--verdicts"]:      # only re-stamp verdict/decided_by from VERDICTS; the rows stay as read
        path = HERE / "levers.tsv"
        head, *body = path.read_text(encoding="utf-8").splitlines()
        cols = head.split("\t")
        rows = [dict(zip(cols, line.split("\t"))) for line in body]
        for r in rows:
            if r["lever"] in VERDICTS:
                r["verdict"], r["decided_by"] = VERDICTS[r["lever"]]
        write(rows, path)
        print(f"verdicts {sum(r['verdict'] != 'untested' for r in rows)}; "
              f"untested {sum(r['verdict'] == 'untested' for r in rows)}")
        sys.exit()
    binary = Path(sys.argv[1] if len(sys.argv) > 1 else "/opt/claude-code/bin/claude")
    sfile = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd() / ".claude" / "settings.local.json"
    settings = json.loads(sfile.read_text(encoding="utf-8-sig")) if sfile.is_file() else {}
    rows = build(*binary_names(binary)[:1], settings, binary_names(binary)[1])
    write(rows, HERE / "levers.tsv")
    from collections import Counter
    c = Counter(r["group"] for r in rows)
    for g, n in sorted(c.items(), key=lambda x: -x[1]):
        print(f"{n:4}  {g}")
    print(f"{len(rows)} levers; lean-long sets {sum(bool(r['lean_long']) for r in rows)}; "
          f"verdicts {sum(r['verdict'] != 'untested' for r in rows)}; untested {sum(r['verdict'] == 'untested' for r in rows)}")
