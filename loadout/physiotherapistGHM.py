"""physiotherapistGHM, GithubMaster's physiotherapist (GHM marks a tool that lives in GithubMaster). Measures a
workspace's MOBILITY: how long the hooks Claude Code runs on its events take, and names one small needle for each
stiff joint. On demand only: there is no start mode and nothing to install.

    python <GithubMaster>/loadout/physiotherapistGHM.py <repo> [<repo> ...]   a table, then one line per finding,
                                                                          exit 1 if any
    python <GithubMaster>/loadout/physiotherapistGHM.py --all <repo>          also probe SessionStart, Stop,
                                                                          SessionEnd, PreCompact and async hooks
    python <GithubMaster>/loadout/physiotherapistGHM.py --selftest

The acupuncturist asks whether work and usage can flow; the physiotherapist asks how fast the workspace moves. It
reads the hooks in <repo>/.claude/settings.json and settings.local.json (`hooks` -> event -> groups of
{matcher?, hooks:[{type:"command", command, timeout?, async?}]}). Each command hook is RUN: $CLAUDE_PROJECT_DIR
(and ${CLAUDE_PROJECT_DIR}) becomes the repo path, shell=True, cwd the repo, CLAUDE_PROJECT_DIR set, a minimal
synthetic event for that hook's event on stdin, PROBE_TIMEOUT seconds at most, RUNS times, the median wall time kept.
A hook on PreToolUse or PostToolUse runs on every tool call, so 300 ms there is paid hundreds of times a session.

Safety: running a hook can do what the hook does, so by default only the cheap, frequent events are probed
(PROBE_EVENTS: PreToolUse, PostToolUse, UserPromptSubmit, Notification, SubagentStart). SessionStart, Stop,
SessionEnd, PreCompact and every `async` hook are skipped, and the skipped ones are printed, unless `--all` is given.
A group with a matcher applies to a tool if re.fullmatch(matcher, tool) or the matcher is "" or "*"; Pre/PostToolUse
hooks are probed with tool "Read" and also with "Bash" when the matcher matches Bash.

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  stiff   a hook on PreToolUse/PostToolUse with a median over STIFF_MS: needle gives the cost per 100 tool calls,
          and `python -S -B` if the command is `python` without -S, else "move the work to an async hook"
  slow    any other probed hook over SLOW_MS: same style
  cramp   a hook that timed out or exited non-zero on the probe (exit code, first stderr line): needle is to run it
          by hand with the shown event
  heavy   the PreToolUse+PostToolUse hooks that match "Bash" together carry over HEAVY_MS (what one shell call
          pays): needle names the 2 largest contributors

Every threshold below is the owner's to change: none is measured, each is a round number.
Cost to a session: 0 bytes. It is run by hand, and a probe takes at most RUNS * PROBE_TIMEOUT seconds per hook.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import statistics
import subprocess
import sys
import time
from pathlib import Path

PROBE_TIMEOUT = 15          # seconds one probe run may take
RUNS = 3
STIFF_MS = 250              # per-tool-call hook median
SLOW_MS = 1000              # any other hook median
HEAVY_MS = 600              # all hooks one Bash call carries
PROBE_EVENTS = ("PreToolUse", "PostToolUse", "UserPromptSubmit", "Notification", "SubagentStart")
PER_CALL = ("PreToolUse", "PostToolUse")
CMD_SHOWN = 70
ERR_SHOWN = 100


def hooks_of(repo: Path) -> list[dict]:
    """Every command hook: {event, matcher, command, async, source}."""
    found = []
    for name in ("settings.json", "settings.local.json"):
        try:
            data = json.loads((repo / ".claude" / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        table = data.get("hooks") if isinstance(data, dict) else None
        if not isinstance(table, dict):
            continue
        for event, groups in table.items():
            for group in groups if isinstance(groups, list) else []:
                if not isinstance(group, dict):
                    continue
                for hook in group.get("hooks") or []:
                    if isinstance(hook, dict) and hook.get("type", "command") == "command" and hook.get("command"):
                        found.append({"event": event, "matcher": group.get("matcher"), "command": str(hook["command"]),
                                      "async": bool(hook.get("async")), "source": name})
    return found


def matches(matcher: str | None, tool: str) -> bool:
    if matcher in (None, "", "*"):
        return True
    try:
        return re.fullmatch(matcher, tool) is not None
    except re.error:
        return False


def tools_for(hook: dict) -> list[str]:
    """The tool names a Pre/PostToolUse hook is probed with; other events carry none."""
    if hook["event"] not in PER_CALL:
        return [""]
    tools = [t for t in ("Read", "Bash") if matches(hook["matcher"], t)]
    if tools:
        return tools
    m = hook["matcher"] or ""
    return [m] if re.fullmatch(r"\w+", m) else ["Read"]


def event_json(event: str, tool: str, repo: Path) -> str:
    body = {"hook_event_name": event, "session_id": "physio-probe", "cwd": str(repo), "transcript_path": ""}
    if event in PER_CALL:
        body["tool_name"] = tool
        body["tool_input"] = {"command": "echo probe"} if tool == "Bash" else {"file_path": str(repo / "README.md")}
        if event == "PostToolUse":
            body["tool_response"] = {}
    elif event == "UserPromptSubmit":
        body["prompt"] = "probe"
    elif event == "SessionStart":
        body["source"] = "startup"
    elif event == "Notification":
        body["message"] = "probe"
    elif event == "SubagentStart":
        body["agent_id"] = "physio-probe"
        body["agent_type"] = "general-purpose"
    return json.dumps(body)


def probe(hook: dict, tool: str, repo: Path) -> dict:
    """Run the hook RUNS times: {ms: median, cramp: reason or '', stdin: the event}."""
    command = hook["command"].replace("${CLAUDE_PROJECT_DIR}", str(repo)).replace("$CLAUDE_PROJECT_DIR", str(repo))
    stdin = event_json(hook["event"], tool, repo)
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
    times, cramp = [], ""
    for _ in range(RUNS):
        start = time.perf_counter()
        try:
            run = subprocess.run(command, shell=True, cwd=repo, env=env, input=stdin, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=PROBE_TIMEOUT)
        except subprocess.TimeoutExpired:
            times.append(PROBE_TIMEOUT * 1000.0)
            cramp = f"timed out after {PROBE_TIMEOUT}s"
            break
        except OSError as error:
            cramp = f"could not run: {error}"
            break
        times.append((time.perf_counter() - start) * 1000)
        if run.returncode != 0 and not cramp:
            lines = run.stderr.strip().splitlines()
            cramp = f"exit {run.returncode}" + (f": {lines[0][:ERR_SHOWN]}" if lines else "")
    return {"ms": statistics.median(times) if times else 0.0, "cramp": cramp, "stdin": stdin}


def short(text: str, n: int = CMD_SHOWN) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n - 3] + "..."


def is_bare_python(command: str) -> bool:
    try:
        words = shlex.split(command)
    except ValueError:
        words = command.split()
    if not words or not re.fullmatch(r"(.*/)?python3?(\.\d+)?", words[0]):
        return False
    flags = []
    for w in words[1:]:
        if not w.startswith("-"):
            break
        flags.append(w)
    return not any(re.fullmatch(r"-[A-Za-z]*S[A-Za-z]*", f) for f in flags)


def needle(row: dict) -> str:
    cost = row["ms"] * 100 / 1000
    if is_bare_python(row["command"]):
        fix = "run it as `python -S -B`"
    else:
        fix = "move the work to an async hook"
    return f"needle: {fix} ({cost:.0f}s per 100 {'tool calls' if row['event'] in PER_CALL else 'events'})"


def measure(repo: Path, everything: bool = False) -> tuple[list[dict], list[str]]:
    """The probed rows (event, tool, ms, command, cramp) and the skipped ones as text."""
    rows, skipped, seen = [], [], set()
    for hook in hooks_of(repo):
        label = f"{hook['event']}: {short(hook['command'], 50)}"
        if not everything and (hook["event"] not in PROBE_EVENTS or hook["async"]):
            skipped.append(label + (" (async)" if hook["async"] else ""))
            continue
        for tool in tools_for(hook):
            key = (hook["event"], hook["command"], tool)
            if key in seen:
                continue
            seen.add(key)
            got = probe(hook, tool, repo)
            rows.append({"event": hook["event"], "tool": tool, "command": hook["command"], "ms": got["ms"],
                         "cramp": got["cramp"], "stdin": got["stdin"]})
    rows.sort(key=lambda r: -r["ms"])
    return rows, skipped


def findings(rows: list[dict]) -> list[str]:
    out = []
    for r in rows:
        where = f"{r['event']}{'/' + r['tool'] if r['tool'] else ''}"
        if r["cramp"]:
            out.append(f"{'cramp':<12}{where}: {short(r['command'], 40)} {r['cramp']}  needle: run it by hand with "
                       f"the event `{r['stdin']}`")
        elif r["event"] in PER_CALL and r["ms"] > STIFF_MS:
            out.append(f"{'stiff':<12}{where}: {short(r['command'], 40)} median {r['ms']:.0f} ms (over {STIFF_MS})  "
                       + needle(r))
        elif r["event"] not in PER_CALL and r["ms"] > SLOW_MS:
            out.append(f"{'slow':<12}{where}: {short(r['command'], 40)} median {r['ms']:.0f} ms (over {SLOW_MS})  "
                       + needle(r))
    bash = [r for r in rows if r["event"] in PER_CALL and r["tool"] == "Bash"]
    total = sum(r["ms"] for r in bash)
    if total > HEAVY_MS:
        top = sorted(bash, key=lambda r: -r["ms"])[:2]
        out.append(f"{'heavy':<12}one Bash call carries {len(bash)} hooks, {total:.0f} ms together (over {HEAVY_MS})  "
                   "needle: shrink the 2 largest: " + "; ".join(f"{short(r['command'], 40)} ({r['ms']:.0f} ms)" for r in top))
    return out


def table(rows: list[dict]) -> str:
    lines = [f"    {'event':<18}{'tool':<6}{'median ms':>9}  command"]
    for r in rows:
        lines.append(f"    {r['event']:<18}{r['tool'] or '-':<6}{r['ms']:>9.0f}  {short(r['command'])}")
    return "\n".join(lines)


def selftest() -> int:
    """Planted hooks in a throwaway repo: stiff, cramp and heavy are found, the fast one and the skipped ones are not."""
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        (repo / ".claude" / "hooks").mkdir(parents=True)
        hooks = repo / ".claude" / "hooks"
        (hooks / "slow.py").write_text("import sys,time\nsys.stdin.read()\ntime.sleep(0.4)\n")
        (hooks / "bad.py").write_text("import sys\nsys.stderr.write('boom\\n')\nsys.exit(2)\n")
        (hooks / "fast.py").write_text("import sys\nsys.stdin.read()\n")
        (hooks / "start.py").write_text("import sys,time\ntime.sleep(2)\n")
        run = lambda name: f'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}"'
        settings = {"hooks": {
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": run("slow.py")}]},
                           {"matcher": "Read|Bash", "hooks": [{"type": "command", "command": run("bad.py")}]},
                           {"matcher": "*", "hooks": [{"type": "command", "command": run("fast.py")}]}],
            "SessionStart": [{"hooks": [{"type": "command", "command": run("start.py")}]}]}}
        (repo / ".claude" / "settings.json").write_text(json.dumps(settings))
        global RUNS, STIFF_MS, HEAVY_MS
        saved, RUNS, bounds = RUNS, 1, (STIFF_MS, HEAVY_MS)

        def fit(rows: list) -> None:
            """The bounds of this selftest follow the machine it runs on. Each hook is run once here, and the fixed
            bounds left 200 ms for three Python start-ups beside slow.py's 0.4 s: a loaded macOS runner took longer
            and "heavy" was found where the case wants none (CI run 47577521201; the same code had passed one run
            before). A hook that does nothing is this machine's bare start: stiff is 200 ms over it, at least
            STIFF_MS, and heavy is over what this measurement's Bash hooks took together, at least HEAVY_MS."""
            global STIFF_MS, HEAVY_MS
            bare = min((r["ms"] for r in rows if "fast.py" in r["command"]), default=0)
            STIFF_MS = max(bounds[0], bare + 200)
            HEAVY_MS = max(bounds[1], sum(r["ms"] for r in rows if r["event"] in PER_CALL and r["tool"] == "Bash"))
        try:
            rows, skipped = measure(repo)
            fit(rows)
            found = findings(rows)
            names = [line.split()[0] for line in found]
            cases.append(("a 0.4 s PreToolUse hook is stiff", "stiff" in names))
            cases.append(("its needle names the cost per 100 calls and python -S -B", any(re.search(r"\d+s per 100", l) and "-S -B" in l for l in found)))
            cases.append(("an exit 2 hook is a cramp with its stderr line", any(l.startswith("cramp") and "exit 2: boom" in l for l in found)))
            cases.append(("a fast hook is no finding", not any("fast.py" in l for l in found)))
            cases.append(("a SessionStart hook is skipped and listed", len(skipped) == 1 and "SessionStart" in skipped[0]
                          and all(r["event"] != "SessionStart" for r in rows)))
            cases.append(("the table is slowest first", [r["ms"] for r in rows] == sorted((r["ms"] for r in rows), reverse=True)))
            cases.append(("heavy needs the Bash total over HEAVY_MS", "heavy" not in names))
            HEAVY_MS = 300                          # slow.py alone sleeps longer than this
            cases.append(("heavy is found when the Bash total is over it", any(l.startswith("heavy") for l in findings(rows))))
            rows_all, skipped_all = measure(repo, everything=True)
            cases.append(("--all probes the SessionStart hook", not skipped_all and any(r["event"] == "SessionStart" for r in rows_all)))
            (hooks / "slow.py").write_text("")
            (hooks / "bad.py").write_text("")
            clean = measure(repo)[0]
            fit(clean)
            cases.append(("a clean repo shows no finding", findings(clean) == []))
            plain = Path(tmp) / "plain"
            plain.mkdir()
            cases.append(("a folder with no settings is examined without error", measure(plain) == ([], [])))
        finally:
            RUNS, (STIFF_MS, HEAVY_MS) = saved, bounds
    problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("PHYSIOTHERAPIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(0)
    total = 0
    for folder in map(Path, args):
        rows, skipped = measure(folder.resolve(), "--all" in sys.argv)
        found = findings(rows)
        total += len(found)
        print(f"{folder}: " + (f"{len(found)} stiff points" if found else "mobile"))
        if rows:
            print(table(rows))
        if skipped:
            print(f"    skipped {len(skipped)} (use --all): " + "; ".join(skipped))
        print("".join(f"    {line}\n" for line in found), end="")
    print(f"{'MOBILE' if not total else 'STIFF'}: {total} points")
    sys.exit(1 if total else 0)
