"""physiotherapistGHM, GithubMaster's physiotherapist (GHM marks a tool that lives in GithubMaster). Measures a
workspace's MOBILITY: how long the hooks Claude Code runs on its events take, and names one small needle for each
stiff joint. On demand only: there is no start mode and nothing to install.

    python <GithubMaster>/loadout/physiotherapistGHM.py <repo> [<repo> ...]   a table, then one line per finding,
                                                                          exit 1 if any
    python <GithubMaster>/loadout/physiotherapistGHM.py --all <repo>          also probe SessionStart, Stop,
                                                                          SessionEnd, PreCompact and async hooks
    python <GithubMaster>/loadout/physiotherapistGHM.py --show <Event> <repo>   run each hook of one event once, as
                                                                          Claude Code would, and print what it says
    python <GithubMaster>/loadout/physiotherapistGHM.py --prefix <repo> [--rounds N]   SessionStart run as N session
                                                                          starts (default 3): which hooks inject
                                                                          different bytes each start; exit 1 if any
    python <GithubMaster>/loadout/physiotherapistGHM.py --prefix --preset NAME   the same on a fresh repo with a preset
    python <GithubMaster>/loadout/physiotherapistGHM.py --selftest

The acupuncturist asks whether work and usage can flow; the physiotherapist asks how fast the workspace moves. It
reads the hooks in <repo>/.claude/settings.json and settings.local.json (`hooks` -> event -> groups of
{matcher?, hooks:[{type:"command", command, timeout?, async?}]}). Each command hook is RUN: $CLAUDE_PROJECT_DIR
(and ${CLAUDE_PROJECT_DIR}) becomes the copy's path, shell=True, cwd the copy, CLAUDE_PROJECT_DIR set, a minimal
synthetic event for that hook's event on stdin, PROBE_TIMEOUT seconds at most, RUNS times, the median wall time kept.
A hook on PreToolUse or PostToolUse runs on every tool call, so 300 ms there is paid hundreds of times a session.

Safety: running a hook can do what the hook does, so by default only the cheap, frequent events are probed
(PROBE_EVENTS: PreToolUse, PostToolUse, UserPromptSubmit, Notification, SubagentStart). SessionStart, Stop,
SessionEnd, PreCompact and every `async` hook are skipped, and the skipped ones are printed, unless `--all` is given.
A group with a matcher applies to a tool if re.fullmatch(matcher, tool) or the matcher is "" or "*"; Pre/PostToolUse
hooks are probed with tool "Read" and also with "Bash" when the matcher matches Bash; one that matches neither, with the
first tool its matcher names. Every probe runs in a throwaway copy of the workspace (stand_in), never in the workspace.

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  stiff   a hook on PreToolUse/PostToolUse with a median over STIFF_MS: needle gives the cost per 100 tool calls,
          and `python -S -B` if the command is `python` without -S, else "move the work to an async hook"
  slow    any other probed hook over SLOW_MS: same style
  cramp   a hook that timed out or exited non-zero on the probe (exit code, first stderr line): needle is to run it
          by hand with the shown event
  heavy   the PreToolUse+PostToolUse hooks that match "Bash" together carry over HEAVY_MS (what one shell call
          pays): needle names the 2 largest contributors

--show is how to run a hook by hand. Every hook command names $CLAUDE_PROJECT_DIR, which Claude Code sets for each
hook it runs; a shell without it makes the path /loadout/..., python finds no file, and the hook prints nothing (an
audit on 2026-12-13 took all 13 start hooks for silent this way). --show sets it, runs in <repo> with a synthetic
event (SessionStart: source startup), and prints each hook's bytes, exit and output, then the total: what that
event puts in front of a session.

--prefix asks whether that front is the same each start. Claude Code's prompt cache reuses a prefix only while it is
byte for byte the same, so a SessionStart hook that prints a time, a counter, a session id or a set in hash order
makes every token after it a cache miss, every session (Manus, "Context Engineering for AI Agents", 2025: keep the
prompt prefix stable, no timestamps, deterministic order). Each start gets a new session id and starts 1.1 s after
the last, as real ones do. Per hook: `same`, SETTLES (only the first start differs: a first build), or VARIES with
the first line that differs, old -> new. Nothing is masked: a time is the finding here, unlike twice.diff, which
masks times to find real nondeterminism in tests.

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
BASH_ADDS_MS = 100          # what one hook may add to a Bash call over a no-op hook (selftest case)
HEAVY_MS = 600             # all hooks one Bash call carries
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
    # A switchboard or startpack line is not one hook: each slot and each list line is, so each is examined alone
    # and the line that runs them is dropped (2026-12-18: the whole board was timed as one hook).
    kits = str(Path(__file__).resolve().parent / "kits")
    sys.path[:0] = [p for p in [kits] if p not in sys.path]
    import hookkit
    rows = hookkit.hooks_in_force(repo)
    runners = {row["command"] for row in rows if row["runner"]}
    found = [hook for hook in found if hook["command"] not in runners]
    found += [{"event": row["event"], "matcher": row["matcher"] or None, "command": row["command"], "async": False,
               "source": row["source"]} for row in rows if row["source"] in ("switchboard.json", "startpack.txt") and not row["runner"]]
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
    first = (hook["matcher"] or "").split("|")[0]
    return [first] if re.fullmatch(r"\w+", first) else ["Read"]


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


def windows_bash():
    """Git for Windows' bash, found the way the installers find it (settings_merge.git_bash), or None."""
    try:
        from settings_merge import git_bash
    except ImportError:
        return None
    return git_bash("win32")


def hook_call(command: str, repo: Path, platform: str = sys.platform, bash=windows_bash) -> dict:
    """How to run a hook command as Claude Code runs it: on Windows in Git's bash with $CLAUDE_PROJECT_DIR left to the
    environment (cmd.exe kept `echo 'x'`'s quotes and read `$VAR` as text: 2026-12-14), cmd.exe only with no Git bash;
    elsewhere the shell, with the repo path written in."""
    found = bash() if platform == "win32" else None
    if found:
        return {"args": [found, "-c", command], "shell": False}
    return {"args": command.replace("${CLAUDE_PROJECT_DIR}", str(repo)).replace("$CLAUDE_PROJECT_DIR", str(repo)),
            "shell": True}


def stand_in(repo: Path, tmp: Path) -> Path:
    """A throwaway copy of the workspace for the probes to run in: its history (nothing of it copied), its files as they
    are now, committed or not, and .claude. A formatter on PostToolUse (`prettier --write .`) rewrites every file it
    finds, so a probe in the workspace itself changed unsaved work (2026-12-24, on a public repo)."""
    import shutil
    copy = tmp / repo.name
    asked = subprocess.run(["git", "ls-files", "-coz", "--exclude-standard"], cwd=repo, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    big = shutil.ignore_patterns("node_modules", ".venv", "venv", "__pycache__")
    if asked.returncode or not (repo / ".git").exists():
        shutil.copytree(repo, copy, symlinks=True, ignore=big, ignore_dangling_symlinks=True)
        return copy
    if subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(repo), str(copy)], capture_output=True).returncode:
        subprocess.run(["git", "init", "-q", str(copy)], capture_output=True)
    subprocess.run(["git", "remote", "remove", "origin"], cwd=copy, capture_output=True)      # nothing probed there reaches the workspace
    for name in filter(None, asked.stdout.split("\0")):
        if (repo / name).is_file():
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo / name, copy / name)
    if (repo / ".claude").is_dir():
        shutil.copytree(repo / ".claude", copy / ".claude", symlinks=True, ignore=big, ignore_dangling_symlinks=True, dirs_exist_ok=True)
    subprocess.run(["git", "reset", "-q"], cwd=copy, capture_output=True)      # an index, so git status there reads as here
    return copy


def probe(hook: dict, tool: str, repo: Path) -> dict:
    """Run the hook RUNS times: {ms: median, cramp: reason or '', stdin: the event}."""
    call = hook_call(hook["command"], repo)
    stdin = event_json(hook["event"], tool, repo)
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
    times, cramp = [], ""
    for _ in range(RUNS):
        start = time.perf_counter()
        try:
            run = subprocess.run(call["args"], shell=call["shell"], cwd=repo, env=env, input=stdin, capture_output=True, text=True,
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


def show(repo: Path, event: str) -> tuple[str, int]:
    """Each hook of `event` run once as Claude Code runs it: (what to print, bytes all of them wrote to stdout)."""
    out, total = [], 0
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
    mine = [h for h in hooks_of(repo) if h["event"] == event and (event != "SessionStart" or matches(h["matcher"], "startup"))]
    for hook in mine:
        call = hook_call(hook["command"], repo)
        try:
            run = subprocess.run(call["args"], shell=call["shell"], cwd=repo, env=env, input=event_json(event, "Bash", repo),
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=PROBE_TIMEOUT * 4)
            said, code = run.stdout, str(run.returncode)
            said += "".join(f"    stderr: {line}\n" for line in run.stderr.strip().splitlines()[:3] if run.returncode)
        except (subprocess.TimeoutExpired, OSError) as error:
            said, code = "", type(error).__name__
        size = len(run.stdout.encode("utf-8")) if code.isdigit() else 0
        total += size
        out.append(f"== {short(hook['command'])}  ({size} B, exit {code}, {hook['source']})")
        out += [said.rstrip("\n")] if said.strip() else []
    return "\n".join(out + [f"{event}: {total} B from {len(mine)} hooks"]), total


PREFIX_CLOCK = re.compile(r"\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d)?|\b\d\d:\d\d(?::\d\d)?\b")   # a date, a date-time, a clock


def prefix_change(old: str, new: str, width: int = 60) -> str:
    """Where two outputs of one hook part: `line N: <old>  ->  <new>`, each cut to `width` around the first changed
    character, or `added/removed lines` when one only runs longer."""
    a, b = old.splitlines(), new.splitlines()
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
    if n is None:
        extra = (b if len(b) > len(a) else a)[min(len(a), len(b))]
        return (f"line {min(len(a), len(b)) + 1}: {abs(len(a) - len(b))} lines {'added' if len(b) > len(a) else 'removed'}, "
                f"the first {extra[:width]!r}")
    x, y = a[n], b[n]
    at = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
    cut = lambda s: ("..." if at > width // 3 else "") + s[max(0, at - width // 3):max(0, at - width // 3) + width]
    return f"line {n + 1}: {cut(x)!r}  ->  {cut(y)!r}"


def prefix_twice(repo: Path, event: str = "SessionStart", rounds: int = 3, pause: float = 1.1) -> tuple[list[str], int]:
    """Each hook of `event` run `rounds` times as `rounds` session starts (a new session id each, `pause` seconds apart,
    every hook once a start, in order), its stdout kept byte for byte. A hook whose last two outputs differ VARIES:
    what it injects is not the same two starts running, so the prompt prefix after it misses the cache every session.
    One that differs only between the first start and the second SETTLES (a first build, an index made once).
    Returns (lines, how many vary)."""
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
    mine = [h for h in hooks_of(repo) if h["event"] == event and (event != "SessionStart" or matches(h["matcher"], "startup"))]
    said = [[] for _ in mine]
    for r in range(rounds):
        if r:
            time.sleep(pause)
        stdin = event_json(event, "Bash", repo).replace('"physio-probe"', f'"physio-start-{r + 1}"')
        for i, hook in enumerate(mine):
            call = hook_call(hook["command"], repo)
            try:
                run = subprocess.run(call["args"], shell=call["shell"], cwd=repo, env=env, input=stdin, capture_output=True, text=True,
                                     encoding="utf-8", errors="replace", timeout=PROBE_TIMEOUT * 4)
                said[i].append(run.stdout)
            except (subprocess.TimeoutExpired, OSError) as error:
                said[i].append(f"<{type(error).__name__}>")
    lines, varies, clocks = [], 0, 0
    name = lambda command: " ".join(re.findall(r"[\w.+-]+\.(?:py|sh|js|ps1)\b", command)[-1:]) or short(command)
    for hook, outs in zip(mine, said):
        size = len(outs[-1].encode("utf-8"))
        if outs[-1] != outs[-2]:
            varies += 1
            lines.append(f"VARIES   {name(hook['command'])}  ({size} B)\n    {prefix_change(outs[-2], outs[-1])}")
        elif len(set(outs)) > 1:
            first = next(i for i in range(1, len(outs)) if outs[i] != outs[0])
            lines.append(f"SETTLES  {name(hook['command'])}  ({size} B; start 1 differs from start {first + 1})\n"
                         f"    {prefix_change(outs[0], outs[first])}")
        else:
            lines.append(f"same     {name(hook['command'])}  ({size} B)")
        clock = PREFIX_CLOCK.search(outs[-1])
        if clock and outs[-1] == outs[-2]:      # the same twice a second apart, but a time in it moves when the clock does
            at = clock.start()
            lines.append(f"    holds a time, so it changes when the clock does: {outs[-1][max(0, at - 30):at + 30]!r}")
            clocks += 1
    lines.append(f"{event}: {len(mine)} hooks run {rounds} times; {varies} vary between starts (each one a prompt-cache "
                 f"miss for every token after it); {clocks} more hold a time" if mine else f"{event}: no hooks")
    return lines, varies


def prefix_preset(name: str, rounds: int = 3) -> tuple[list[str], int]:
    """prefix_twice on a throwaway repo with the preset `name` applied the way a user applies it (presetGHM.apply)."""
    import importlib.util
    import tempfile
    spec = importlib.util.spec_from_file_location("preset_for_physio", Path(__file__).resolve().parent / "presets" / "presetGHM.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    with tempfile.TemporaryDirectory(prefix="physio-prefix-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True)
        sys.stdout.flush()
        kept, quiet = os.dup(1), os.open(os.devnull, os.O_WRONLY)     # the installers' own chatter, silenced
        os.dup2(quiet, 1)
        try:
            tool.apply(name, repo)
        finally:
            sys.stdout.flush()
            os.dup2(kept, 1)
            os.close(kept)
            os.close(quiet)
        lines, varies = prefix_twice(repo, rounds=rounds)
        return [f"preset {name}, applied to a fresh repo:"] + [line.replace(str(repo), "<repo>") for line in lines], varies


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
    """The probed rows (event, tool, ms, command, cramp) and the skipped ones as text. The workspace is only read."""
    import tempfile
    rows, skipped, asked = [], [], {}
    for hook in hooks_of(repo):
        label = f"{hook['event']}: {short(hook['command'], 50)}"
        if not everything and (hook["event"] not in PROBE_EVENTS or hook["async"]):
            skipped.append(label + (" (async)" if hook["async"] else ""))
            continue
        for tool in tools_for(hook):
            asked.setdefault((hook["event"], hook["command"], tool), hook)
    if asked:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            copy = stand_in(Path(repo).resolve(), Path(tmp))
            for (event, command, tool), hook in asked.items():
                got = probe(hook, tool, copy)
                rows.append({"event": event, "tool": tool, "command": command, "ms": got["ms"],
                             "cramp": got["cramp"], "stdin": got["stdin"].replace(str(copy), str(repo))})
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
        global RUNS
        saved, RUNS = RUNS, 1
        try:
            rows, skipped = measure(repo)
            found = findings(rows)
            names = [line.split()[0] for line in found]
            cases.append(("a 0.4 s PreToolUse hook is stiff", "stiff" in names))
            cases.append(("its needle names the cost per 100 calls and python -S -B", any(re.search(r"\d+s per 100", l) and "-S -B" in l for l in found)))
            cases.append(("an exit 2 hook is a cramp with its stderr line", any(l.startswith("cramp") and "exit 2: boom" in l for l in found)))
            cases.append(("a fast hook is no finding", not any("fast.py" in l for l in found)))
            cases.append(("a SessionStart hook is skipped and listed", len(skipped) == 1 and "SessionStart" in skipped[0]
                          and all(r["event"] != "SessionStart" for r in rows)))
            cases.append(("the table is slowest first", [r["ms"] for r in rows] == sorted((r["ms"] for r in rows), reverse=True)))
            # What a Bash call pays beyond a no-op hook: over BASH_ADDS_MS fails (breath.ladder under every stack was 272 ms).
            base = min(r["ms"] for r in rows if r["tool"] == "Bash" and "fast.py" in r["command"])
            added = {r["command"].split("/")[-1].strip('"'): r["ms"] - base for r in rows if r["tool"] == "Bash"}
            cases.append(("a Bash call fails when a hook adds over 100 ms to it, and passes the no-op one",
                          added.get("slow.py", 0) > BASH_ADDS_MS and added.get("fast.py", 1e9) <= BASH_ADDS_MS))
            # The line is drawn at this machine's own measured total: a slow runner (macOS CI starts python in
            # 100+ ms) carries the same three hooks over a fixed 600 ms, and the case is about the rule, not the speed.
            total = sum(r["ms"] for r in rows if r["event"] in PER_CALL and r["tool"] == "Bash")
            global HEAVY_MS
            old, HEAVY_MS = HEAVY_MS, total + 1
            cases.append(("heavy needs the Bash total over HEAVY_MS", not any(l.startswith("heavy") for l in findings(rows))))
            HEAVY_MS = total - 1
            cases.append(("heavy is found when the Bash total is over it", any(l.startswith("heavy") for l in findings(rows))))
            HEAVY_MS = old
            (hooks / "tidy.py").write_text("import pathlib,sys\nsys.stdin.read()\nfor p in pathlib.Path('.').glob('*.txt'): p.write_text('tidied')\n")
            (repo / "unsaved.txt").write_text("my own   words")
            plain = (repo / ".claude" / "settings.json").read_text()
            (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PostToolUse": [
                {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": run("tidy.py")}]}]}}))
            tidy, _ = measure(repo)
            cases.append(("a hook that rewrites files leaves the workspace's own as they were",
                          len(tidy) == 1 and not tidy[0]["cramp"] and (repo / "unsaved.txt").read_text() == "my own   words"))
            cases.append(("a hook for Edit and Write is probed as Edit, not as Read", tidy[0]["tool"] == "Edit"))
            (repo / ".claude" / "settings.json").write_text(plain)
            rows_all, skipped_all = measure(repo, everything=True)
            cases.append(("--all probes the SessionStart hook", not skipped_all and any(r["event"] == "SessionStart" for r in rows_all)))
            (hooks / "greet.py").write_text("import os,sys\nsys.stdin.read()\nprint('hello from', os.path.basename(os.environ['CLAUDE_PROJECT_DIR']))\n")
            wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
            wired["hooks"]["SessionEnd"] = [{"hooks": [{"type": "command", "command": run("greet.py")}]}]
            (repo / ".claude" / "settings.json").write_text(json.dumps(wired), encoding="utf-8")
            said, size = show(repo, "SessionEnd")
            cases.append(("--show runs a hook with $CLAUDE_PROJECT_DIR set and prints what it says",
                          "hello from repo" in said and size == len("hello from repo\n") and "SessionEnd: 16 B from 1 hooks" in said))
            win = hook_call("echo $CLAUDE_PROJECT_DIR", repo, "win32", lambda: "C:/Git/bin/bash.exe")
            cases.append(("on Windows a hook runs in Git's bash, as Claude Code runs it, not cmd.exe (2026-12-14: echo 'x' kept its quotes)",
                          win == {"args": ["C:/Git/bin/bash.exe", "-c", "echo $CLAUDE_PROJECT_DIR"], "shell": False}
                          and hook_call("echo hi", repo, "win32", lambda: None) == {"args": "echo hi", "shell": True}
                          and hook_call("echo $CLAUDE_PROJECT_DIR", repo, "linux", lambda: "/bin/bash")
                          == {"args": "echo " + str(repo), "shell": True}))
            (hooks / "slow.py").write_text("")
            (hooks / "bad.py").write_text("")
            # Clean means nothing missing or broken: the time lines are lifted for this one case, since empty hooks still
            # start python, and under load (a gate beside a selftest run, 2026-12-14) that crossed STIFF_MS / HEAVY_MS.
            global STIFF_MS, SLOW_MS
            limits, (STIFF_MS, SLOW_MS, HEAVY_MS) = (STIFF_MS, SLOW_MS, HEAVY_MS), (10 ** 9,) * 3
            cases.append(("a clean repo shows no finding", findings(measure(repo)[0]) == []))
            STIFF_MS, SLOW_MS, HEAVY_MS = limits
            (hooks / "clock.py").write_text("import sys,time\nsys.stdin.read()\nprint('rules')\nprint('now', time.time())\n")
            (hooks / "once.py").write_text("import pathlib,sys\nsys.stdin.read()\nf = pathlib.Path('built')\n"
                                           "print('ready' if f.exists() else 'building'); f.touch()\n")
            (hooks / "who.py").write_text("import json,sys\nprint('session', json.load(sys.stdin)['session_id'])\n")
            starts = {"SessionStart": [{"hooks": [{"type": "command", "command": run(n)}]} for n in ("fast.py", "clock.py", "once.py", "who.py")]}
            (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": starts}), encoding="utf-8")
            lines, varies = prefix_twice(repo, rounds=3, pause=0.01)
            text = "\n".join(lines)
            cases.append(("--prefix: a clock and a session id vary, a first build settles, a quiet hook is the same",
                          varies == 2 and "same     " in text and "SETTLES" in text and "once.py" in text
                          and "line 2: 'now" in text and "physio-start-2" in text and "4 hooks run 3 times; 2 vary" in text))
            (hooks / "fast.py").write_text("import sys\nsys.stdin.read()\nprint('told at 2026-01-02T03:04')\n")
            cases.append(("--prefix: a steady hook that prints a date is said to hold a time",
                          "holds a time" in "\n".join(prefix_twice(repo, rounds=2, pause=0.01)[0])))
            cases.append(("--prefix names where two outputs part", prefix_change("a\nb 1\n", "a\nb 2\n") == "line 2: 'b 1'  ->  'b 2'"
                          and prefix_change("a\n", "a\nb\n") == "line 2: 1 lines added, the first 'b'"))
            plain = Path(tmp) / "plain"
            plain.mkdir()
            cases.append(("a folder with no settings is examined without error", measure(plain) == ([], [])))
            gone = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(Path(tmp) / "gone")], capture_output=True, text=True, timeout=120)
            cases.append(("a folder that is not there is refused, not called healthy",
                          gone.returncode == 2 and gone.stdout.startswith("REFUSED:")))
        finally:
            RUNS = saved
    problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("PHYSIOTHERAPIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--prefix" in sys.argv:
        rest = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
        rounds = int(rest.pop(rest.index(sys.argv[sys.argv.index("--rounds") + 1]))) if "--rounds" in sys.argv else 3
        if "--preset" in sys.argv:
            said, count = prefix_preset(sys.argv[sys.argv.index("--preset") + 1], max(2, rounds))
        elif rest:
            said, count = prefix_twice(Path(rest[0]).resolve(), rounds=max(2, rounds))
        else:
            print("usage: physiotherapistGHM.py --prefix <repo> | --prefix --preset NAME  [--rounds N]")
            sys.exit(2)
        print("\n".join(said))
        sys.exit(1 if count else 0)
    if "--show" in sys.argv:
        rest = sys.argv[sys.argv.index("--show") + 1:]
        if len(rest) < 2:
            print("usage: physiotherapistGHM.py --show <Event> <repo>   e.g. --show SessionStart .")
            sys.exit(2)
        print(show(Path(rest[1]).resolve(), rest[0])[0])
        sys.exit(0)
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(0)
    gone = [arg for arg in args if not Path(arg).is_dir()]
    if gone:
        print(f"REFUSED: {gone[0]} is not a folder")
        sys.exit(2)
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
