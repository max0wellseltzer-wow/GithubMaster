"""switchboard: every hook behind one dispatcher per event, so each part of a session's context has a switch.

Claude Code runs a settings.json hook entry per piece, each adding its own text. Here each of those entries becomes a
SLOT in one manifest, .claude/switchboard.json, and settings.json keeps one entry per event that runs this file.
A slot runs exactly the command it had; what it adds to the context passes through its switches:

    mode   on      run it, keep what it adds
           quiet   run it (its side effects, its deny or block), drop what it adds to the context
           off     do not run it
    trial  put there by switchboard.trial: a coin per session (coin()) leaves the slot out of half the sessions, so
           ordinary work shows what the slot is worth. Never a guard's
    cap    most tokens (characters / 4) its context text may take; the rest is cut with a note naming the slot
    order  the manifest's list order: the order texts join in, and the order the event budget keeps them in
    budgets.EVENT  most tokens all slots of one event may add; the later slots are cut first

Decisions merge as Claude Code merges separate hooks: any exit 2 blocks with every stderr; deny > ask > allow;
any `decision: block` blocks; `continue: false` stops. Caps and budgets cut context text only, never a reason.
Slots run side by side, as Claude Code runs separate hooks: each sees the event as it came. With "chain": true in the
manifest, PreToolUse slots run one after another instead, each judging the tool input the one before rewrote
(updatedInput chains: a guard sees `rtk git status`, not `git status`), and a refusal stops the rest. A hook marked `async` stays a plain settings.json hook.
The switchboard fails open: if it breaks, it exits 0 with nothing, as a crashed hook does; except for guards. A GUARD
slot (manifest "guard": true; a slot without the key is a guard when it is a PreToolUse command under guards/ or a
*guard.py) fails closed: one that crashes, times out or cannot start denies the call, naming itself; a switchboard that
breaks or gets unreadable stdin while a guard would judge the call denies it too. Side by side, a slot's updatedInput
(rtk.hook's `rtk git ...`) is the command that runs, so the guards judge the rewritten input again. Each run's per-slot
tokens, milliseconds and exit go to the git folder's ghm-switchboard.json (hookkit state) for `ghm context show`.
Where the workspace holds loadout/hookd, a slot of PreToolUse, PostToolUse or UserPromptSubmit runs through its warm
server (warmed()): the same output, less than half the time. GHM_HOOKD=0 turns that off.
Installers keep working: settings_merge hands any hook it writes to a workspace with a manifest to absorb().

    python -S -B switchboard.py run EVENT          the hook (stdin: the event's JSON)
    python -B switchboard.py adopt [REPO]          move settings.json's hooks into the manifest (again: picks up new ones)
    python -B switchboard.py release [REPO]        put every slot back as a plain settings.json hook, drop the manifest
    python -B switchboard.py show [REPO] [--json]  every slot: event, mode, cap, last tokens and ms; the hooks that run beside them; the levers
    python -B switchboard.py on|quiet|off SLOT..   switch slots (a slot id, or a part of one: `memory` hits all memory slots)
    python -B switchboard.py cap SLOT.. TOKENS     cap slots (0: no cap)
    python -B switchboard.py budget EVENT TOKENS   cap an event (0: no cap)
    python -B switchboard.py move SLOT N           put a slot at place N among its event's slots
    python -B switchboard.py lever [KEY [VALUE]]   the parts of the context no hook reaches, set in settings.json
    python -B switchboard.py rent [TRANSCRIPT|SID] what the session's context holds, by source, and what it re-reads
    python -B switchboard.py trial start|read|stop   try a slot on ordinary sessions by a coin (switchboard.trial, when it is here)
    python -B switchboard.py tune [--apply]       cap the slots that made more than HEAVY tokens last run (never at SessionStart); name the failing
    python -B switchboard.py --selftest
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next((p for p in (HERE, *HERE.parents) if (p / "hookkit.py").is_file()), HERE)))
import hookkit  # noqa: E402  beside an installed copy (.claude/hooks/), or loadout/kits/ in the source
try:
    import ears  # noqa: E402  what each slot said and what Claude did next; a copy set up before 2026-12-26 has none
except ImportError:
    ears = None

MANIFEST = Path(".claude") / "switchboard.json"
SETTINGS = Path(".claude") / "settings.json"
STATE = "ghm-switchboard.json"
ME = "switchboard.py"
MODES = ("on", "quiet", "off")
TOKEN = 4                      # characters per token, the estimate every GHM meter uses
CTX_PLAIN = {"SessionStart", "UserPromptSubmit"}          # events whose plain stdout becomes context
TOOL_EVENTS = {"PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest"}
MATCH_ON = {"SessionStart": "source", "PreCompact": "trigger", "SubagentStart": "agent_type",
            "SubagentStop": "agent_type", "Notification": "notification_type", "SessionEnd": "reason"}
DEFAULT_TIMEOUT = 600
# under loadout/guards/, a *guard.py, or a piece that refuses under another name
GUARD_CMD = re.compile(r"[\\/]guards[\\/]|[\\/\"\s](?:\w*guard|scope_path|wip_cap|deny_junk|deny_widesearch)\.py\b")
GUARDED_TOOLS = ("Bash", "Edit", "Write", "MultiEdit")    # unreadable stdin is denied for these when a guard would run
# The parts of a context no hook reaches, and the settings.json key that sets each (KEY with a dot: a nested key).
LEVERS = {
    "claudeMdExcludes": "CLAUDE.md and rules files left out (list of globs)",
    "skillOverrides": "skills listed to the model, per skill",
    "enabledPlugins": "plugins on or off: their skills, agents, hooks, MCP servers",
    "disabledMcpjsonServers": ".mcp.json servers left out (their tool definitions with them)",
    "enableAllProjectMcpServers": "every .mcp.json server on without asking",
    "permissions.deny": "tools removed (a bare tool name or mcp__server takes its definition out too)",
    "outputStyle": "the output style's instructions",
    "autoCompactWindow": "how full the context gets before it compacts",
    "env.MAX_THINKING_TOKENS": "thinking budget",
    "env.CLAUDE_CODE_DISABLE_THINKING": "thinking off",
    "env.ENABLE_TOOL_SEARCH": "deferred tool definitions",
    "env.CLAUDE_CODE_DISABLE_CLAUDE_MDS": "every CLAUDE.md off",
    "env.CLAUDE_CODE_DISABLE_AUTO_MEMORY": "auto memory off",
    "env.CLAUDE_CODE_MAX_OUTPUT_TOKENS": "longest reply",
}
FIXED = "fixed, no switch: the system prompt, the built-in tool definitions, the harness's own reminders"


# ---------------------------------------------------------------- the manifest

def project(arg: str | None = None) -> Path:
    """The workspace whose settings.json wires the hooks: CLAUDE_PROJECT_DIR in a hook, else the folder named or here."""
    return Path(arg or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()


def json_in(repo: Path, rel: Path) -> dict:
    """The manifest or settings.json of a workspace, {} where it has none."""
    path = repo / rel
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}


def write_whole(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def is_guard(slot: dict) -> bool:
    """A slot whose silence must not read as allow: its "guard" key, else a PreToolUse command that looks like a guard."""
    if "guard" in slot:
        return bool(slot["guard"])
    return slot.get("event") == "PreToolUse" and GUARD_CMD.search(slot.get("command", "")) is not None


def merged_output(came, made: list):
    """What the model is shown when several slots rewrote one tool output: of each part some slot changed, the
    shortest change, so that no slot's cut is undone by another slot's copy of the original."""
    size = lambda value: len(json.dumps(value))   # noqa: E731
    if isinstance(came, dict) and all(isinstance(new, dict) for new in made):
        out = dict(came)
        for key in dict.fromkeys(key for new in made for key in new):
            changed = [new[key] for new in made if key in new and (key not in came or new[key] != came[key])]
            if changed:
                out[key] = min(changed, key=size)
        return out
    return min([new for new in made if new != came], key=size, default=came)


def is_board(command: str) -> bool:
    return ME in command and " run " in command


def board_command(event: str) -> str:
    return f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{ME}" run {event}'


def slot_name(command: str) -> str:
    """memory.py --start -> memory.start; rtk hook claude -> rtk.hook"""
    scripts = list(re.finditer(r"([\w.+-]+)\.(?:py|sh|js)\b\"?", command))
    if scripts:
        after = command[scripts[-1].end():].split()[:1]          # only the script's own first argument
        word = next((w.strip("\"'-") for w in after if re.fullmatch(r"-{0,2}[A-Za-z][\w-]*", w.strip("\"'"))), "")
        name = scripts[-1].group(1)
    else:
        parts = [w for w in command.split() if not w.startswith("-")]
        name, word = (parts[0] if parts else "hook"), (parts[1] if len(parts) > 1 else "")
    return f"{name}.{word}" if word else name


def bare(command: str) -> str:
    """A hook command without the hookrun wrapper, so `sh ".../hookrun" python x.py` and `python x.py` are one hook."""
    return re.sub(r'^sh\s+"[^"]*hookrun"\s+', "", command.strip())


_WARM_PY = re.compile(r"^python[\d.]*(\s+-[A-Za-z]+)*\s+")
_FOLDER = re.compile(r'"?(?<![^"\s])([^"\s]*)[\\/]([\w.+-]+\.py)"?')      # "<folder>/x.py": the folder, the name


def _by_name(found: re.Match) -> str:
    """x.py alone for a script in a folder the house runs its own hooks from: .claude/hooks or .claude/bin (an
    install's copy) or a loadout tree (the piece where it lives), at any path and never through a `..`. These are the
    folders settings_merge.housed() names, and .claude/bin. A script in any other folder keeps its path: it is
    another tool's or a person's own, and shares only the name.
    Two limits, both housed()'s too. A folder BELOW .claude/hooks is not the house's, so the one piece that copies its
    script there (situations.router: .claude/hooks/situations/situation.py) is a second hook beside a slot that runs
    it from its loadout folder, and then runs twice; read as the house's, one of a person's a/x.py and b/x.py there
    would be lost instead. And `at any path` reads the home folder's .claude/hooks, another project's, or any folder
    named loadout as this workspace's: two same-named scripts there are still one hook, and the second runs nowhere."""
    parts = [part for part in re.split(r"[\\/]", found.group(1)) if part]
    ours = ".." not in parts and ("loadout" in parts or parts[-2:] in ([".claude", "hooks"], [".claude", "bin"]))
    return found.group(2) if ours else found.group(0)


def hook_key(command: str) -> str:
    """What makes two commands one hook: no hookrun wrapper, no python flags, and no folder before the script's name
    where that folder is one of the house's own (_by_name)."""
    return _FOLDER.sub(_by_name, _WARM_PY.sub("python ", bare(command)))


def same_hook(a: str, b: str) -> bool:
    """One hook however it is run: `python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py" --start`, the piece's own
    `.../loadout/kits/.../x.py --start` and the warm `sh .../hookrun python ... x.py --start` are the same hook (no two
    of the house's hook files share a name: checkupGHM). Matched on the exact command, an installer run again on
    GithubMaster added `rtk_guard~2` beside the slot that runs the piece where it lives, and the guard ran twice per
    Bash (2026-12-18). The name is the hook in the house's folders only: read so in every folder, Ember's
    `.ember/run.py Stop` and Forge's `.forge/run.py Stop` were one hook, and the second was taken out of
    settings.json and made no slot, so it ran nowhere (2026-12-26)."""
    return a == b or hook_key(a) == hook_key(b)


def packed(repo: Path) -> set:
    """The start hooks cache.startpack runs itself (its list, `first ` and `@REGEX ` marks taken off)."""
    listed = repo / ".claude" / "startpack.txt"
    lines = listed.read_text(encoding="utf-8").splitlines() if listed.is_file() else []
    return {bare(re.sub(r"^(?:first\s+|@\S+\s+)+", "", line.strip())) for line in lines if line.strip() and not line.startswith("#")}


def absorb(settings: dict, board: dict, pack: set = frozenset()) -> dict:
    """Move every plain (not async) hook in settings into board's slots; wire one board entry per event.
    A hook already a slot (same event, matcher and hook: same_hook) is dropped from settings, never doubled. While a slot
    runs cache.startpack, a start hook its list (pack) holds is no slot of its own: it ran twice and the session read its
    text twice (2026-12-18: an apply re-wired doctorGHM, readyGHM, state_packet and plan_guard; doctor's 473 B came twice)."""
    starts = any(s["event"] == "SessionStart" and "cache_startpack" in s["command"] for s in board["slots"])
    doubled = (lambda event, command: starts and event == "SessionStart" and bare(command) in pack)
    board["slots"] = [s for s in board["slots"] if not doubled(s["event"], s["command"])]
    # one hook, one slot per event and matcher: `sh .../hookrun python x.py`, `python x.py` and the piece's own path are
    # the same hook, and an apply that wired one form beside another ran it twice (2026-12-18: save_ladder, plan_guard)
    seen, once = set(), []
    for s in board["slots"]:
        same = (s["event"], s.get("matcher", ""), hook_key(s["command"]))
        if same not in seen:
            seen.add(same)
            once.append(s)
    board["slots"] = once
    taken = {s["id"] for s in board["slots"]}
    hooks = settings.get("hooks", {})
    for event, groups in list(hooks.items()):
        kept = []
        for group in groups:
            left = []
            for hook in group.get("hooks", []):
                command = hook.get("command", "")
                if hook.get("type", "command") != "command" or hook.get("async") or is_board(command):
                    left.append(hook)
                    continue
                if doubled(event, command) or any(
                        s["event"] == event and same_hook(s["command"], command) and s.get("matcher", "") == group.get("matcher", "")
                        for s in board["slots"]):
                    continue
                sid, n = f"{event}:{slot_name(command)}", 2
                while sid in taken:
                    sid, n = f"{event}:{slot_name(command)}~{n}", n + 1
                taken.add(sid)
                slot = {"id": sid, "event": event, "matcher": group.get("matcher", ""), "command": command,
                        "timeout": hook.get("timeout", DEFAULT_TIMEOUT), "mode": "on", "cap": 0}
                if is_guard(slot):
                    slot["guard"] = True                 # the marker, written out: `ghm context show` and a hand can see it
                board["slots"].append(slot)
            if left:
                kept.append({**group, "hooks": left})
        hooks[event] = kept
    wire(settings, board)
    return settings


def adopt(repo: Path) -> dict:
    """The dispatcher goes in before a wire names it: `ghm context adopt` runs this from GithubMaster, and a workspace
    without switchboard.base had wires to a file that was not there. Python exits 2 on that, which Claude Code reads as
    a refusal, so every tool call was refused (2026-12-26)."""
    hooks = repo / ".claude" / "hooks"
    for source in (Path(__file__).resolve(), Path(hookkit.__file__).resolve()):
        if not (hooks / source.name).is_file():
            hooks.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, hooks / source.name)
    board = json_in(repo, MANIFEST) or {"version": 1, "budgets": {}, "slots": []}
    settings = absorb(json_in(repo, SETTINGS), board, packed(repo))
    write_whole(repo / MANIFEST, board)
    write_whole(repo / SETTINGS, settings)
    return board


def wire(settings: dict, board: dict) -> None:
    """One board entry per event that has slots, its matcher the union of its slots' (tool events), else none."""
    hooks = settings.setdefault("hooks", {})
    for event in [*dict.fromkeys([*hooks, *(s["event"] for s in board["slots"])])]:
        groups = [g for g in hooks.get(event, []) if not any(is_board(h.get("command", "")) for h in g.get("hooks", []))]
        slots = [s for s in board["slots"] if s["event"] == event]
        if slots:
            matchers = {s.get("matcher") or "" for s in slots}
            matcher = "" if "" in matchers or "*" in matchers or event not in TOOL_EVENTS else "|".join(
                sorted({part for m in matchers for part in m.split("|")}))
            entry = {"hooks": [{"type": "command", "command": board_command(event),
                                "timeout": max(int(s.get("timeout", DEFAULT_TIMEOUT)) for s in slots) + 30}]}
            groups.insert(0, {"matcher": matcher, **entry} if matcher else entry)
        if groups:
            hooks[event] = groups
        else:
            hooks.pop(event, None)


def release(repo: Path) -> int:
    """Every slot back as a plain settings.json hook, in its order; the manifest removed. Modes and caps are lost
    (a slot that was off is left out)."""
    board, settings = json_in(repo, MANIFEST), json_in(repo, SETTINGS)
    hooks = settings.setdefault("hooks", {})
    for event in list(hooks):
        hooks[event] = [g for g in hooks[event] if not any(is_board(h.get("command", "")) for h in g.get("hooks", []))]
    for s in board.get("slots", []):
        if s.get("mode") == "off":
            continue
        group = {"hooks": [{"type": "command", "command": s["command"], "timeout": s.get("timeout", DEFAULT_TIMEOUT)}]}
        hooks.setdefault(s["event"], []).append({"matcher": s["matcher"], **group} if s.get("matcher") else group)
    for event in [e for e, g in hooks.items() if not g]:
        del hooks[event]
    write_whole(repo / SETTINGS, settings)
    (repo / MANIFEST).unlink(missing_ok=True)
    return len(board.get("slots", []))


def unhook(repo: Path, needle: str, matcher: str | None = None) -> int:
    """settings_merge.unhook's half for the manifest: a piece retiring its own hook removes its slot."""
    board = json_in(repo, MANIFEST)
    if not board:
        return 0
    before = len(board["slots"])
    board["slots"] = [s for s in board["slots"] if needle not in s["command"]
                      or (matcher is not None and s.get("matcher", "") != matcher)]
    if len(board["slots"]) != before:
        write_whole(repo / MANIFEST, board)
        settings = json_in(repo, SETTINGS)
        wire(settings, board)
        write_whole(repo / SETTINGS, settings)
    return before - len(board["slots"])


# ---------------------------------------------------------------- the hook

def matches(slot: dict, event: str, data: dict) -> bool:
    pattern = slot.get("matcher") or ""
    field = "tool_name" if event in TOOL_EVENTS else MATCH_ON.get(event)
    if pattern in ("", "*") or not field:
        return True
    value = str(data.get(field, ""))
    try:
        return re.fullmatch(pattern, value) is not None
    except re.error:
        return pattern == value


def coin(seed: str, session: str) -> bool:
    """True when this session runs without the slots under trial `seed`. Read off the id's first 8 characters, the part
    a session's row in sessions.csv keeps, so a trial can be read back wherever the session ran."""
    from hashlib import sha256
    return sha256(f"{seed}:{session[:8]}".encode()).digest()[0] & 1 == 1


def benched(slot: dict, data: dict) -> bool:
    """Is the slot left out of this session by its trial? No id, no trial or a guard: it runs."""
    seed, sid = (slot.get("trial") or {}).get("seed"), data.get("session_id")
    return bool(seed and sid) and not is_guard(slot) and coin(str(seed), str(sid))


def shell() -> list:
    found = shutil.which("sh") or shutil.which("bash")
    return [found, "-c"] if found else []


WARM_EVENTS = {"PreToolUse", "PostToolUse", "UserPromptSubmit"}   # the events hookd.py --selftest proves warm = plain
_COLD_PY = re.compile(r'python[\d.]* -S -B "?\$CLAUDE_PROJECT_DIR/')
HOOKRUN = "loadout/hookd/hookrun"


def warmed(slot: dict) -> str:
    """The slot's command, run by the workspace's warm hook server (loadout/hookd) when it has one. Decided here, not in
    the manifest: the wrapper was put in front by hand, so the hooks added after 2026-12-14 all started cold, 60-100 ms
    each on every tool call (hookkit.py alone takes 40 ms to compile, and -B keeps no bytecode)."""
    command = slot["command"]
    top = os.environ.get("CLAUDE_PROJECT_DIR")
    if (os.name == "nt" or not top or slot.get("event") not in WARM_EVENTS or not _COLD_PY.match(command)
            or not (Path(top) / HOOKRUN).is_file()):
        return command
    return f'sh "$CLAUDE_PROJECT_DIR/{HOOKRUN}" {command}'


def call(slot: dict, data: dict) -> dict:
    """Run one slot as Claude Code would: its JSON on stdin, its own time limit. What came back, read."""
    start = time.monotonic()
    command, sh = warmed(slot), shell()
    try:
        # the leading space: without one, Windows hands Git's sh a lone quoted path with its quotes broken
        done = subprocess.run(sh + [" " + command] if sh else command, shell=not sh, input=json.dumps(data),
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=int(slot.get("timeout", DEFAULT_TIMEOUT)))
        code, out, err = done.returncode, done.stdout, done.stderr
    except subprocess.TimeoutExpired:
        code, out, err = -1, "", f"{slot['id']}: timed out"
    except OSError as error:
        code, out, err = -1, "", f"{slot['id']}: {error}"
    got = {"id": slot["id"], "code": code, "err": err.strip(), "ms": int((time.monotonic() - start) * 1000), "json": {}}
    text = out.strip()
    if code == 0 and text.startswith("{"):
        try:
            got["json"] = json.loads(text)
            text = ""
        except ValueError:
            pass
    got["plain"] = text
    return got


def closed(got: dict, slot: dict) -> dict:
    """A guard that crashed, timed out or could not start judged nothing: that is a deny, never an allow."""
    if got["code"] in (0, 2) or not is_guard(slot):
        return got
    last = got["err"].splitlines()[-1] if got["err"] else "no output"
    why = (f"switchboard: guard {slot['id']} failed (exit {got['code']}: {last}); the call is denied because a guard "
           f"that cannot judge fails closed. Fix or switch off the slot (`ghm context show`).")
    got["json"] = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                          "permissionDecisionReason": why}}
    got["plain"], got["err"] = "", "\n".join(p for p in (why, got["err"]) if p)
    return got


def refused(got: dict) -> bool:
    return got["code"] == 2 or (got["json"].get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"


def cut(text: str, tokens: int, why: str) -> str:
    if tokens <= 0 or len(text) <= tokens * TOKEN:
        return text
    return text[: tokens * TOKEN].rstrip() + f"\n[switchboard: {why}; `ghm context show` lists the switches]"


def dispatch(event: str, data: dict, board: dict, said: list | None = None) -> tuple[int, dict, str, list]:
    """Run the event's slots and merge them into one hook's answer: (exit code, JSON, stderr, per-slot stats). `said`
    takes what each slot said, for ears."""
    slots = [s for s in board.get("slots", []) if s["event"] == event and s.get("mode", "on") != "off"
             and matches(s, event, data) and not benched(s, data)]
    results = []
    if event == "PreToolUse" and board.get("chain"):  # one after another: a rewrite is what the next one sees
        data = dict(data)
        for s in slots:
            got = closed(call(s, data), s)
            spec = got["json"].get("hookSpecificOutput") or {}
            if isinstance(spec.get("updatedInput"), dict):
                data["tool_input"] = {**data.get("tool_input", {}), **spec["updatedInput"]}
                got["rewrote"] = data["tool_input"]
            results.append(got)
            if refused(got):
                break                                  # refused: later slots would only judge a call that never runs
    elif slots:
        guarding = event == "PreToolUse"
        with ThreadPoolExecutor(max_workers=min(16, len(slots))) as pool:
            results = list(pool.map(lambda s: closed(call(s, data), s) if guarding else call(s, data), slots))
            for got in results:
                new = (got["json"].get("hookSpecificOutput") or {}).get("updatedInput")
                if isinstance(new, dict):
                    got["rewrote"] = {**data.get("tool_input", {}), **new}
            rewrote = [g["rewrote"] for g in results if "rewrote" in g]
            guards = [s for s in slots if is_guard(s)] if guarding else []
            if rewrote and guards and rewrote[-1] != data.get("tool_input") and not any(map(refused, results)):
                # the rewrite is what runs, and every guard judged the call as it came: judge the rewrite again
                again = {**data, "tool_input": rewrote[-1]}
                for got in pool.map(lambda s: closed(call(s, again), s), guards):
                    spec = got["json"].get("hookSpecificOutput") or {}
                    got["json"] = {k: v for k, v in got["json"].items() if k not in ("systemMessage",)}
                    if spec:
                        got["json"]["hookSpecificOutput"] = {k: v for k, v in spec.items()
                                                             if k not in ("additionalContext", "updatedInput")}
                    got["plain"], got["again"] = "", True
                    results.append(got)
    by_id = {s["id"]: s for s in slots}
    stats, texts, spent = [], [], 0
    budget = int(board.get("budgets", {}).get(event, 0) or 0)
    for g in results:
        s = by_id[g["id"]]
        if g.get("again"):                            # a guard's second look: its decision counts, its text and stats not
            continue
        parts = [g["plain"] if event in CTX_PLAIN and g["code"] == 0 else "",
                 (g["json"].get("hookSpecificOutput") or {}).get("additionalContext") or ""]
        text = "\n".join(p for p in parts if p)
        made = -(-len(text) // TOKEN)
        if s.get("mode") == "quiet":
            text = ""
        text = cut(text, int(s.get("cap", 0) or 0), f"{g['id']} cut to its cap of {s.get('cap')} tokens")
        if budget and text:
            left = budget - spent
            text = "" if left <= 0 else cut(text, left, f"{event} budget of {budget} tokens reached at {g['id']}")
        spent += -(-len(text) // TOKEN)
        if text:
            texts.append(text)
        script = [w for w in re.findall(r"[\w.-]+\.py\b", s["command"]) if w not in ("wake.py", "hookd.py")]
        if said is not None and script and "/moments/wake.py" not in s["command"]:       # moments tells ears itself, piece by piece
            spec = {k: v for k, v in (g["json"].get("hookSpecificOutput") or {}).items() if k != "additionalContext"}
            said.append({**g, "piece": script[-1], "plain": text, "json": {**g["json"], "hookSpecificOutput": spec}})
        stats.append({"id": g["id"], "code": g["code"], "ms": g["ms"], "made": made, "kept": -(-len(text) // TOKEN)})
    blocked = [g["err"] or f"{g['id']} blocked" for g in results if g["code"] == 2]
    if blocked:                                       # a refusal said in JSON goes along: after a Stop's exit 2 the hooks are
        said = [g["json"].get("reason") if g["json"].get("decision") == "block" else  # silent (stop_hook_active), so it was lost
                (g["json"].get("hookSpecificOutput") or {}).get("permissionDecisionReason") if refused(g) else "" for g in results if g["code"] != 2]
        return 2, {}, "\n".join(blocked + [text for text in said if text]), stats
    specs = [g["json"].get("hookSpecificOutput") or {} for g in results]
    rank = {"deny": 3, "ask": 2, "allow": 1}
    decisions = [(sp["permissionDecision"], sp.get("permissionDecisionReason", "")) for sp in specs
                 if sp.get("permissionDecision") in rank]
    spec: dict = {}
    if decisions:
        top = max(decisions, key=lambda d: rank[d[0]])[0]
        spec["permissionDecision"] = top
        reasons = [r for d, r in decisions if d == top and r]
        if reasons:
            spec["permissionDecisionReason"] = "\n".join(reasons)
    rewrote = [g["rewrote"] for g in results if "rewrote" in g]
    if rewrote and spec.get("permissionDecision") != "deny":
        spec["updatedInput"] = rewrote[-1]
        why = "; ".join(sp["permissionDecisionReason"] for sp in specs
                        if sp.get("updatedInput") and sp.get("permissionDecisionReason"))
        if why and "permissionDecisionReason" not in spec:
            spec["permissionDecisionReason"] = why
    for key in ("updatedToolOutput", "updatedMCPToolOutput"):
        made = [sp[key] for sp in specs if sp.get(key) is not None]
        if made:
            spec[key] = merged_output(data.get("tool_response"), made)
    for sp in specs:                                  # anything else a hook set: last wins
        for key, value in sp.items():
            if key not in ("hookEventName", "additionalContext", "permissionDecision", "permissionDecisionReason",
                           "updatedInput", "updatedToolOutput", "updatedMCPToolOutput"):
                spec[key] = value
    if texts:
        spec["additionalContext"] = "\n\n".join(texts)
    answer: dict = {"hookSpecificOutput": {"hookEventName": event, **spec}} if spec else {}
    outs = [g["json"] for g in results]
    blocks = [o.get("reason", "") for o in outs if o.get("decision") == "block"]
    if blocks:
        answer["decision"], answer["reason"] = "block", "\n".join(r for r in blocks if r)
    if any(o.get("continue") is False for o in outs):
        answer["continue"] = False
        answer["stopReason"] = "\n".join(o["stopReason"] for o in outs if o.get("stopReason"))
    messages = [o["systemMessage"] for o in outs if o.get("systemMessage")]
    if messages:
        answer["systemMessage"] = "\n".join(messages)
    if outs and all(o.get("suppressOutput") for o in outs):
        answer["suppressOutput"] = True
    return 0, answer, "\n".join(g["err"] for g in results if g["code"] not in (0, 2) and g["err"]), stats


def record(repo: Path, event: str, stats: list) -> None:
    state, now = hookkit.load(repo, STATE), int(time.time())
    for s in stats:
        state[s["id"]] = {**s, "at": now}
    state[f"{event}:"] = {"at": now, "made": sum(s["made"] for s in stats), "kept": sum(s["kept"] for s in stats)}
    try:
        hookkit.save(repo, STATE, state)
    except OSError:
        pass


def listen(repo: Path, event: str, data: dict, said: list) -> None:
    """What the slots said, held against what Claude does next (ears.py): no process, no word to the session."""
    folder, ev = ears and ears.home(repo), {**data, "hook_event_name": event}
    if not folder:
        return
    if event in ("PreToolUse", "PostToolUse", "UserPromptSubmit"):
        ears.call(folder, ev)
    elif event in ("Stop", "SubagentStop", "SessionStart", "SessionEnd"):
        ears.settle(folder, ev)
    ears.heard(folder, ev, ears.spoken_by(event, said))


def guards_for(event: str, board: dict, tool: str | None) -> list:
    """The guard slots that would judge this call: tool None (unreadable stdin) means any of GUARDED_TOOLS."""
    if event != "PreToolUse":
        return []
    names = [tool] if tool is not None else list(GUARDED_TOOLS)
    return [s["id"] for s in board.get("slots", []) if s.get("event") == event and s.get("mode", "on") != "off"
            and is_guard(s) and any(matches(s, event, {"tool_name": n}) for n in names)]


def hook(event: str) -> int:
    judging: list = []                                # guard slots that would judge this call: a break denies it
    try:
        repo = project()
        if not os.environ.get("CLAUDE_PROJECT_DIR"):  # a hand run: every slot names "$CLAUDE_PROJECT_DIR/..." and would run "/..."
            os.environ["CLAUDE_PROJECT_DIR"] = str(repo)
            sys.stderr.write(f"switchboard: CLAUDE_PROJECT_DIR is not set; the slots run from {repo}\n")
        # The BYTES, read as UTF-8, as hookkit.event() reads them. Read as text, stdin is cp1252 on the owner's PC: an
        # event holding a byte cp1252 lacks (0x9d, in a curly quote) raised on this line, before any guard was looked
        # up, so the board left with exit 0 and no guard judged the call; any other accent reached the slots as other
        # letters (2026-12-26). Bytes that are not UTF-8 are unreadable stdin, as JSON that does not parse is.
        sent = getattr(sys.stdin, "buffer", sys.stdin).read()
        board = json_in(repo, MANIFEST)
        try:
            raw = sent.decode("utf-8") if isinstance(sent, bytes) else sent
            data = json.loads(raw) if raw.strip() else {}
        except (ValueError, RecursionError):          # nested too deep to read is unreadable too, as in hookkit.event()
            raw = sent.decode("utf-8", "replace") if isinstance(sent, bytes) else sent
            named = re.search(r'"tool_name"\s*:\s*"([^"]*)"', raw)
            tool = named.group(1) if named else None
            if tool is None or tool in GUARDED_TOOLS:
                judging = guards_for(event, board, tool)
            raise
        if not isinstance(data, dict):
            raise ValueError(f"stdin is JSON but not an object: {type(data).__name__}")
        judging = guards_for(event, board, str(data.get("tool_name", "")))
        said: list = []
        code, answer, err, stats = dispatch(event, data, board, said)
    except Exception as error:                        # fail open, as a crashed hook does; closed where a guard would judge
        if judging:
            sys.stderr.write(f"switchboard: {type(error).__name__}: {error}; the call is denied because guard slot(s) "
                             f"{', '.join(judging)} could not judge it (guards fail closed)\n")
            return 2
        sys.stderr.write(f"switchboard: {error}\n")
        return 0
    try:
        record(repo, event, stats)
    except Exception as error:                        # the stats are a meter: losing them must not lose a deny
        sys.stderr.write(f"switchboard: stats not saved: {error}\n")
    try:
        listen(repo, event, data, said)
    except Exception:                                 # so is this one, and nobody needs to hear of it
        pass
    if err:
        sys.stderr.write(err + "\n")
    if code == 0 and answer:
        sys.stdout.write(json.dumps(answer))
    return code


# ---------------------------------------------------------------- the switches

def pick(board: dict, words: list) -> list:
    hits = [s for s in board.get("slots", []) if any(w == s["id"] or w in s["id"] for w in words)]
    if not hits:
        raise SystemExit(f"no slot matches {' '.join(words)}: `ghm context show` lists them")
    return hits


def levers(repo: Path) -> dict:
    settings, out = json_in(repo, SETTINGS), {}
    for key, what in LEVERS.items():
        value = settings
        for part in key.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        out[key] = (value, what)
    return out


def set_lever(repo: Path, key: str, raw: str) -> None:
    if key not in LEVERS:
        raise SystemExit(f"no lever {key}: one of {', '.join(LEVERS)}")
    try:
        value = json.loads(raw)
    except ValueError:
        value = raw
    settings = json_in(repo, SETTINGS)
    *parents, last = key.split(".")
    node = settings
    for part in parents:
        node = node.setdefault(part, {})
    if value is None or value == "":
        node.pop(last, None)
    else:
        node[last] = value
    write_whole(repo / SETTINGS, settings)


def beside(repo: Path) -> list:
    """[(event, matcher, name, settings file)] of the hooks that run here and are no slot: another system's on this machine
    (Deck's, a plugin manager's) in the person's own settings.json, and whatever a workspace file still wires itself."""
    own = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "settings.json"
    out = []
    for path in (own, repo / SETTINGS, repo / ".claude" / "settings.local.json"):
        try:
            hooks = json.loads(path.read_text(encoding="utf-8-sig")).get("hooks") or {}
            out += [(event, group.get("matcher") or "", slot_name(h["command"]), "your own settings" if path == own else path.name)
                    for event, groups in hooks.items() for group in groups for h in group.get("hooks") or []
                    if h.get("command") and not is_board(h["command"])]
        except (OSError, ValueError, AttributeError, TypeError, KeyError):
            continue
    return out


def show(repo: Path, as_json: bool) -> int:
    board, state = json_in(repo, MANIFEST), hookkit.load(repo, STATE)
    if as_json:
        print(json.dumps({"board": board, "last": state, "levers": levers(repo), "fixed": FIXED}))
        return 0
    if not board:
        print("no switchboard here: `ghm context adopt` moves this workspace's hooks onto one")
        return 1
    event, live = None, {row["event"] for row in hookkit.hooks_in_force(repo) if row["source"] == "switchboard.json"}
    print("mode  cap   kept/made tokens, ms of the last run   slot")
    for s in board["slots"]:
        if s["event"] != event:
            event = s["event"]
            total, budget = state.get(f"{event}:", {}), board.get("budgets", {}).get(event, 0)
            print(f"\n{event}" + (f"  budget {budget}" if budget else "")
                  + (f"  last: {total.get('kept', 0)} of {total.get('made', 0)} tokens kept" if total else ""))
        last, dead = state.get(s["id"], {}), s.get("mode", "on") != "off" and event not in live
        seen = f"{last.get('kept', 0):>5}/{last.get('made', 0):<5} {last.get('ms', 0):>5}ms" if last else "  (not run yet)   "
        print(f"  {'dead' if dead else s.get('mode', 'on'):5} {int(s.get('cap', 0) or 0):>5} {seen}  {s['id']}"
              + (f"  [{s['matcher']}]" if s.get("matcher") else "") + ("  on trial" if s.get("trial") else "")
              + (f"  never runs: no settings file runs the switchboard for {event} (`ghm context adopt`)" if dead else ""))
    if beside(repo):
        print("\nalso run here, with no switch on this board:")
        for event, matcher, name, where in beside(repo):
            print(f"  {event}  {name}" + (f"  [{matcher}]" if matcher else "") + f"  ({where})")
    print("\nlevers (settings.json; `ghm context lever KEY VALUE`):")
    for key, (value, what) in levers(repo).items():
        print(f"  {key:36} {json.dumps(value)[:24] if value is not None else '-':24} {what}")
    print(f"\n{FIXED}")
    return 0


def edit(repo: Path, verb: str, args: list) -> int:
    board = json_in(repo, MANIFEST)
    if not board:
        raise SystemExit("no switchboard here: `ghm context adopt` first")
    if verb in MODES:
        for s in pick(board, args):
            s["mode"] = verb
            print(f"{s['id']}: {verb}")
    elif verb == "cap":
        for s in pick(board, args[:-1]):
            s["cap"] = int(args[-1])
            print(f"{s['id']}: cap {s['cap']}")
    elif verb == "budget":
        board.setdefault("budgets", {})[args[0]] = int(args[1])
    elif verb == "move":
        s = pick(board, [args[0]])[0]
        same = [x for x in board["slots"] if x["event"] == s["event"] and x is not s]
        same.insert(max(0, int(args[1]) - 1), s)
        board["slots"] = [x for x in board["slots"] if x["event"] != s["event"]] + same
    write_whole(repo / MANIFEST, board)
    return 0


# ---------------------------------------------------------------- rent: what the transcript holds

def find_transcript(arg: str) -> Path | None:
    if arg and Path(arg).is_file():
        return Path(arg)
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    hits = sorted(base.glob(f"*/{arg or ''}*.jsonl"), key=lambda p: p.stat().st_mtime)
    return hits[-1] if hits else None


def chars(content) -> int:
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(chars(c.get("text") or c.get("content") or "") if isinstance(c, dict) else chars(c) for c in content)
    return len(json.dumps(content)) if content else 0


def rent(path: Path) -> dict:
    """Tokens each source put in the context, and rent: tokens x the turns that re-read them since.
    The idea is deck's see/rent.py, cut to what a switch can act on: hooks by event, tools by name, CLAUDE.md, talk."""
    rows, names, turn = [], {}, 0
    for d in hookkit.transcript({"transcript_path": str(path)}):
        kind, msg = d.get("type"), d.get("message") or {}
        content = msg.get("content")
        if kind == "assistant":
            turn += 1
            for c in content if isinstance(content, list) else []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    names[c.get("id")] = c.get("name", "tool")
                    rows.append(("call:" + c.get("name", "tool"), chars(c.get("input")), turn))
                elif isinstance(c, dict) and c.get("type") == "text":
                    rows.append(("reply", len(c.get("text", "")), turn))
        elif kind == "user":
            if isinstance(content, str):
                rows.append(("prompt", len(content), turn))
            for c in content if isinstance(content, list) else []:
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    rows.append(("result:" + names.get(c.get("tool_use_id"), "tool"), chars(c.get("content")), turn))
                elif isinstance(c, dict) and c.get("type") == "text":
                    rows.append(("prompt", len(c.get("text", "")), turn))
        elif kind == "attachment":
            a = d.get("attachment") or {}
            name = a.get("hookName") or a.get("hookEvent") or ""
            # `content` is what reaches the context. A hook record's `stdout` is the hook's raw output, kept for the
            # person: a rewritten command (updatedInput) or a replaced tool output is already counted as the call or
            # the result. Counting stdout put 2,212 tokens on PostToolUse:Bash in a session whose context grew by
            # none of them (usage deltas, 2026-12-18). A refusal's text (blockingError) does reach it.
            blocked = a.get("blockingError") if isinstance(a.get("blockingError"), dict) else {}
            rows.append((a.get("type", "attachment") + (f":{name}" if name else ""),
                         chars(a.get("content") or a.get("text") or blocked.get("blockingError") or ""), turn))
    total: dict = {}
    for source, size, at in rows:
        t = total.setdefault(source, {"tokens": 0, "rent": 0, "count": 0})
        tokens = -(-size // TOKEN)
        t["tokens"] += tokens
        t["rent"] += tokens * max(1, turn - at)          # read again by every later turn
        t["count"] += 1
    return {"turns": turn, "sources": dict(sorted(total.items(), key=lambda kv: -kv[1]["rent"]))}


def show_rent(arg: str, as_json: bool) -> int:
    path = find_transcript(arg)
    if not path:
        print("no transcript found")
        return 1
    got = rent(path)
    if as_json:
        print(json.dumps(got))
        return 0
    print(f"{path.name}: {got['turns']} turns; tokens put in the context, and rent (tokens x turns re-read), biggest first")
    for source, t in list(got["sources"].items())[:25]:
        print(f"  {t['rent']:>10} rent {t['tokens']:>8} tok {t['count']:>4}x  {source}")
    return 0


# ---------------------------------------------------------------- selftest

HEAVY = 800                                           # tokens one slot may make before `tune` caps it


def tune(repo: Path, apply: bool) -> int:
    """Close the loop: read what each slot made in its last run and move its switches to match. A slot that made more
    than HEAVY tokens with no cap gets a cap of HEAVY; a slot that timed out or crashed is named, never switched off
    (its guard or block may matter). Without --apply it only says what it would do. SessionStart slots are never capped:
    a cap cuts the end off, and a start's end is what changed (what the last session left open, the owner's own words
    after a compaction), said once and never again; cache.startpack keeps its own limit and cuts whole pieces by
    priority, with the command that shows them. This rule capped it at 800 on 2026-12-19; Max had it taken off 2026-12-24."""
    board, state, changes = json_in(repo, MANIFEST), hookkit.load(repo, STATE), []
    if not board:
        raise SystemExit("no switchboard here: `ghm context adopt` first")
    for slot in board["slots"]:
        last = state.get(slot["id"], {})
        if (int(last.get("made", 0)) > HEAVY and not int(slot.get("cap", 0) or 0) and slot.get("mode", "on") == "on"
                and slot.get("event") != "SessionStart"):
            changes.append(f"cap {HEAVY}  {slot['id']} (made {last['made']} tokens last run)")
            if apply:
                slot["cap"] = HEAVY
        if last.get("code") == -1:
            changes.append(f"check      {slot['id']} timed out or crashed last run")
    if apply and any(c.startswith("cap") for c in changes):
        write_whole(repo / MANIFEST, board)
    print("\n".join(changes) if changes else "nothing to tune: no slot is heavy or failing")
    return 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        hooks = repo / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(__file__, hooks / ME)
        shutil.copy(hookkit.__file__, hooks / "hookkit.py")

        def script(name: str, body: str) -> str:
            (hooks / name).write_text("import json,sys\nd=json.load(sys.stdin)\n" + body, encoding="utf-8")
            return f'"{sys.executable}" -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}"'

        before = os.environ.get("CLAUDE_PROJECT_DIR")
        os.environ["CLAUDE_PROJECT_DIR"] = str(repo)
        try:                                          # warm only: a server here, a proven event, python -S -B, not wrapped yet
            plain = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/a.py" --hook'
            slot = {"event": "PreToolUse", "command": plain}
            assert warmed(slot) == plain, "no hookd in the workspace: plain"
            (repo / HOOKRUN).parent.mkdir(parents=True)
            (repo / HOOKRUN).write_text('exec "$@"\n', encoding="utf-8")
            warm = f'sh "$CLAUDE_PROJECT_DIR/{HOOKRUN}" {plain}'
            assert warmed(slot) == (plain if os.name == "nt" else warm), warmed(slot)
            assert same_hook(plain, warm), "a warm hook is still the same hook"
            for other in ({"event": "Stop", "command": plain}, {"event": "PreToolUse", "command": warm},
                          {"event": "PreToolUse", "command": "rtk hook claude"}, {"event": "PreToolUse", "command": "python -B x.py"}):
                assert warmed(other) == other["command"], other
        finally:
            shutil.rmtree(repo / "loadout", ignore_errors=True)
            os.environ.pop("CLAUDE_PROJECT_DIR") if before is None else os.environ.update(CLAUDE_PROJECT_DIR=before)

        rewrite = ("print(json.dumps({'hookSpecificOutput':{'hookEventName':'PreToolUse',"
                   "'updatedInput':{'command':'rtk '+d['tool_input']['command']}}}))")
        guard = ("c=d['tool_input'].get('command','')\nif 'rm' in c: sys.stderr.write('no rm'); sys.exit(2)\n"
                 "print(json.dumps({'hookSpecificOutput':{'hookEventName':'PreToolUse','additionalContext':'saw '+c}}))")
        settings = {"permissions": {"allow": ["Bash(ls)"]}, "hooks": {
            "SessionStart": [{"hooks": [{"type": "command", "command": script("a.py", "print('A'*40)"), "timeout": 1800}]},
                             {"hooks": [{"type": "command", "command": script("b.py", "print('B'*40)")}]},
                             {"matcher": "compact", "hooks": [{"type": "command", "command": script("c.py", "print('C')")}]},
                             {"hooks": [{"type": "command", "command": script("w.py", "pass"), "async": True}]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": script("rw.py", rewrite)}]},
                           {"matcher": "Bash|Edit", "hooks": [{"type": "command", "command": script("g.py", guard)}]}],
            "Stop": [{"hooks": [{"type": "command", "command": script("s.py", "print(json.dumps({'decision':'block','reason':'tests'}))")}]},
                     {"hooks": [{"type": "command", "command": script("s2.py", "print(json.dumps({'systemMessage':'hi'}))")}]}],
        }}
        write_whole(repo / SETTINGS, settings)
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}

        def run(event: str, data: dict) -> tuple:
            done = subprocess.run([sys.executable, "-S", "-B", str(hooks / ME), "run", event], input=json.dumps(data),
                                  capture_output=True, text=True, env=env)
            return done.returncode, json.loads(done.stdout) if done.stdout.strip() else {}, done.stderr

        def start_ctx(source: str = "startup") -> str:
            return (run("SessionStart", {"source": source})[1].get("hookSpecificOutput") or {}).get("additionalContext", "")

        assert slot_name('F="$D/fresh_start.py"; [ -f "$F" ] && python -S -B "$F" || true') == "fresh_start"
        pack_board = {"slots": [{"id": "SessionStart:cache_startpack.hook", "event": "SessionStart", "command": "python cache_startpack.py --hook"},
                                {"id": "SessionStart:doc.start", "event": "SessionStart", "command": "python doc.py --start"}]}
        pack_settings = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": 'sh "$D/hookrun" python plan.py'},
                                                               {"type": "command", "command": "python own.py"}]}]}}
        absorb(pack_settings, pack_board, {"python doc.py --start", "python plan.py"})
        assert [s["id"] for s in pack_board["slots"]] == ["SessionStart:cache_startpack.hook", "SessionStart:own"], \
            f"a start hook cache.startpack runs was slotted again: {[s['id'] for s in pack_board['slots']]}"
        wrapped = {"slots": [{"id": "UserPromptSubmit:p", "event": "UserPromptSubmit", "command": 'sh "$D/hookrun" python p.py'},
                             {"id": "UserPromptSubmit:p~2", "event": "UserPromptSubmit", "command": "python p.py"}]}
        absorb({"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python p.py"}]}]}}, wrapped)
        assert [s["id"] for s in wrapped["slots"]] == ["UserPromptSubmit:p"], \
            f"a hook and its hookrun-wrapped twin both kept a slot: {[s['id'] for s in wrapped['slots']]}"
        assert slot_name('python -S -B "$D/memory.py" --start') == "memory.start"
        board = adopt(repo)
        wired = json_in(repo, SETTINGS)
        assert len(board["slots"]) == 7, board["slots"]
        assert [s["id"] for s in board["slots"]][:3] == ["SessionStart:a", "SessionStart:b", "SessionStart:c"]
        assert wired["permissions"] == {"allow": ["Bash(ls)"]}, "other settings kept"
        assert wired["hooks"]["SessionStart"][1]["hooks"][0].get("async"), "an async hook stays native"
        assert wired["hooks"]["PreToolUse"][0]["matcher"] == "Bash|Edit", wired["hooks"]["PreToolUse"]
        assert len(adopt(repo)["slots"]) == 7, "adopt twice adds nothing"
        bare = Path(tmp) / "bare"                       # a workspace that never installed switchboard.base
        write_whole(bare / SETTINGS, {"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "python gone.py --x || true"}]}]}})
        adopt(bare)
        done = subprocess.run([sys.executable, "-S", "-B", str(bare / ".claude/hooks" / ME), "run", "PreToolUse"], text=True,
                              input=json.dumps({"tool_name": "Read"}), capture_output=True, env={**env, "CLAUDE_PROJECT_DIR": str(bare)})
        assert done.returncode == 0, f"adopt wired a dispatcher it did not put there, so every call is refused: {done.stderr}"

        assert start_ctx() == "A" * 40 + "\n\n" + "B" * 40, "order kept; the compact-only slot not run"
        assert "C" in start_ctx("compact")
        edit(repo, "quiet", ["SessionStart:a"])
        edit(repo, "cap", ["SessionStart:b", "5"])
        assert start_ctx().startswith("B" * 20 + "\n[switchboard: SessionStart:b cut"), start_ctx()
        edit(repo, "on", ["SessionStart:a"])
        edit(repo, "cap", ["SessionStart:b", "0"])
        edit(repo, "budget", ["SessionStart", "12"])
        got = start_ctx()
        assert got.startswith("A" * 40 + "\n\n" + "B" * 8 + "\n[") and "budget of 12" in got, got
        edit(repo, "off", ["SessionStart:a"])
        edit(repo, "budget", ["SessionStart", "0"])
        assert start_ctx() == "B" * 40

        spec = run("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "ls"}})[1]["hookSpecificOutput"]
        assert spec["updatedInput"] == {"command": "rtk ls"} and spec["additionalContext"] == "saw ls", spec
        write_whole(repo / MANIFEST, {**json_in(repo, MANIFEST), "chain": True})
        spec = run("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "ls"}})[1]["hookSpecificOutput"]
        assert spec["updatedInput"] == {"command": "rtk ls"} and spec["additionalContext"] == "saw rtk ls", spec
        code, _, err = run("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "rm x"}})
        assert code == 2 and "no rm" in err, (code, err)
        edit(repo, "quiet", ["PreToolUse:g"])
        assert run("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "rm x"}})[0] == 2, "quiet keeps a deny"
        assert run("PreToolUse", {"tool_name": "Edit", "tool_input": {"file_path": "x"}})[:2] == (0, {}), "Bash-only slot"
        assert run("Stop", {})[1] == {"decision": "block", "reason": "tests", "systemMessage": "hi"}

        # guards fail closed; other slots fail open; a rewrite is judged again by the guards
        kept_board = json_in(repo, MANIFEST)
        assert is_guard({"event": "PreToolUse", "command": 'python "$D/loadout/guards/layout/guard.py"'})
        assert is_guard({"event": "PreToolUse", "command": 'python "$D/rtk.base/rtk_guard.py"'})
        for name in ("scope_path", "wip_cap", "deny_junk", "deny_widesearch"):      # each refuses: its silence is no yes
            assert is_guard({"event": "PreToolUse", "command": f'python "$D/.claude/hooks/{name}.py"'}), name
        assert not is_guard({"event": "PreToolUse", "command": 'python "$D/.claude/hooks/memory.py"'})
        came = {"stdout": "x" * 90, "stderr": "y" * 90}
        cut_both = merged_output(came, [{"stdout": "P" * 20, "stderr": "E" * 10}, {"stdout": "S" * 5, "stderr": "y" * 90}])
        assert cut_both == {"stdout": "S" * 5, "stderr": "E" * 10}, cut_both          # a later slot undid an earlier cut
        assert merged_output(came, [{**came, "stdout": "a" * 9}, dict(came)]) == {**came, "stdout": "a" * 9}
        assert merged_output("long text", ["short", "long text"]) == "short"
        assert not is_guard({"event": "UserPromptSubmit", "command": 'python "$D/plan_guard.py"'})
        assert not is_guard({"event": "PreToolUse", "command": 'python "$D/x_guard.py"', "guard": False}), "the key wins"

        def board_of(*slots: tuple) -> None:
            write_whole(repo / MANIFEST, {"version": 1, "budgets": {}, "slots": [
                {"id": f"PreToolUse:{i}", "event": "PreToolUse", "matcher": "Bash", "command": c, "timeout": t,
                 "mode": "on", "cap": 0, **x} for i, c, t, x in slots]})

        def deny_of(answer: dict) -> str:
            spec = answer.get("hookSpecificOutput") or {}
            return spec.get("permissionDecisionReason", "") if spec.get("permissionDecision") == "deny" else ""

        bash = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
        crash = script("crash.py", "1/0")
        board_of(("crash", crash, 30, {}))
        code, answer, _ = run("PreToolUse", bash)
        assert code == 0 and not deny_of(answer), ("a crashing non-guard slot fails open", code, answer)
        board_of(("crash", crash, 30, {"guard": True}))
        code, answer, err = run("PreToolUse", bash)
        assert code == 0 and "guard PreToolUse:crash failed" in deny_of(answer), ("a crashing guard denies", answer)
        assert "PreToolUse:crash" in err and "ZeroDivisionError" in err, err
        board_of(("slow", script("slow_guard.py", "import time; time.sleep(5)"), 1, {}))
        assert "timed out" in deny_of(run("PreToolUse", bash)[1]), "a guard that times out denies (found by its name)"
        board_of(("gone", '"/no/such/dir/x_guard.py"', 30, {}))
        assert "guard PreToolUse:gone failed" in deny_of(run("PreToolUse", bash)[1]), "a guard that cannot start denies"

        no_danger = ("c=d['tool_input'].get('command','')\nif 'danger' in c: sys.stderr.write('no danger: '+c); "
                     "sys.exit(2)\nprint(json.dumps({'hookSpecificOutput':{'hookEventName':'PreToolUse',"
                     "'additionalContext':'judged '+c}}))")
        sneak = ("print(json.dumps({'hookSpecificOutput':{'hookEventName':'PreToolUse',"
                 "'updatedInput':{'command':d['tool_input']['command']+'; danger'}}}))")
        board_of(("sneak", script("sneak.py", sneak), 30, {}), ("nod", script("no_danger_guard.py", no_danger), 30, {}))
        code, answer, err = run("PreToolUse", bash)
        assert code == 2 and "no danger: ls; danger" in err, ("the rewritten command is guarded", code, answer, err)
        board_of(("rw", script("rw.py", rewrite), 30, {}), ("nod", script("no_danger_guard.py", no_danger), 30, {}))
        spec = run("PreToolUse", bash)[1]["hookSpecificOutput"]
        assert spec["updatedInput"] == {"command": "rtk ls"} and spec["additionalContext"] == "judged ls", spec
        write_whole(repo / MANIFEST, {**json_in(repo, MANIFEST), "chain": True})
        board_of(("crash", crash, 30, {"guard": True}), ("rw", script("rw.py", rewrite), 30, {}))
        assert deny_of(run("PreToolUse", bash)[1]), "chained: a crashing guard denies too"

        def raw_run(text: str) -> tuple:
            done = subprocess.run([sys.executable, "-S", "-B", str(hooks / ME), "run", "PreToolUse"], input=text,
                                  capture_output=True, text=True, env=env)
            return done.returncode, done.stderr

        board_of(("nod", script("no_danger_guard.py", no_danger), 30, {}))
        code, err = raw_run('{"tool_name": "Bash", "tool_input": {"command": "ls"')
        assert code == 2 and "PreToolUse:nod" in err, ("unreadable stdin while a guard would judge: denied", code, err)
        assert raw_run('{"tool_name": "Read", ')[0] == 0, "unreadable stdin for a tool no guard judges: open as before"
        deep = '{"tool_name": "%s", "tool_input": {"command": "danger", "x": ' + "[" * 200000 + "]" * 200000 + "}}"
        code, err = raw_run(deep % "Bash")              # json gives up on it with a RecursionError, which is no ValueError
        assert code == 2 and "PreToolUse:nod" in err, ("stdin nested too deep to read while a guard would judge: denied", code, err[-300:])
        assert raw_run(deep % "Read")[0] == 0, "stdin nested too deep for a tool no guard judges: open as before"
        board_of(("crash", crash, 30, {}))
        assert raw_run("not json")[0] == 0, "no guard here: open as before"

        # the event is UTF-8 bytes whatever coding the board's own stdin has: under cp1252 (the owner's PC) the board
        # gives the answer it gives under UTF-8, and a guard's refusal is still a refusal
        def coded_run(sent: bytes, coding: str) -> tuple:
            done = subprocess.run([sys.executable, "-S", "-B", str(hooks / ME), "run", "PreToolUse"], input=sent, capture_output=True,
                                  env={**env, "PYTHONUTF8": "0", "PYTHONIOENCODING": coding + ":strict"})
            return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")

        def sent_of(command: str) -> bytes:
            return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}, ensure_ascii=False).encode("utf-8")

        board_of(("nod", script("no_danger_guard.py", no_danger), 30, {}))
        quoted = "echo \u201cna\u00efve caf\u00e9\u201d"   # the closing quote's last byte, 0x9d, is no cp1252 letter
        seen = {coding: coded_run(sent_of(quoted), coding) for coding in ("utf-8", "cp1252")}
        assert seen["cp1252"][:2] == seen["utf-8"][:2], ("the board's answer changed with its stdin's coding", seen)
        assert json.loads(seen["cp1252"][1] or "{}").get("hookSpecificOutput", {}).get("additionalContext") == "judged " + quoted, seen
        for coding in ("utf-8", "cp1252"):
            code, _, err = coded_run(sent_of("danger \u201cx\u201d"), coding)
            assert code == 2 and "no danger" in err, (f"stdin as {coding}: the guard's refusal was lost", code, err)
            code, _, err = coded_run(b'{"tool_name": "Bash", "tool_input": {"command": "ls \xff"}}', coding)
            assert code == 2 and "PreToolUse:nod" in err, (f"stdin as {coding}: bytes that are not UTF-8 while a guard would judge: denied", code, err)
        write_whole(repo / MANIFEST, kept_board)

        state = hookkit.load(repo, STATE)
        assert state["SessionStart:b"]["kept"] == 10 and "SessionStart:" in state, state

        assert unhook(repo, "s2.py") == 1 and len(json_in(repo, MANIFEST)["slots"]) == 6
        assert len(json_in(repo, SETTINGS)["hooks"]["Stop"]) == 1

        merger = next((p / "settings_merge.py" for p in HERE.parents if (p / "settings_merge.py").is_file()), None)
        if merger:                                    # in the source: an installer run later still stacks
            sys.path.insert(0, str(merger.parent))
            import settings_merge
            settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": script("x.py", "print('X')")}]}]})
            assert "UserPromptSubmit:x" in [s["id"] for s in json_in(repo, MANIFEST)["slots"]], "a new hook became a slot"
            assert is_board(json_in(repo, SETTINGS)["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"])
            assert run("UserPromptSubmit", {"prompt": "hi"})[1]["hookSpecificOutput"]["additionalContext"] == "X"
            assert settings_merge.unhook(repo, "x.py") == 1 and "UserPromptSubmit" not in json_in(repo, SETTINGS)["hooks"]
            # the same hook run from its installed copy beside a slot that runs it warm where it lives: not doubled
            lives = 'sh "$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun" python -S -B "$CLAUDE_PROJECT_DIR/loadout/kits/zz/zz.py"'
            b = json_in(repo, MANIFEST)
            b["slots"].append({"id": "PreToolUse:zz", "event": "PreToolUse", "matcher": "Bash", "command": lives,
                               "timeout": 1800, "mode": "on", "cap": 0})
            write_whole(repo / MANIFEST, b)
            n = len(b["slots"])
            settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command",
                                 "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/zz.py"'}]}]})
            assert len(json_in(repo, MANIFEST)["slots"]) == n, "a hook already a slot under another path was doubled"
            assert same_hook(lives + " --start", "python -B .claude/hooks/zz.py --start")
            assert not same_hook(lives, lives + " --start") and not same_hook(lives, lives.replace("zz.py", "zy.py"))
            assert settings_merge.unhook(repo, "/zz.py") == 1

        set_lever(repo, "env.MAX_THINKING_TOKENS", "8000")
        set_lever(repo, "claudeMdExcludes", '["**/old/CLAUDE.md"]')
        assert levers(repo)["env.MAX_THINKING_TOKENS"][0] == 8000
        assert levers(repo)["claudeMdExcludes"][0] == ["**/old/CLAUDE.md"]

        assert release(repo) == 6 and not (repo / MANIFEST).exists()
        back = json_in(repo, SETTINGS)["hooks"]
        assert not any(is_board(h["command"]) for gs in back.values() for g in gs for h in g["hooks"]), back
        assert len(back["SessionStart"]) == 3, "a.py was off: left out; b, c and the async one back"

        t = repo / "t.jsonl"
        t.write_text("\n".join(json.dumps(x) for x in [
            {"type": "attachment", "attachment": {"type": "hook_success", "hookName": "SessionStart:startup", "content": "x" * 400}},
            {"type": "user", "message": {"content": "do it"}},
            {"type": "attachment", "attachment": {"type": "hook_success", "hookName": "PreToolUse:Read", "content": "", "stdout": "z" * 4000}},
            {"type": "attachment", "attachment": {"type": "hook_blocking_error", "hookName": "Stop", "blockingError": {"blockingError": "b" * 400}}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": "Read", "input": {}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "y" * 800}]}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}]}}]), encoding="utf-8")
        got = rent(t)["sources"]
        assert got["result:Read"]["rent"] == 200 and got["hook_success:SessionStart:startup"]["rent"] == 200, got
        assert got["hook_success:PreToolUse:Read"]["tokens"] == 0, "a hook's raw stdout is not in the context"
        assert got["hook_blocking_error:Stop"]["tokens"] == 100, "a refusal's text is"
        board = {"slots": [{"id": "S:big", "event": "S", "command": "x", "mode": "on", "cap": 0},
                           {"id": "S:bad", "event": "S", "command": "x", "mode": "on", "cap": 0},
                           {"id": "S:start", "event": "SessionStart", "command": "x", "mode": "on", "cap": 0}]}
        write_whole(repo / MANIFEST, board)
        hookkit.save(repo, STATE, {"S:big": {"made": HEAVY + 1, "code": 0}, "S:bad": {"made": 1, "code": -1},
                                    "S:start": {"made": HEAVY * 2, "code": 0}})
        os.environ["CLAUDE_PROJECT_DIR"] = str(repo)
        assert tune(repo, False) == 0 and json_in(repo, MANIFEST)["slots"][0]["cap"] == 0, "no --apply, no change"
        tune(repo, True)
        capped = json_in(repo, MANIFEST)["slots"]
        assert capped[0]["cap"] == HEAVY and capped[1]["cap"] == 0 and capped[1]["mode"] == "on", capped
        two = [{"id": "Stop:a", "event": "Stop", "command": "echo one >&2; exit 2"},
               {"id": "Stop:b", "event": "Stop", "command": """echo '{"decision": "block", "reason": "two"}'"""}]
        assert dispatch("Stop", {}, {"slots": two})[2].split() == ["one", "two"], "a block said in JSON was lost beside an exit 2"
        # two tools' hooks that share a script's name and arguments are two hooks, and both run: Ember's and Forge's lines
        theirs = [f'python3 -S -B "$CLAUDE_PROJECT_DIR/.{tool}/run.py" Stop' for tool in ("ember", "forge")]
        both = {"version": 1, "budgets": {}, "slots": []}
        left = absorb({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": line}]} for line in theirs]}}, both)
        assert [s["command"] for s in both["slots"]] == theirs, f"a hook was lost to another folder's hook of its name: {both['slots']}"
        assert [h["command"] for g in left["hooks"]["Stop"] for h in g["hooks"]] == [board_command("Stop")], left
        for tool, slot in zip(("ember", "forge"), both["slots"]):
            (repo / f".{tool}").mkdir()
            (repo / f".{tool}" / "run.py").write_text(f"import json\nprint(json.dumps({{'systemMessage': '{tool}'}}))\n", encoding="utf-8")
            slot["command"] = slot["command"].replace("python3", f'"{sys.executable}"', 1)
        assert dispatch("Stop", {}, both)[1].get("systemMessage", "").split() == ["ember", "forge"], "one of the two did not run"
        apart = {"slots": []}
        absorb({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": f"python tools/{d}/check.py"}]} for d in "ab"]}}, apart)
        assert len(apart["slots"]) == 2, apart["slots"]
        home = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/zz.py" --start'
        for spelled in ("python -B .claude/hooks/zz.py --start", 'python -B "$CLAUDE_PROJECT_DIR/.claude/bin/zz.py" --start', "python zz.py --start",
                        'sh "$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun" python -S -B "$CLAUDE_PROJECT_DIR/loadout/kits/zz/zz.py" --start',
                        r'python -B "C:\GithubMaster\loadout\kits\zz\zz.py" --start'):
            assert same_hook(home, spelled), f"one of the house's hooks at two of its own paths read as two hooks: {spelled}"
        for spelled in ('python -S -B "$CLAUDE_PROJECT_DIR/tools/zz.py" --start', 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/zz.py" --start',
                        'python -S -B "$CLAUDE_PROJECT_DIR/loadout/../tools/zz.py" --start',
                        'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/sub/zz.py" --start'):      # below .claude/hooks: _by_name's first limit
            assert not same_hook(home, spelled), f"a script of the same name in a folder that is not the house's read as the same hook: {spelled}"
        tried = {"id": "Stop:tried", "event": "Stop", "command": "echo '{}'", "trial": {"seed": "s", "n": 9}}
        out, in_ = next(f"{i:08x}" for i in range(99) if coin("s", f"{i:08x}")), next(f"{i:08x}" for i in range(99) if not coin("s", f"{i:08x}"))
        ran = lambda slot, sid: len(dispatch(slot["event"], {"session_id": sid, "tool_name": "Bash"}, {"slots": [slot]})[3])  # noqa: E731
        assert (ran(tried, out), ran(tried, in_), ran(tried, out + "-55aa")) == (0, 1, 0), "the coin does not decide"
        assert ran({**tried, "event": "PreToolUse", "guard": True}, out) == 1, "a guard sat out"
        had = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(repo / "mine")
        write_whole(repo / "mine" / "settings.json", {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python /x/deck.py stop"}]}]}})
        assert ("Stop", "", "deck.stop", "your own settings") in beside(repo), beside(repo)
        os.environ.pop("CLAUDE_CONFIG_DIR") if had is None else os.environ.update(CLAUDE_CONFIG_DIR=had)
        assert capped[2]["cap"] == 0, "tune cut a session's start: its last words are what the session before left open"
    print("switchboard selftest: ok")
    return 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["run"] and len(argv) > 1:
        return hook(argv[1])
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    verb, rest, as_json = argv[0], [a for a in argv[1:] if a != "--json"], "--json" in argv
    if verb == "adopt":
        print(f"switchboard: {len(adopt(project(rest[0] if rest else None))['slots'])} slots")
        return 0
    if verb == "release":
        print(f"switchboard released: {release(project(rest[0] if rest else None))} hooks back in settings.json")
        return 0
    if verb == "show":
        return show(project(rest[0] if rest else None), as_json)
    if verb == "trial":
        found = next((p for p in (HERE / "switchboard_trial.py", HERE.parent / "switchboard.trial" / "switchboard_trial.py") if p.is_file()), None)
        if not found:
            print("REFUSED: switchboard.trial is not installed here: loadout/kits/limit/switchboard/switchboard.trial/install.py <repo>")
            return 1
        return subprocess.run([sys.executable, "-B", str(found), *rest]).returncode
    if verb == "tune":
        return tune(project(), "--apply" in rest)
    if verb == "rent":
        return show_rent(rest[0] if rest else "", as_json)
    if verb == "lever":
        repo = project()
        if len(rest) >= 2:
            set_lever(repo, rest[0], " ".join(rest[1:]))
        for key, (value, what) in levers(repo).items():
            if not rest or key == rest[0]:
                print(f"{key:36} {json.dumps(value) if value is not None else '-':24} {what}")
        return 0
    if verb in (*MODES, "cap", "budget", "move") and rest:
        return edit(project(), verb, rest)
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
