"""budget.spend: a call to a paid generation service is refused until the owner sets a spend allowance.

    PreToolUse hook:        python -S -B .claude/hooks/budget_spend.py --hook     Bash, WebFetch, mcp__*
    UserPromptSubmit hook:  python -S -B .claude/hooks/budget_spend.py --hook     `spend: <calls>`
    python budget_spend.py --selftest

Image, video, voice and 3D generators bill per call, and a session told "make any images you need" can spend money
nobody counted. A tool call that reaches one of SERVICES (a program that calls its address or is its own command line,
a fetched URL at that address, or an MCP tool with its name) is refused with the way to allow it, unless the owner
started a message with `spend: <n>`: then n such calls pass, each counted down, and the session is told how many are
left. `spend: 0` stops them again. The allowance lives in the git folder, never tracked. Words are no call: a search, a
note or a commit message that names a service passes (until 2026-12-24 the bare words `replicate`, `elevenlabs`... were
refused). It cannot see a paid call a script makes on its own; it sees the commands the session types.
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
    "higgsfield": r"\bhiggsfield\.(ai|com)\b", "replicate": r"\bapi\.replicate\.com\b", "fal": r"\bfal\.(ai|run|media)\b",
    "kie.ai": r"\bkie\.ai\b", "openai images": r"\bapi\.openai\.com/v1/(images|videos)", "elevenlabs": r"\bapi\.([\w-]+\.)*elevenlabs\.io\b",
    "runway": r"\bapi\.([\w-]+\.)*runwayml\.com\b", "stability": r"\bapi\.stability\.ai\b", "luma": r"\blumalabs\.ai\b",
    "ideogram": r"\bideogram\.ai\b", "leonardo": r"\bleonardo\.ai\b", "midjourney": r"//\S*midjourney", "suno": r"//\S*\bsuno",
    "meshy": r"\bmeshy\.ai\b", "heygen": r"\b(api|upload)\.heygen\.com\b",
}                                                   # the address a paid call goes to
NAMES = {"higgsfield": "higgsfield", "replicate": "replicate", "fal": "fal", "kie": "kie.ai", "elevenlabs": "elevenlabs", "runwayml": "runway",
         "lumalabs": "luma", "ideogram": "ideogram", "midjourney": "midjourney", "suno": "suno", "meshy": "meshy", "heygen": "heygen"}
#                                                     a service's own command line, its library, its MCP server
FREE = {"login", "logout", "auth", "whoami", "help", "--help", "-h", "version", "--version"}
WORDS = set("git gh grep egrep fgrep rg ag sed awk cat bat echo printf head tail less more ls find sort uniq wc tee diff jq touch mkdir "
            "cp mv rm test [ export cd dig host nslookup ping pip pip3".split())      # they read or write words and call nobody
RUNS = r"^(python[\d.]*|node|bun|deno|ruby|perl|php)$"
MOST = 200_000      # characters of a line read for a service it does not name in plain text: 1 MB of nested quotes took the reader
#                     over 20 s of the hook's ten, and a hook that passes its time stops nothing (strainGHM, 2026-12-31)
CALLS = r"request|urlopen|httpx|aiohttp|fetch|axios|http\.client|HTTPSConnection|curl|\.(run|generate|create|subscribe|convert)\w*\("


def at(text: str) -> str:
    """The service whose address stands in the text, or ''."""
    return next((name for name, address in SERVICES.items() if re.search(address, text, re.I)), "")


def spent_by_code(code: str) -> str:
    """The service a program given on the command line calls: its address or its library, and something that calls."""
    if not re.search(CALLS, code, re.I):
        return ""
    used = re.search(r"(?:\bimport|\bfrom|require\()\s*['\"]?@?(" + "|".join(NAMES) + r")\b", code)
    return at(code) or (NAMES[used[1]] if used else "")


def in_shell(command: str) -> str:
    """The service a shell line calls, or ''. Every program the line really runs is asked (hookkit's reader), wrappers
    and quoting taken off; one that only handles words (WORDS) calls nobody."""
    if not at(command) and not re.search("|".join(NAMES), command, re.I) and (len(command) > MOST or "\\" not in command and "$" not in command):
        return ""                                       # nothing here to look for: most commands end at this line
    runs = [[str(word) for word in argv] for argv in kit.commands(command) if argv]
    for argv in runs:
        while len(argv) > 1 and (argv[0] in ("npx", "uvx", "bunx", "pnpx", "pipx", "uv", "run", "dlx") or re.match(RUNS, argv[0]) and argv[1] == "-m"
                                 or argv[0] == "-m" or argv[0] in ("-y", "--yes")):
            argv = argv[1:]
        if argv[0] == kit.OPAQUE:
            found = at(command)
        elif argv[0] in WORDS:
            found = ""
        elif re.match(RUNS, argv[0]):
            found = spent_by_code(" ".join(argv[1:])) if {"-c", "-e", "-r"} & set(argv[1:]) else at(" ".join(argv[1:]))
        else:
            name = argv[0].split("@")[0].lower()
            found = NAMES.get(name, "") if len(argv) > 1 and argv[1] not in FREE else ""
            found = found or at(" ".join(argv[1:]))
        if found:
            return found
    return next((name for argv, code in kit.fed(command) if argv and re.match(RUNS, str(argv[0])) and (name := spent_by_code(str(code)))), "")


def service(ev: dict) -> str:
    """The paid service a tool call reaches, or ''."""
    ask, tool = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}, str(ev.get("tool_name") or "")
    if tool.startswith("mcp__"):
        return next((name for word, name in NAMES.items() if re.search(rf"(?<![a-z]){word}(?![a-z])", tool, re.I)), "")
    return at(str(ask.get("url") or "")) or in_shell(kit.command(ev))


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
    post = "curl -s -X POST https://api.replicate.com/v1/predictions -d @a.json"
    for paid in [post, *kit.disguised(post), "replicate run stability-ai/sdxl prompt=cat", "npx -y elevenlabs tts hello", "http POST api.heygen.com/v2/video/generate",
                 "python3 -c 'import replicate; replicate.run(\"x\")'", "python3 - <<'E'\nimport requests\nrequests.post('https://fal.run/x')\nE",
                 "cat body.json | curl -d @- https://api.us.elevenlabs.io/v1/text-to-speech/x", "node -e \"fetch('https://api.ideogram.ai/generate')\""]:
        bad += [f"let through with no allowance: {paid[:70]}"] * (decision(bash(paid)) != "deny")
    for free in ("grep -rn replicate src", "grep -rn api.replicate.com src | head", 'git commit -m "Replicate the bug from issue 12 in a test"',
                 "git commit -m \"$(cat <<'E'\nReplicate the bug, see api.replicate.com\nE\n)\"", "grep -n elevenlabs notes.md", "cat suno.md; echo heygen",
                 "python3 -m pytest tests/test_replicate.py", "python3 -m unittest tests.replicate", "pip install replicate", "replicate --help",
                 "python3 -c 'print(\"api.replicate.com\")'", "echo 'https://fal.run/x' >> links.txt", "npm test -- heygen", "curl https://example.com/replicate"):
        bad += [f"stopped words that call nobody: {free[:70]}"] * (bash(free) is not None)
    read, reader = [], kit.commands
    kit.commands = lambda line, *more: read.append(line) or [["true"]]             # a line is read or not: no clock needed
    bash("'\"$x`" * (MOST // 5 + 1))
    bad += ["read a long line that names no service: the hook would pass its ten seconds"] * bool(read)
    bash("curl https://api.replicate.com/v1/predictions -d '" + "A" * MOST + "$'")
    bad += ["did not read a long line that names a service"] * (not read)
    kit.commands = reader
    bad += ["an MCP tool that says replicated was stopped"] * (reply(ev("PreToolUse", tool_name="mcp__db__list_replicated_rows", tool_input={})) is not None)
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
