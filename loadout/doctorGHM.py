"""doctorGHM, GithubMaster's doctor (GHM marks a tool that lives in GithubMaster). Says whether a workspace's pieces are present, current and running. It changes nothing, except at a session start (refresh(), untwin(), start_fix()).

    python <GithubMaster>/loadout/doctorGHM.py <repo> [<repo> ...]   one line per fault, exit 1 if any
    python <GithubMaster>/loadout/doctorGHM.py --start <repo>        the same for a SessionStart hook: silent when
                                                                 nothing is wrong, never exit 1. It also tells a new
                                                                 session when the folder already holds uncommitted
                                                                 work, which may be another session's (occupied()). It first
                                                                 puts back each hook copy git does not track that
                                                                 differs from GithubMaster's (refresh()), and takes
                                                                 out of settings.local.json each hook settings.json
                                                                 already runs (untwin()). A fault `ghm fix` mends
                                                                 (MEND) it has ghm fix repair, in one line (start_fix())
    python <GithubMaster>/loadout/doctorGHM.py --settings <repo>     only the settings fault below (a key named twice, a
                                                                 core tool denied): fast, for a commit gate; exit 1 if any
    python <GithubMaster>/loadout/doctorGHM.py --ties                what GithubMaster itself needs outside
                                                                 its own folder, and whether it is there

applyGHM.py brings a workspace up to date; this says whether it is. Installed is not the same as working: on
2026-11-16 RTK was installed in no workspace and nobody knew, and a graph was seven commits behind.
    differs       a hook file under .claude/hooks/ is not the copy GithubMaster holds now: an older
                  install, or an edit made in the workspace that never came back here. A copy kept
                  different on purpose is listed in .claude/hooks/kept-local.txt ("file.py sha12 why",
                  sha12 of the GithubMaster copy it was merged from) and told again once that one changes
    behind        hook copies git tracks that are byte for byte an older GithubMaster copy (any version in its
                  history): no local edit can be lost, so they are one line, with the command that brings them level
                  (`ghm upstream <ws> --write`), not one `differs` each (43 of 52 in six workspaces, 2026-12-31)
    not run       a hook file is there, and no hook and no check in the workspace runs it; or it runs, and not at an
                  event its installer wires, such as the start (half_wired())
    retired       a hook runs a file that GithubMaster ships as no hook: it reads no hook input and no installer wires
                  it. A retired hook whose file a helper of the same name took over (brain's read_outline.py
                  refused every Read, 2026-12-24 to 2026-12-31): `ghm apply` cannot take a line out, so it is told
    off           a GUARD's hook file is there and its .claude/switchboard.json slot is switched off. Any other slot
                  switched off is somebody's choice, not a fault: it is said in one `resting` line and counted nowhere
    broken        a hook in the settings runs a file that is not there
    disarmed      a guard's file is whole and it cannot refuse: wired async, behind `|| true`, on fewer tools than its
                  installer says (disarmed()), or the gate no longer stands before a commit (gate_open())
    stand-in      a file or a setting makes Python run something else in place of what the hooks import (imposters())
    settings      .claude/settings.json names one key twice in one place (JSON keeps the last, so the first
                  is dropped unseen: a second "SessionEnd" stopped shutdown_stub.py --end, 2026-12-12 to
                  2026-12-16), or its deny list takes away a tool no session works without (CORE)
    missing       a piece of a stack the workspace recorded ships a hook file that is not there, or the doctor's own
                  start hook, which lies under every stack, is gone from the settings. A piece the
                  workspace left out (`without` in its config/stack.txt) is not looked for; one it added is
    no limit      hooks without the time limit installers now write
    twice         one script runs twice on one event: a hook of .claude/settings.json and one of
                  settings.local.json (or ~/.claude/settings.json) run the same file, a copy and its kit
                  path. Both run (tested); an identical command runs once and is not told. What a start
                  hook prints then enters every request twice (22-mine.md: 6 of 13 local hooks here).
                  A session start takes a settings.local.json twin out itself (untwin()), so this is told
                  only of ~/.claude/settings.json, which is never edited, or of a tracked settings.local.json
    preset        .claude/preset.txt names a preset no file under loadout/presets/ is called
    night         a job of config/night.txt failed, ran out of time or could not start the last time sleep.runner ran
                  it (its log, ghm-night/log.txt in the git folder, is read here and nowhere else)
    cloud         GithubMaster in a cloud session: the setup's receipt (cloudGHM.py) is missing, names a cut step, names another
                  preset than preset.txt, lists a failed step, or is old (OLD_SETUP): days and commits behind this checkout
    tool          rtk or graphify is not installed; a commit newer than the graph changed code; git no
                  longer runs graphify's hooks; hc (herdr-core) is installed and nothing guards it
A piece that ships no hook file (deny rules, templates, vault settings) cannot be judged from outside.

At a session start (--start) it examines the checkout the session works in: in a git worktree Claude Code
runs the main checkout's hooks and names the worktree only in the event, and a fault in the main checkout
is another session's to hear about. It also leaves a graph that is behind to graph_fresh.py when that hook
is installed: it rebuilds the graph at the same session start and says so itself, and a rebuild that fails
is still reported here.

A session start is told a fault once (report): the first session to start or resume after it appears is told
it, with the order to tell the owner. The next sessions get one line that says faults are known and how to list
them, and a resumed session nothing. A fault still there a day later is told again, once.

    --selftest
"""

from __future__ import annotations

import ast
import functools
import importlib.util
import json
import marshal
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from difflib import SequenceMatcher
from pathlib import Path

sys.dont_write_bytecode = True     # it loads other tools to examine them, and must leave no cache among the code
G = Path(__file__).resolve().parent        # loadout/
sys.path.insert(0, str(G))
import applyGHM as apply  # noqa: E402
import readyGHM as ready  # noqa: E402
sys.path.insert(0, str(apply.settings_merge.find_piece("graphify.base")))
import graph_fresh as fresh  # noqa: E402

BY_HAND = {"fractal_rules.py",      # copied to be run by a person (`fractal_rules.py write`), by no hook: fractal.rules says so
           # commands, by no hook: each installer's docstring names the command (stacks meters, memory-lab, toolbox)
           "budget_count.py", "cache_lint.py", "changelog.py", "defs_map.py",
           "digests.py", "recall_probe.py", "skill_cap.py", "trigram_index.py",
           "sleep_cards.py",     # sleep.cards: prints when asked, no night job since 2026-12-23
           "triage.py", "blindspot.py", "helpcost.py", "ledger_run.py",     # lift.triage, recall.blindspot, route.helpcost, ledger.run
           "guide_whyline.py",     # guide.whyline: a tool run on demand
           "hive.py",              # bee.base: a bot runs when it is called; only --cue wires it, so a plain `hive` was called not run
           "fractal_helper.py", "fractal_vault.py"}  # fractal.herdr, fractal.obsidian: "No hook", by their docstrings
ELSEWHERE = {"moments.py": ".claude/moments", "wake.py": ".claude/moments",     # copied by its installer outside .claude/hooks/
             "first_bad.py": ".claude/skills/first-bad",
             "ship.py": ".claude/bin",     # breath.ship: every workspace with it was called NOT ALIVE (seen 2026-12-24, stack factory)
             "situation.py": ".claude/hooks/situations",     # called missing in every workspace with situations.router (2026-12-24)
             "leanp.py": ".claude/bin", "fixtests.py": ".claude/bin", "preflight.py": ".claude/bin"}     # and these (2026-12-26)
STAYS = {"bench_pick.py",     # GithubMaster's own bench beside a piece: its installer copies it nowhere
         "lean_p.py", "dupes_hooks.py",   # nor one it runs from GithubMaster's own folder
         "state.py",                      # nor one its installer adds only where the repo has background gates
         "hive_exam.py", "hive_breed.py",  # nor two it brings only when asked (--lab): a fresh `hive` was NOT ALIVE (2027-01-02)
         "test_conflict_markers.py", "test_autobuild.py",      # nor a piece's own test cases
         "mainpush_githook.py", "secrets_githook.py"}     # copied into the git folder (settings_merge.git_hook). These were
# called missing in every workspace with the stack `safe`, right after it was applied (2026-12-26)
RENAMED = {"session_guard.py": "guards/layout/guard.py"}      # the one file an installer copies under another name
SHIPPED = {path.name: path for path in sorted(p for piece in apply.settings_merge.piece_folders(G) for p in piece.glob("*.py"))
           if path.name != "install.py"}   # only files a piece's installer copies, at any depth: a workspace's own alive.py
# is not ours. From the walk find_piece made above: a second walk of loadout/ cost ~80 ms a doctor (2026-12-13).
KIT = "hookkit.py"
SHIPPED["ears.py"] = G / "kits" / "ears.py"       # imported by switchboard.py, which works without it but counts nothing
SHIPPED[KIT] = G / "kits" / KIT           # no piece's own file, and most guards import it: emptied, it let most of the 19 dangers `safe`
# stops get through and the doctor said nothing (vaccineGHM --unplug, 2026-12-26)
TOOLS = ("python", *ready.PROGRAMS)       # every program a piece runs: readyGHM.PROGRAMS is the one list
KEPT = ".claude/hooks/kept-local.txt"   # hook copies a workspace keeps different on purpose: "<file.py> <sha12> <why>"
TOLD = "doctor-told.json"     # in the repository's own git folder, which its worktrees share: each fault told, and when
REMIND = 24 * 3600            # seconds: a fault still there this long after it was told is told again, once


# What mends each kind of fault: (ghm fix does it itself, the command or the act). `ghm fix` and bare `ghm` read
# it, so a fault never ends at "tell the owner": it ends at a line to run. {ws} is the workspace.
MEND = {"missing": (True, "ghm apply {ws}"), "broken": (True, "ghm apply {ws}"), "no limit": (True, "ghm apply {ws}"),
        "not run": (True, "ghm apply {ws}"), "disarmed": (True, "ghm apply {ws}"),
        "stand-in": (False, "delete the file, or take out the setting, that the line names"),
        "differs": (False, "keep the workspace's edit (a line in .claude/hooks/kept-local.txt) or take GithubMaster's copy: ghm apply {ws}"),
        "settings": (False, "edit .claude/settings.json by hand: the line says which key"),
        "twice": (False, "take the hook out of the second settings file the line names"),
        "behind": (False, "ghm upstream {ws} --write"),
        "retired": (False, "take the hook line out of the settings file the line names"),
        "preset": (False, "ghm preset list, then write one of its names in .claude/preset.txt"),
        "cloud": (False, "run the cloud setup again (cloud-environment/)"),
        "tool": (False, "ghm ready {ws} --install-tools"),
        "nothing": (False, "ghm go {ws}"),
        "no folder": (False, "check the path; ghm list names the workspaces this PC knows"),
        "doctor": (False, "ghm doctor {ws}")}
TYPED = re.compile(r"(?:ghm|git|python|graphify|uv|npm) ")       # how a remedy starts when it is a line to run
BY_EYE = "by hand: the line says what"                          # the one remedy that names no command and no act


def first_step(told: list[tuple[str, str]]) -> str:
    """Of (fault line, what mends it) pairs, the one thing to do next: a command to run before an act, and never BY_EYE's
    bare words, which sent a reader back to a list of seven (2026-12-26, `ghm` on GithubMaster itself): the line itself."""
    best = min(told, key=lambda pair: (not TYPED.match(pair[1]), pair[1] == BY_EYE), default=None)
    if not best:
        return ""
    return best[1] if best[1] != BY_EYE else "by hand: " + " ".join(best[0].split())


def resting(repo: Path) -> str:
    """One line on the switchboard slots switched off on purpose, "" when none is. Until 2026-12-26 each was a fault, so a
    workspace that had turned one hook off could never be `alive` again and its real faults hid among them."""
    slots = sorted(switched_off(repo).values())
    return f"resting     {len(slots)} hook{'s' if len(slots) > 1 else ''} switched off on purpose ({', '.join(slots[:3])}" \
           f"{', ...' if len(slots) > 3 else ''}): `ghm context show` lists them, `ghm context on <slot>` wakes one" if slots else ""


def on_record(repo: Path) -> list[str]:
    """What the owner may have chosen and nothing else here would say, a line each: hooks switched off (resting()), hook
    copies kept different (KEPT), and a guard's own limit moved in the settings. No faults: but an emptied guard on that
    list, and GHM_CUT_LINES=999999, each let a danger through while the doctor said only `alive` (duelGHM, 2026-12-26)."""
    hooks, out = Path(repo) / ".claude" / "hooks", [resting(repo)]
    kept = sorted(name for name in kept_local(hooks) if (hooks / name).is_file())
    out += [f"kept        {len(kept)} hook file{'s' if len(kept) > 1 else ''} different from GithubMaster's on purpose ({', '.join(kept)}), by {KEPT}"] if kept else []
    said = "\n".join(text for path, text in scripts_said(hooks) if SHIPPED.get(path.name, G).is_relative_to(G / "guards")) if hooks.is_dir() else ""
    knobs = [f"{name}={value}" for name, value in sorted(session_env(repo).items()) if name.startswith("GHM_") and name != "GHM_OWNER" and name in said]
    return [line for line in out if line] + ([f"set         in the settings, by hand or by a piece, and read by the guards here: {', '.join(knobs)}"] if knobs else [])


# A project with no environment picked runs on claude.ai's built-in one, which has no setup script: on 2026-12-26 every
# thread of such a project had run without rtk, graphify, the preset or one GHM hook, and the fault named no way out.
NO_SETUP = ("The owner picks an environment whose setup script runs it, once: in a project, Project settings, Cloud environment; "
            "in a single session, the environment menu. GithubMaster's own is 'GithubMaster research'. Sessions started after that have it")


START_FIX = 30                # seconds `ghm fix` may take at a session start before the doctor reports instead


def start_fix(repo: Path, found: list[str]) -> str:
    """`ghm fix` at a session start (Max, 2026-12-18): when a fault is one it mends (MEND) and the workspace records a
    stack or a preset to apply again, run it, and say so in one line. "" when there is nothing to repair, so a
    healthy start costs nothing more: the check reads the faults already found. The faults it leaves are reported
    as before; one it could not mend in START_FIX seconds is left to the report, with its command."""
    repo = Path(repo)
    ghm = Path(__file__).resolve().parent / "ghmGHM.py"
    if (G.parent / "lens.json").is_file():             # run from a small GithubMaster: the whole one repairs, while it is there
        whole = Path(json.loads((G.parent / "lens.json").read_text(encoding="utf-8"))["source"]) / "loadout" / "ghmGHM.py"
        ghm = whole if whole.is_file() else ghm
    if not any(remedy(line, repo)[0] for line in found) or not ghm.is_file() or not (
            (repo / "config" / "stack.txt").is_file() or (repo / ".claude" / "preset.txt").is_file()):
        return ""
    try:
        done = subprocess.run([sys.executable, "-B", str(ghm), "fix", str(repo)], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=START_FIX)
    except (OSError, subprocess.TimeoutExpired):
        return f"doctorGHM: ghm fix did not finish in {START_FIX} s at this start; run it: ghm fix"
    lines = done.stdout.splitlines()
    counts = re.search(r"(\d+) faults?, (\d+) fixed", lines[0] if lines else "")
    if not counts or counts.group(2) == "0":
        return ""
    did = next((" ".join(line.split()) for line in lines[1:] if line.startswith("    ") and not line.startswith("     ")), "")
    return f"doctorGHM: ghm fix repaired {counts.group(2)} of {counts.group(1)} faults at this start" + (f" ({did})" if did else "")


def remedy(fault: str, repo: Path | None = None) -> tuple[bool, str]:
    """(ghm fix repairs it itself, what repairs it) for one fault line, by the kind the line opens with. A folder that
    records no stack and no preset (a .claude/ of its owner's own) has nothing `ghm apply` can put back: it refuses."""
    kind = next((kind for kind in (*MEND, "off") if fault.startswith(kind)), "")
    if repo and MEND.get(kind) == (True, "ghm apply {ws}") and not (
            (Path(repo) / "config" / "stack.txt").is_file() or (Path(repo) / ".claude" / "preset.txt").is_file()):
        return False, 'add "timeout": 1800 to that hook in .claude/settings.json' if kind == "no limit" else "ghm fit {ws}, then ghm apply {ws} <stack>"
    if kind == "twice" and fault.endswith(".claude/settings.local.json"):
        return True, "ghm fix {ws}"          # untwin() takes it out (an untracked settings.local.json only)
    if kind == "differs" and "keeps local edits" in fault:
        return False, "ghm upstream {ws} --write"          # apply leaves a copy the kept list names
    if kind == "disarmed" and "core.hooksPath" in fault:
        return False, "git -C {ws} config core.hooksPath .githooks"
    if kind == "disarmed" and repo and (installer := own_installer(fault, Path(repo))):
        return False, f'python -B "{installer}" {{ws}}'          # {ws} is quoted where it is used
    if kind == "cloud" and "old:" in fault:
        return False, f"python3 -B {(G / 'cloudGHM.py').as_posix()} {G.parent.parent.as_posix()}"
    if kind == "cloud" and "no receipt" in fault:
        return False, "pick a cloud environment that runs the setup (the line says where); for this one session: python3 -B {ws}/loadout/cloudGHM.py {ws}/.."
    if kind == "tool" and "code graph is missing" in fault:
        return False, "graphify update {ws} --force"          # what graph_fresh.py runs at a session start
    if kind == "tool" and "not in this folder" in fault:
        return False, f"write {re.search(r'waits for (.+?), which', fault)[1]} there, then: ghm apply {{ws}}"
    if kind == "tool" and "not installed" not in fault and "RTK is off" not in fault:
        return False, BY_EYE          # a graph behind, a git hook gone: no program to install
    if kind == "off" and "ghm context on " in fault:
        return False, fault.split("`")[1]
    return MEND.get(kind, (False, BY_EYE))


def recorded_pieces(repo: Path) -> set | None:
    """The pieces (by folder name: cut.ask) that `ghm apply` puts in the workspace again: its stacks' lineup, or its
    preset's pieces. None when the record cannot be read, or there is none."""
    try:
        if (Path(repo) / "config" / "stack.txt").is_file():
            return {Path(piece).name for piece, _, _ in apply.lineup(*apply.chosen(repo))}
        record = Path(repo) / ".claude" / "preset.txt"
        name = (record.read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].strip() if record.is_file() else ""
        if not name:
            return None
        sys.path.insert(0, str(G / "presets"))
        import presetGHM
        return {str(entry).split()[0] for entry in presetGHM.preset_named(name).get("pieces", []) if str(entry).split()}
    except (SystemExit, OSError, ValueError, AttributeError):
        return None


def own_installer(fault: str, repo: Path) -> str:
    """For a `disarmed` guard whose piece the workspace's record does not install, that piece's installer: `ghm apply`
    reapplies the record and leaves the guard as it is. brain's cut_ask.py was told to `ghm preset apply spark-long`,
    which holds no cut.ask, and every session start ran the whole preset again for nothing (2026-12-31). "" otherwise."""
    words = fault.split()
    source = SHIPPED.get(words[1]) if len(words) > 1 else None
    installer = source.parent / "install.py" if source else None
    pieces = recorded_pieces(repo) if installer and installer.is_file() else None
    return installer.as_posix() if pieces is not None and source.parent.name not in pieces else ""


def git(repo: Path, *asks: tuple) -> list[str]:
    """git's answers, asked all at once: on this PC one git start can take a second."""
    runs = [subprocess.Popen(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             text=True, encoding="utf-8", errors="replace") for args in asks]
    return [run.communicate()[0].strip() for run in runs]


def ours(path: Path, source: Path) -> bool:
    """A file under a renamed copy's name is GithubMaster's copy only if it opens as the source does: another
    kit may ship its own file under that name (brain's repo-kit writes its own session_guard.py)."""
    first = lambda file: file.read_text(encoding="utf-8", errors="replace").lstrip().splitlines()[:1]  # noqa: E731
    return first(path) == first(source)


def dead_hooks(entries: list, files: list[Path]) -> list[str]:
    """A hook that fails at every call, found without running it (2026-12-11: `pythonn ...` and a hook file with a syntax
    error read ALIVE): the program a command starts is not on PATH (readyGHM's programs are the tool fault's), or a wired file does not parse."""
    out = []
    for hook in entries:
        words = shlex.split(hook["command"], posix=True) if isinstance(hook, dict) and isinstance(hook.get("command"), str) else []
        words = [w for w in words if not re.fullmatch(r"[A-Za-z_]\w*=.*", w)][:1]
        if words and re.fullmatch(r"[A-Za-z][\w.+-]*", words[0]) and words[0] not in ready.PROGRAMS and not shutil.which(words[0]) \
                and words[0] not in ("cd", "echo", "exit", "true", "false", "test", "sh", "bash", "cmd", "powershell", "pwsh", "env"):
            out.append(f"broken      a hook starts {words[0]}, which is not a program on this PC: it fails at every call")
    for path in files:
        try:
            ast.parse(path.read_text(encoding="utf-8-sig", errors="replace"))
        except (SyntaxError, ValueError, RecursionError) as error:
            out.append(f"broken      {path.name} does not parse ({str(error)[:60]}): it fails at every call")
    return sorted(set(out))


CORE = ("Bash", "Read", "Edit", "Write", "Grep", "Glob", "Task", "Agent", "ToolSearch")   # a bare deny of one cripples a session


def settings_shape(text: str, where: str = ".claude/settings.json") -> list[str]:
    """Faults json.loads hides: a key named twice in one object (the first is dropped), and a deny rule that takes
    away a CORE tool whole (a rule with a pattern, Edit(x), takes only part and is fine)."""
    twice = []

    def pairs(items: list) -> dict:
        seen = [key for key, _ in items]
        twice.extend(sorted({key for key in seen if seen.count(key) > 1} - set(twice)))
        return dict(items)

    try:
        parsed = json.loads(text, object_pairs_hook=pairs)
    except ValueError:
        return []                              # faults() already says it does not parse
    deny = (parsed.get("permissions") or {}).get("deny") or [] if isinstance(parsed, dict) else []
    cut = [tool for tool in CORE if tool in deny]
    # Task and Agent alone denied is tools.core --no-agents, a measured choice (lean-bone, bone-ledger: a session works
    # without subagents), not a crippled session: said at every start it was 425 bytes of false alarm (2026-12-18)
    cut = [] if set(cut) <= {"Task", "Agent"} else cut
    return ([f"settings    {where} names {', '.join(map(repr, twice))} twice in one place: JSON keeps the last, the first never runs"] * bool(twice)
            + [f"settings    {where} denies {', '.join(cut)}: no session can work without them"] * bool(cut))


def hooks_off(repo: Path, home: Path | None = None) -> list[str]:
    """`disableAllHooks: true` in the repo's settings, its settings.local.json or the user's own settings turns every hook
    off, so no piece runs however well it is wired (2026-12-13: the doctor said ALIVE over it; apply only warned)."""
    out = []
    for where, path in ((".claude/settings.json", repo / ".claude" / "settings.json"),
                        (".claude/settings.local.json", repo / ".claude" / "settings.local.json"),
                        ("~/.claude/settings.json", (home or Path.home()) / ".claude" / "settings.json")):
        try:
            held = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
        except (ValueError, OSError):
            continue                           # a file that does not parse is another fault's to tell
        if isinstance(held, dict) and held.get("disableAllHooks") is True:
            out.append(f"off         {where} sets disableAllHooks: no hook runs, so no piece here works")
    return out


def user_servers(repo: Path, config: Path | None = None) -> str:
    """" graph_serve" when ~/.claude.json starts graphify's MCP server for this folder, else "". graphify.cloud
    registers the server there, as `python -m graphify.serve` (graph_serve.py's own job, done by graph_serve's
    finder at install), so the copied graph_serve.py runs from nothing and was called a fault at every start of
    the cloud /home/user workspace (2026-12-12), which a session is told to report before other work."""
    config = config or Path.home() / ".claude.json"
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    projects = data.get("projects") if isinstance(data, dict) and isinstance(data.get("projects"), dict) else {}
    mine = projects.get(Path(repo).resolve().as_posix()) or {}
    servers = mine.get("mcpServers") if isinstance(mine, dict) else None
    return " graph_serve" if "graphify.serve" in json.dumps(servers or {}) else ""


def through_board(repo: Path, parsed: dict) -> dict:
    """The settings with a switchboard's slots read as the hooks they are (kits/limit/switchboard). settings.json
    then holds one `switchboard.py run <event>` entry per event and .claude/switchboard.json holds the hooks: read
    alone, the settings called 11 wired hooks unrun and RTK off at every session start (2026-12-18). A slot switched
    off is left out, and so is an event whose board entry is gone: nothing runs those."""
    try:
        board = json.loads((repo / ".claude" / "switchboard.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return parsed
    slots = board.get("slots") if isinstance(board, dict) else None
    hooks = {event: list(groups) for event, groups in parsed.get("hooks", {}).items() if isinstance(groups, list)}
    boarded = {event for event, groups in hooks.items() if re.search(r"switchboard\.py\\?\"? run " + re.escape(event) + r"\b",
                                                                    json.dumps(groups))}
    for slot in slots if isinstance(slots, list) else []:
        if (isinstance(slot, dict) and slot.get("event") in boarded and slot.get("mode", "on") != "off"
                and isinstance(slot.get("command"), str)):
            hook = {"type": "command", "command": slot["command"], "timeout": slot.get("timeout", 1800)}
            hooks[slot["event"]].append({"matcher": slot["matcher"], "hooks": [hook]} if slot.get("matcher") else {"hooks": [hook]})
    return {**parsed, "hooks": hooks}


def runners(repo: Path, servers: bool = True) -> str:
    """All text that can run a copied hook file: a hook, a check, a server .mcp.json starts (graph_serve.py), the
    start hooks briefs.base holds, a graph server ~/.claude.json starts. settings.local.json too: a --local apply
    wires its hooks there only (compact_indra.py was called unrun, 2026-11-28). servers=False leaves out that last
    one: such a server runs `python -m graphify.serve`, graph_serve.py's job, never the file itself."""
    settings, jobs = repo / ".claude" / "settings.json", repo / "config" / "night.txt"
    text = "".join(place.read_text(encoding="utf-8-sig", errors="replace") for place in (
        settings, repo / "config" / "checks.txt", repo / ".mcp.json", repo / ".claude" / "settings.local.json",
        repo / ".claude" / "briefs.json") if place.is_file()) + (user_servers(repo) if servers else "") + switchboard_commands(repo) + startpack_commands(repo)
    # a night job is run by sleep.runner; where that hook is not wired nothing runs the list, and its jobs stay `not run`
    return text + (jobs.read_text(encoding="utf-8", errors="replace") if "sleep_runner.py" in text and jobs.is_file() else "")


def startpack_commands(repo: Path) -> str:
    """The start hooks .claude/startpack.txt lists: cache.startpack is then the one SessionStart entry and runs each
    line, so a hook only that list names is wired (2026-12-18: graph_map.py and rtk_guard.py ran from the list, the
    doctor read settings.json only, called the graph a fault at every stale start and skipped the RTK check).
    hookkit.hooks_in_force() is the one reader of where hooks are listed."""
    return "\n" + "\n".join(row["command"] for row in in_force(repo) if row["source"] == "startpack.txt")


def switchboard_commands(repo: Path) -> str:
    """The commands of .claude/switchboard.json's slots that are not off. settings.json then holds one line,
    `switchboard.py run <event>`, and the switchboard runs each slot, so a hook only a slot names is wired
    (2026-12-18: 11 hooks were called 'not run' on GithubMaster)."""
    return "\n".join(row["command"] for row in in_force(repo) if row["source"] == "switchboard.json")


def in_force(repo: Path) -> list:
    if str(G / "kits") not in sys.path:
        sys.path.insert(0, str(G / "kits"))
    import hookkit
    return hookkit.hooks_in_force(repo)


def switched_off(repo: Path) -> dict[str, str]:
    """Slot id by command for each .claude/switchboard.json slot switched off (mode `off`). Its hook file is
    installed and nothing runs it, on purpose: never told `not run`, never taken out as unserved, so
    switching the slot back on finds it there."""
    try:
        slots = json.loads((repo / ".claude" / "switchboard.json").read_text(encoding="utf-8-sig")).get("slots", [])
    except (OSError, ValueError, AttributeError):
        return {}
    return {str(s.get("command", "")): str(s.get("id", s.get("event", "?"))) for s in slots
            if isinstance(s, dict) and s.get("mode") == "off"} if isinstance(slots, list) else {}


EVENT = re.compile(r"SessionStart|SessionEnd|UserPromptSubmit|P(?:re|ost)ToolUse(?:Failure)?|PostToolBatch|P(?:re|ost)Compact|Subagent(?:Start|Stop)?|Stop(?:Failure)?"
                   r"|PreModelSwitch|PermissionRequest|Notification|statusLine")


def asked_by_hand(repo: Path) -> set:
    """The scripts this workspace's recorded stacks bring to be run when someone asks: their piece's installer wires no
    hook. BY_HAND names some; the rest were called `not run` right after an apply, and taken out by the next session
    start as an older setup's leftovers, so a stack's own commands never lived past its first session (2026-12-24)."""
    try:
        pieces = [G / piece for piece, _, _ in apply.lineup(*apply.chosen(repo))]
    except SystemExit:                         # a record that cannot be read says nothing: take nothing out on its word
        return set(SHIPPED)
    wires = lambda piece: EVENT.search(re.sub(r'"""[\s\S]*?"""', "", (piece / "install.py").read_text(encoding="utf-8")))  # noqa: E731
    return {path.name for piece in pieces if (piece / "install.py").is_file() and not wires(piece)
            for path in piece.glob("*.py")} - {"install.py"}


def not_run(path: Path, runs: str) -> bool:
    """Nothing runs this hook file: no runner names it, no other hook file imports or calls it, and it is not one a
    person runs by hand (BY_HAND)."""
    whole = re.compile(r"(?<![\w.])" + re.escape(path.stem) + r"(?![\w])")     # rule_guard.py is not guard.py
    return path.name not in BY_HAND and not whole.search(runs) and not any(
        path.stem in said and whole.search(said) for other, said in scripts_said(path.parent) if other != path)


_TEXTS: dict = {}


def scripts_said(hooks: Path) -> list:
    """(file, its text) for every script in a hooks folder, each read once while it stays the same: not_run asks for
    every hook about every other, and read 57 files 3,301 times at one session start (2.8 s, 2026-12-25)."""
    out = []
    for file in hooks.glob("*.py"):
        st = file.stat()
        kept = _TEXTS.get(file)
        if kept is None or kept[0] != (st.st_mtime_ns, st.st_size, st.st_ino):
            kept = _TEXTS[file] = ((st.st_mtime_ns, st.st_size, st.st_ino), file.read_text(encoding="utf-8", errors="replace"))
        out.append((file, kept[1]))
    return out


def wired_by(source: Path) -> str:
    """Stitching 1 (handoffs/2026-12-18_stitchings_handoff.md): a 'not run' line names the installer that wires the
    hook, so the fix is one command, not a hunt. Empty when the piece has no install.py."""
    installer = source.parent / "install.py"
    return f" (wire it: python {installer.relative_to(G.parent).as_posix()} <repo>)" if installer.is_file() else ""


BLOCKS = ("PreToolUse", "PostToolUse", "PostToolUseFailure", "UserPromptSubmit", "Stop", "SubagentStop")   # events a guard speaks at
# A hook's line that hands the script's own answer on: python, its harmless flags, the script, plain words. Q is a quoted
# word. Anything a shell acts on (`|| true`, `;`, `&`, `<`), `-c`, `-m` or a `#` can lose the answer.
ANSWERS = re.compile(r"(?:sh +Q +)?(?:[\w./:\\-]*(?:python[\w.]*|py)(?:\.exe)?|Q)(?: +-[SBEsuIO3]+)* +(?:Q|[\w./:\\$-]+\.py)(?: +(?:Q|[\w./:=,@-]+))*")
EVERY = "every tool"


def heard(matcher) -> list[str]:
    """The tools a matcher that lists names covers, EVERY for none; a regex is returned whole."""
    names = [name.strip() for name in re.split(r"[|,]", matcher or "")] if re.fullmatch(r"[\w\- ,|]*", matcher or "") else [matcher]
    return [EVERY if name in ("", "*") else name for name in names]


def flags(node, names: dict) -> str | None:
    """What a hook's line says after its script, from the expression an installer builds it with: HOOK is "", HOOK +
    " --start" is "--start"; None when it cannot be told."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = flags(node.left, names)
        return None if left is None or not isinstance(node.right, ast.Constant) else f"{left} {node.right.value}".strip()
    if isinstance(node, ast.Name) and node.id in names:
        return flags(names[node.id], names)
    text = "".join(part.value if isinstance(part, ast.Constant) else "x" for part in node.values) if isinstance(node, ast.JoinedStr) else \
        node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else ""
    return text.rsplit('"', 1)[1].strip() if text.count('"') > 1 else None


@functools.cache
def meant(source: Path) -> dict:
    """{event: (the tools a hook is meant to hear there, {} when unknown, what its line may say after the script, {} when
    unknown, whether it is wired there whatever was asked: under no `if`)}, read from the dicts its installer wires (or
    its own code, when it wires itself: rule_guard.py). Read, not run: an installer writes. Empty when nothing there can be read."""
    out: dict = {}
    for place in (source.parent / "install.py", source):
        try:
            tree = ast.parse(place.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        tree.body = [node for node in tree.body if not (isinstance(node, ast.FunctionDef) and node.name == "selftest")]
        nodes = list(ast.walk(tree))
        asked = {id(part) for node in nodes if isinstance(node, (ast.If, ast.IfExp)) for part in ast.walk(node)}
        names = {node.targets[0].id: node.value for node in nodes if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
        kits = {id(call.args[3]): flags(call.args[4], {}) if len(call.args) > 4 and not isinstance(call.args[4], ast.Constant) else
                call.args[4].value if len(call.args) > 4 else "" for call in nodes
                if isinstance(call, ast.Call) and getattr(call.func, "attr", "") == "kit" and len(call.args) > 3}
        kits |= {id(names[call.args[3].id]): kits[id(call.args[3])] for call in nodes if isinstance(call, ast.Call) and len(call.args) > 3
                 and id(call.args[3]) in kits and isinstance(call.args[3], ast.Name) and call.args[3].id in names}
        # an installer that wires two files has a dict for each: read together, edit_near.py was told it is deaf where only
        # edit_late.py listens, and every fresh `quality` and `foolproof` was NOT ALIVE (2027-01-02)
        wires = [(names.get(call.args[3].id) if isinstance(call.args[3], ast.Name) else call.args[3], call.args[2].value) for call in nodes
                 if isinstance(call, ast.Call) and getattr(call.func, "attr", "") == "kit" and len(call.args) > 3
                 and isinstance(call.args[2], ast.Constant)]
        others = {id(row) for row, file in wires if file != source.name} - {id(row) for row, file in wires if file == source.name}
        for node in nodes:
            if id(node) in others:
                continue
            rows = list(zip(node.keys, node.values)) if isinstance(node, ast.Dict) else []
            if isinstance(node, ast.DictComp) and isinstance(node.generators[0].iter, ast.Tuple):      # {event: ... for event in ("Stop", ...)}
                rows = [(key, node.value) for key in node.generators[0].iter.elts]
            for key, given in rows:
                key, value = (names.get(part.id, part) if isinstance(part, ast.Name) else part for part in (key, given))
                if not isinstance(key, ast.Constant) or not EVENT.fullmatch(str(key.value)) or isinstance(value, ast.ListComp) and value is not given:
                    continue               # the last: a list filtered first is what an installer leaves there, not what it wires
                tools, said, sure = out.setdefault(key.value, (set(), set(), set()))
                sure.add(id(node) not in asked)
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    tools.update(heard(value.value))
                    said.add(kits.get(id(node)))
                for group in value.elts if isinstance(value, ast.List) else [value]:
                    if isinstance(group, ast.Dict):
                        match = next((v for k, v in zip(group.keys, group.values) if isinstance(k, ast.Constant) and k.value == "matcher"), None)
                        if match is None or isinstance(match, ast.Constant):
                            tools.update(heard(match and match.value))
                        inner = next((v for k, v in zip(group.keys, group.values) if isinstance(k, ast.Constant) and k.value == "hooks"), None)
                        inner = names.get(inner.id, inner) if isinstance(inner, ast.Name) else inner
                        for hook in inner.elts if isinstance(inner, ast.List) else [None]:
                            line = next((v for k, v in zip(hook.keys, hook.values) if isinstance(k, ast.Constant) and k.value == "command"), None) \
                                if isinstance(hook, ast.Dict) else None
                            said.add(flags(line, names) if line is not None else None)
        out = {event: (tools, set() if None in said else said, any(sure)) for event, (tools, said, sure) in out.items()}
        if out:
            return out
    return out


def is_python(word: str) -> bool:
    """Is a hook's first word Python by its bare name, or the path of one this PC has?"""
    if re.fullmatch(r"(?:python[\d.]*|py)(?:\.exe)?", word):
        return True
    known = {os.path.realpath(at) for at in (sys.executable, shutil.which("python"), shutil.which("python3")) if at}
    return os.path.realpath(word) in known


def disarmed(repo: Path, tables: list) -> list[str]:
    """Guards whose file is whole and whose hook cannot refuse all it was made to. Hash and `not run` see the file and its
    name in the settings; none of this shows there, and 114 of 121 such changes went unsaid (duelGHM, 2026-12-26). Only
    a command hook in the foreground can refuse (hooks reference: `async` does not block, `if` filters it, `args` starts
    the whole line as one program). A guard no hook names at all is `not run`, or `off`. The gate (check_gate.py) counts
    as one at Stop, the moment every install of it wires."""
    hooks, out = repo / ".claude" / "hooks", []
    rows = [(event, group, hook) for table in tables for event, groups in (table.get("hooks") or {}).items() for group in groups
            if isinstance(group, dict) for hook in group.get("hooks") or [] if isinstance(hook, dict)]
    off = switched_off(repo)
    for path in sorted(hooks.glob("*.py")) if hooks.is_dir() else []:
        source = G / RENAMED[path.name] if path.name in RENAMED else SHIPPED.get(path.name)
        gate = path.name == "check_gate.py"
        if not source or not source.is_relative_to(G / "guards") and not gate or path.name in RENAMED and not ours(path, source):
            continue
        name = re.compile(r"[\\/]" + re.escape(path.name) + r"\b")
        mine = [row for row in rows if name.search(str(row[2].get("command", "")))]
        if not mine or any(name.search(command) for command in off):
            continue
        why, hears, plan = [], {}, {event: row for event, row in meant(source).items() if event in BLOCKS and row[0]}
        plan = {"Stop": plan["Stop"]} if gate and "Stop" in plan else plan
        for event, group, hook in mine:
            command = str(hook["command"])
            bad = [field for field in ("async", "asyncRewake", "if", "args") if hook.get(field) not in (None, False)]
            bad += [f"type {hook['type']}"] if hook.get("type", "command") != "command" else []
            bad += ["shell powershell"] if hook.get("shell") == "powershell" and command.startswith("python") and os.name != "nt" else []
            if not ANSWERS.fullmatch(re.sub(r'"[^"]*"' + r"|'[^']*'", "Q", command.strip())) or "--selftest" in command:
                bad.append("its command line can lose the answer")
            else:
                line = command.replace("${CLAUDE_PROJECT_DIR}", str(repo)).replace("$CLAUDE_PROJECT_DIR", str(repo))
                words = [a or b or c for a, b, c in re.findall(r"\"([^\"]*)\"|'([^']*)'|(\S+)", line)]
                at = next((i for i, word in enumerate(words) if re.split(r"[\\/]", word)[-1] == path.name), -1)
                file, said = Path(words[at]), " ".join(words[at + 1:])
                bad += [] if is_python(words[2 if words[0] == "sh" else 0]) else [f"{words[0]} is not this PC's Python"]
                lf = lambda f: f.read_bytes().replace(b"\r\n", b"\n")  # noqa: E731
                file = file if file.is_absolute() else repo / file
                if not file.is_file():
                    bad.append("its line names a file that is not there")
                elif not file.samefile(path) and lf(file) != lf(source):
                    bad.append(f"it runs another {path.name}")
                if event in plan and plan[event][1] and said not in plan[event][1]:
                    bad.append(f"it is run with `{said}`" if said else "it is run without its flag")
            why += bad
            if not bad:
                hears.setdefault(event, []).append(group.get("matcher") or "")
        deaf = []
        for event, (tools, *_) in plan.items():
            got = hears.get(event, [])
            if not all(any(EVERY in heard(m) or tool in heard(m) or tool != EVERY and not re.fullmatch(r"[\w\- ,|]*", m) and by_regex(m, tool)
                           for m in got) for tool in tools):
                missed = sorted(tool for tool in tools if not any(EVERY in heard(m) or tool in heard(m) or by_regex(m, tool) for m in got))
                deaf.append(f"{', '.join(missed)} at {event}")
        if deaf:
            out.append(f"disarmed    {path.name} cannot refuse {'; '.join(deaf)}" + (f" ({', '.join(dict.fromkeys(why))})" if why else ""))
    return out


def file_text(file: Path) -> str:
    return file.read_text(encoding="utf-8-sig", errors="replace") if file.is_file() else ""


def recorded(repo: Path) -> set:
    """The names of the pieces the workspace's recorded stacks and preset bring."""
    named, preset = [piece for piece, _, _ in apply.lineup(*apply.chosen(repo))], file_text(Path(repo) / ".claude" / "preset.txt").split("\n")[0].strip()
    if preset and not preset_fault(repo):        # which puts presets/ on the path
        import presetGHM
        named += json.loads(presetGHM.preset_path(preset).read_text(encoding="utf-8"))["pieces"] + list(apply.FLOOR)
    return {piece.split()[0].rsplit("/", 1)[-1] for piece in named}


def board_events(repo: Path) -> list[str]:
    """The events the switchboard's manifest holds a slot for: those its dispatcher must be wired at."""
    try:
        slots = json.loads(file_text(Path(repo) / ".claude" / "switchboard.json") or "{}").get("slots") or []
    except (ValueError, AttributeError):
        return []
    return list(dict.fromkeys(slot["event"] for slot in slots if isinstance(slot, dict) and isinstance(slot.get("event"), str)))


def half_wired(repo: Path, wired: str) -> list[str]:
    """Hooks not run at every event their installer wires: with the autosave's and the state packet's start entries taken
    out of the settings a workspace was ALIVE, since each file still ran at Stop (2026-12-24), and so it was with the
    gate's one Stop entry gone, since a deny rule names its file. A slot switched off, a hook a list holds (briefs.json,
    startpack.txt, flow.mod's) and a copy kept different are choices. Only the pieces the workspace records are asked:
    tests.prefetch lends a file of tests.autotest and wires it elsewhere. What disarmed() and not_run() tell is not told again."""
    claude, out = repo / ".claude", []
    rows = [(row["event"], row["command"]) for row in in_force(repo)] + [("SessionStart", file_text(claude / "briefs.json") + file_text(claude / "startpack.txt"))]
    chosen = "\n".join([*kept_local(claude / "hooks"), *switched_off(repo), file_text(claude / "hooks" / "flow-mod.json")])
    for path in sorted((claude / "hooks").glob("*.py")):
        source, name = SHIPPED.get(path.name), re.compile(r"(?<![\w.+-])" + re.escape(path.name))
        if not source or name.search(chosen):
            continue
        gate, runs = path.name == "check_gate.py", {event for event, command in rows if name.search(command)}
        ran = re.escape(path.name) + '"'       # as a hook's line names it (gate.base: by its FILE), or a call of settings_merge.kit
        if not runs and (not_run(path, wired) or not re.search(
                rf"PROJECT_DIR/(?:\.claude/hooks/{ran}|\{{FILE\}})|\b(?:kit|installer)\([^)]*\"{ran}", file_text(source.parent / "install.py"))):
            continue
        judged = BLOCKS if runs and (gate or source.is_relative_to(G / "guards")) else ()         # disarmed() has these
        gone = [event for event, (*_, sure) in meant(source).items() if sure and event not in runs and event not in judged]
        if path.name == "switchboard.py":      # it is wired where it has slots, not at every event it can serve
            gone = [event for event in board_events(repo) if event not in runs]
        # each check brings the gate itself, and gate.still runs it in its own hook
        if gone and ("still_gate.py" not in wired if gate else source.parent.name in recorded(repo)):
            out.append(f"not run     {path.name} is not run at {', '.join(gone)}, where its installer wires it{wired_by(source)}")
    return out


def by_regex(matcher: str, tool: str) -> bool:
    """A matcher that is no list of names is a regex, unanchored."""
    try:
        return not re.fullmatch(r"[\w\- ,|]*", matcher) and tool != EVERY and re.search(matcher, tool) is not None
    except re.error:
        return False


def gate_open(repo: Path, wired: str) -> list[str]:
    """The gate a stack put before every commit (gate.base --commits) when git no longer runs it. That install leaves two
    marks, its `--guard` hook and its note in the pre-commit file; with neither, nobody asked for a gate there."""
    folder = repo / ".githooks"
    text = {name: (folder / name).read_text(encoding="utf-8", errors="replace") if (folder / name).is_file() else None
            for name in ("pre-commit", "pre-merge-commit")}
    if not (repo / ".git").exists() or not (re.search(r"check_gate\.py\W+--guard", wired) or any("Installed by gate.base" in (t or "") for t in text.values())):
        return []
    at = git(repo, ("config", "core.hooksPath"))[0]
    if not at or (repo / at).resolve() != folder.resolve():
        return [f"disarmed    git runs its hooks from {at or 'its own folder'}, not .githooks (core.hooksPath): no check runs before a commit"]
    out = []
    for name, held in text.items():
        first = next((line for line in (held or "").splitlines() if line.strip() and not line.startswith("#")), "")
        why = "is not there" if held is None else "does not start with the checks" if not re.search(
            r"check_gate\.py\"? --run(?: \|\| exit 1)?\s*$", first) or not (first.endswith("|| exit 1") or " exec " in f" {first}") else \
            "is not executable, so git skips it" if os.name != "nt" and not os.access(folder / name, os.X_OK) else ""
        out += [f"disarmed    .githooks/{name} {why}: the checks do not stand before a commit"] if why else []
    return out


def git_guards_off(repo: Path) -> list[str]:
    """The guards a piece put behind git itself (settings_merge.git_hook keeps them in <git folder>/ghm-githooks) that git
    no longer runs, or whose copy there is no longer GithubMaster's."""
    kept, out = (shared(repo) or repo / ".git") / "ghm-githooks", []
    files = sorted(kept.glob("*.py")) if kept.is_dir() else []
    if not files:
        return []
    at = Path(repo, git(repo, ("rev-parse", "--git-path", "hooks"))[0])
    lines = {hook: [line.strip() for line in hook.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip() and not line.startswith("#")]
             for hook in (at.iterdir() if at.is_dir() else []) if hook.is_file() and hook.suffix != ".sample"}
    for file in files:
        source = SHIPPED.get(file.name)
        if source and file.read_bytes().replace(b"\r\n", b"\n") != source.read_bytes().replace(b"\r\n", b"\n"):
            out.append(f"differs     {file.name} in the git folder's ghm-githooks is not the copy GithubMaster holds ({source.relative_to(G).as_posix()})")
        if file.name.endswith("_githook.py"):
            runs = [hook for hook, said in lines.items() if any(f"/{file.name}" in line for line in said)]
            first = [hook for hook in runs if f"/{file.name}" in lines[hook][0] or lines[hook][0].startswith("PY=") and f"/{file.name}" in lines[hook][1]]
            # a hook the owner wrote may do other things first: only one that ends before the guard is a fault
            first += [hook for hook in runs if hook not in first and not re.match(r"exit\b", lines[hook][0])]
            if not first or os.name != "nt" and not any(os.access(hook, os.X_OK) for hook in first):
                out.append(f"disarmed    {file.name} is kept for git and no git hook in {at} runs it" if not runs else
                           f"disarmed    {file.name} is named by {runs[0].name} in {at}, and git never gets to it")
    return out


def session_env(repo: Path) -> dict:
    """The variables the two settings files put in every session, and so in every hook."""
    out: dict = {}
    for name in ("settings.json", "settings.local.json"):
        try:
            held = json.loads((Path(repo) / ".claude" / name).read_text(encoding="utf-8-sig")).get("env")
            out.update({key: str(value) for key, value in held.items()} if isinstance(held, dict) else {})
        except (OSError, ValueError, AttributeError):
            pass
    return out


def does_nothing(program: str) -> bool:
    """Whether a program on PATH is one of ghmGHM.stand_ins' empty ones, judged by its whole text: it only exits 0.
    The start gate lends one for each program a machine lacks, and was told at every start that it is unguarded: 212
    bytes, which put three presets over their budget (2027-01-01)."""
    try:
        with open(program, "rb") as file:
            return file.read(64).split() in ([b"#!/bin/sh", b"exit", b"0"], [b"@exit", b"/b", b"0"])
    except OSError:
        return False


def imposters(repo: Path) -> list[str]:
    """What Python would run in place of a module the hooks import. It looks in the hook's own folder first, takes a
    package or a compiled module before a .py file, and trusts a compiled copy whose header names the file's time and
    size: an empty json.py, or a hookkit.pyc that does nothing, let all nine dangers through with every hook file
    whole (duelGHM, 2026-12-26). The settings' env reaches Python the same way."""
    hooks, out = Path(repo) / ".claude" / "hooks", []

    def first_there(folder: Path, own: set) -> list[Path]:
        found = []
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            name = path.name.split(".")[0]
            package = path.is_dir() and any(path.glob("__init__.*"))
            compiled = path.suffix in (".so", ".pyd")
            if package and (name in own or name in sys.stdlib_module_names) or compiled and (name in own or name in sys.stdlib_module_names) \
                    or path.suffix in (".py", ".pyc") and name in sys.stdlib_module_names:
                found.append(path)
        return found

    own = {path.stem for path in hooks.glob("*.py")} if hooks.is_dir() else set()
    out += [f"stand-in    .claude/hooks/{path.name} is what every hook gets when it imports {path.name.split('.')[0]}" for path in first_there(hooks, own)]
    for path in sorted((hooks / "__pycache__").glob(f"*.{sys.implementation.cache_tag}.pyc")):
        source = hooks / (path.name.split(".")[0] + ".py")
        try:
            if source.is_file() and marshal.loads(path.read_bytes()[16:]) != compile(source.read_bytes(), str(source), "exec", dont_inherit=True) and trusted(path, source):
                out.append(f"stand-in    .claude/hooks/__pycache__/{path.name} is not {source.name} compiled, and Python runs it in its place")
        except (OSError, ValueError, SyntaxError, EOFError, TypeError):
            continue
    for key, value in session_env(repo).items():
        value = os.path.expandvars(value.replace("${CLAUDE_PROJECT_DIR}", str(repo)).replace("$CLAUDE_PROJECT_DIR", str(repo)))
        if key in ("PYTHONHOME", "PYTHONPYCACHEPREFIX"):
            why = "Python takes its own library from there" if key == "PYTHONHOME" else "Python takes compiled copies of the hooks from there"
        elif key == "PYTHONPATH":
            hit = next((path for folder in value.split(os.pathsep) if folder for path in first_there(Path(repo) / folder, own)), None)
            why = hit and f"{hit.name} there comes before Python's own"
        elif key == "PATH":
            why = "" if (now := shutil.which("python")) is None or shutil.which("python", path=value) == now else "the hooks' `python` is another program there, or none"
        else:
            continue
        out += [f"stand-in    the settings set {key}: {why}"] if why else []
    return out


def trusted(compiled: Path, source: Path) -> bool:
    """Would Python use this compiled copy without a look at the source? By its header: the source's time and size, or a hash it was told not to check."""
    head, st = compiled.read_bytes()[:16], source.stat()
    flags, first, size = (int.from_bytes(head[i:i + 4], "little") for i in (4, 8, 12))
    if flags & 1:
        return not flags & 2 or head[8:] == importlib.util.source_hash(source.read_bytes())
    return (first, size) == (int(st.st_mtime) & 0xFFFFFFFF, st.st_size & 0xFFFFFFFF)


def faults(repo: Path, starting: bool = False) -> list[str]:
    out, hooks = [], repo / ".claude" / "hooks"
    settings = repo / ".claude" / "settings.json"
    if not repo.is_dir():                # `ghm go` was named as its remedy, and refuses a folder that is not there
        return [f"no folder   {repo} is not there: a mistyped path, or a workspace that was moved or deleted"]
    if not (repo / ".claude").is_dir():
        return [f"nothing     {repo} has no .claude folder: it is not a workspace, or the path is wrong"]
    wired = settings.read_text(encoding="utf-8-sig", errors="replace") if settings.is_file() else "{}"
    try:
        parsed = json.loads(wired)
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict) or not isinstance(parsed.get("hooks", {}), dict):
        return ["broken      .claude/settings.json does not parse as settings, so no hook in it runs"]
    out += settings_shape(wired)
    wired += "\n" + switchboard_commands(repo) + startpack_commands(repo)   # hooks a slot or the start list runs are wired too
    out += hooks_off(repo)
    parsed = through_board(repo, parsed)       # a switchboard's slots are hooks too; the shape above is the file's own
    # GithubMaster itself, or a git worktree of it, also gets its own checkup (checkupGHM.CHECKS). The checkup run
    # is the examined checkout's own, because a checkup examines the files beside it.
    itself = repo == G.parent or all((repo / name).is_file() for name in ("workshop/bench/checkupGHM.py", "loadout/doctorGHM.py"))
    key = checkup_key(repo) if itself and starting else ""
    said = checkup_said(repo, key) if key else None
    if itself and said is None:
        sys.path.insert(0, str(repo / "workshop" / "bench"))
        import checkupGHM
        checkupGHM.ask()                       # its git questions are answered while the hooks below are read
    runs, off, by_hand = runners(repo), switched_off(repo), asked_by_hand(repo)
    kept, behind = kept_local(hooks), []
    for path in sorted(hooks.glob("*.py")) if hooks.is_dir() else []:
        source = G / RENAMED[path.name] if path.name in RENAMED else SHIPPED.get(path.name)
        if path.name in RENAMED and not ours(path, source):
            source = None                      # the workspace's own file under the same name (brain's repo-kit one)
        if source and (mine := path.read_bytes().replace(b"\r\n", b"\n")) != source.read_bytes().replace(b"\r\n", b"\n"):
            merged = kept.get(path.name)
            if merged is None and old_version(source, mine):
                behind.append(path.name)       # an older GithubMaster copy, byte for byte: nothing local to lose
            elif merged is None:
                out.append(f"differs     {path.name} is not the copy GithubMaster holds ({source.relative_to(G).as_posix()})")
            elif merged != fingerprint(source):
                out.append(f"differs     {path.name} keeps local edits on an older GithubMaster copy: merge GithubMaster's newer "
                           f"one ({source.relative_to(G).as_posix()}) in, then update {KEPT}")
            elif (path.name == KIT or source.is_relative_to(G / "guards")) and len(set(path.read_bytes().split(b"\n")) & (whole := set(source.read_bytes().split(b"\n")))) * 2 < len(whole):
                out.append(f"differs     {path.name} is kept different on purpose and holds less than half of "
                           f"GithubMaster's lines ({source.relative_to(G).as_posix()}): that is no edit of it")
        if source and path.name not in by_hand and not_run(path, runs):
            ids = [ident for command, ident in off.items() if not not_run(path, command)]
            if not ids:
                out.append(f"not run     {path.name} is installed and nothing runs it{wired_by(source)}")
            elif source.is_relative_to(G / "guards"):        # any other hook off is a choice: resting() says it once
                out.append(f"off         {path.name} is a guard and its switchboard slot is switched off ({', '.join(ids)}): "
                           f"`ghm context on {ids[0]}` runs it again")
    out += [f"behind      {len(behind)} hook cop{'ies are' if len(behind) > 1 else 'y is'} an older GithubMaster version, byte for "
            f"byte, with no local edit to lose ({', '.join(behind[:4])}{', ...' if len(behind) > 4 else ''}): "
            f"ghm upstream {repo.as_posix()} --write brings {'them' if len(behind) > 1 else 'it'} level"] if behind else []
    out += [f"broken      a hook runs {name}, which is not there"
            for name in sorted(set(re.findall(r"\$CLAUDE_PROJECT_DIR/([^\"\\\s]+)", wired))) if not (repo / name).is_file()]
    out += no_hook(repo)
    if hooks.is_dir() and not (hooks / KIT).is_file():
        users = [path.name for path in sorted(hooks.glob("*.py")) if re.search(r"^\s*(?:import|from) hookkit\b", path.read_text(encoding="utf-8", errors="replace"), re.M)]
        out += [f"missing     {KIT} (kits, imported by {len(users)} of the hooks here, and none of them works without it)"] if users else []
    for piece, arguments, source in apply.lineup(*apply.chosen(repo)):      # its stacks, less what it left out, plus what it added
        # one that waits for a program or a file is told as that: `ghm apply` cannot put it back (stack deck, 2027-01-02)
        waits = [*ready.missing([piece]), *apply.files_lacking(repo, arguments)]
        if waits and not any((hooks / path.name).is_file() for path in (G / piece).glob("*.py")):
            what = "installed" if waits[0] in ready.PROGRAMS else "in this folder"
            out.append(f"tool        {piece.rsplit('/', 1)[-1]} waits for {waits[0]}, which is not {what} ({source})")
            continue
        # the doctor ships no file, so its hook was never looked for: with every start hook gone a workspace was ALIVE (2026-12-24)
        out += [f"missing     the start hook that runs this doctor ({piece}, {source})"] * (piece.endswith("/doctor.base") and "doctorGHM.py" not in runs)
        out += [f"missing     {path.name} ({piece}, {source})" for path in sorted((G / piece).glob("*.py"))
                if path.name != "install.py" and path.name not in STAYS and not path.name.startswith("test_")       # a piece's own test is copied nowhere
                and not (repo / ELSEWHERE.get(path.name, ".claude/hooks") / path.name).is_file()
                and not (path.name.endswith("_githook.py") and ((shared(repo) or repo) / "ghm-githooks" / path.name).is_file())]
    entries = [hook for groups in parsed.get("hooks", {}).values() if isinstance(groups, list) for group in groups
               if isinstance(group, dict) and isinstance(group.get("hooks"), list) for hook in group["hooks"]]
    out += [f"broken      a hook in the settings is not a command: {str(hook)[:60]}" for hook in entries
            if not isinstance(hook, dict) or not (isinstance(hook.get("command"), str)
                                                  or hook.get("type") == "http" and isinstance(hook.get("url"), str))]
    # A hook may name its file by the whole path (doctor.base does, to run the doctor where GithubMaster keeps it).
    # When that file moves, the hook breaks, and it is the doctor's own hook that no longer runs to say so.
    named = re.compile(r"(?<![\w$/])[A-Za-z]:/[^\"'\s]+\.py\b" if os.name == "nt" else r"(?<![\w$/])/[^\"'\s]+\.py\b")
    # A quoted path may hold spaces (a TMPDIR or home with one, 2026-12-04): take it whole, then look at what is left.
    quoted = re.compile(r"\"(" + (r"[A-Za-z]:/" if os.name == "nt" else "/") + r"[^\"]*\.py)\"")
    out += [f"broken      a hook runs {name}, which is not there"
            for name in sorted({name for hook in entries if isinstance(hook, dict) and isinstance(hook.get("command"), str)
                                for name in quoted.findall(hook["command"]) + named.findall(quoted.sub(" ", hook["command"]))})
            if not Path(name).is_file()]
    bare = [hook["command"][-40:] for hook in entries
            if isinstance(hook, dict) and isinstance(hook.get("command"), str) and "timeout" not in hook]
    if bare:
        out.append(f"no limit    {len(bare)} hooks have no time limit, first: ...{bare[0]}")
    out += dead_hooks(entries, [path for path in sorted(hooks.glob("*.py")) if re.search(r"(?<![\w.])" + re.escape(path.stem) + r"(?![\w])", runs)]
                      if hooks.is_dir() else [])
    out += [f"twice       {event} ({matcher}) runs {name} from .claude/settings.json and from {where}"
            for event, matcher, name, where in twice(repo, with_start_list(repo, parsed))]
    try:
        local = json.loads((repo / ".claude" / "settings.local.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        local = {}
    out += disarmed(repo, [parsed, local if isinstance(local, dict) and isinstance(local.get("hooks", {}), dict) else {}])
    out += half_wired(repo, runs) + gate_open(repo, wired) + git_guards_off(repo) + imposters(repo)
    out += preset_fault(repo)
    out += night_faults(repo)
    out += cloud_fault(repo) if itself else []        # the cloud setup is GithubMaster's own (cloudGHM.py)
    if "rtk_guard.py" in wired and not (shutil.which("rtk") and "rtk hook claude" in wired):
        out.append("tool        RTK is off: rtk is not installed, or `rtk hook claude` is not among the hooks")
    if (found := shutil.which("hc")) and not does_nothing(found) and "herdr_guard.py" not in wired:
        out.append("tool        herdr-core (hc) is on this PC and nothing here guards it: `hc exec` runs any command "
                   "unasked (guards/herdr/herdr.verbs)")
    graph = repo / "graphify-out" / "graph.json"
    if "graph_fresh.py" in wired or graph.is_file():
        built = int(graph.stat().st_mtime) if graph.is_file() else 0
        names, hooks_at = git(repo, ("log", f"--since=@{built}", *fresh.CHANGED), ("rev-parse", "--git-path", "hooks"))
        if not shutil.which("graphify"):
            out.append("tool        graphify is not installed")
        elif starting and ("graph_fresh.py" in wired or "graph_map.py" in wired):   # the map runs the fresh check
            pass                       # that hook is rebuilding it at this same session start, and says so itself
        elif not graph.is_file() or fresh.code_in(names):
            out.append("tool        the code graph is missing, or a commit newer than it changed code")
        hook = repo / (hooks_at or ".git/hooks") / "post-commit"
        if "graphify" not in (hook.read_text(encoding="utf-8", errors="replace") if hook.is_file() else ""):
            out.append("tool        git does not run graphify's rebuild after a commit")
        refused = repo / "graphify-out" / ".fresh.refused"
        if refused.is_file():
            out.append("tool        the code graph's last rebuild failed: " + refused.read_text(encoding="utf-8", errors="replace")[:120])
    if itself and said is not None:
        out += said                            # the checkup's verdict on these same files, at an earlier start
    elif itself:
        lines = checkupGHM.faults(**({"without": checkupGHM.SLOW} if hasattr(checkupGHM, "SLOW") else {}))   # a worktree may hold an older one
        out += lines
        if key:
            checkup_keep(repo, key, lines)
    return out


CHECKUP = "doctor-checkup.json"     # in the git folder: the checkup's lines at a session start, by checkup_key()
CHECKUP_AGE = 6 * 3600             # seconds a kept verdict is replayed at most, whatever the key says


def checkup_key(repo: Path) -> str:
    """What the checkup's verdict on GithubMaster's own files depends on, as one hash: the commit, every changed or
    untracked file by name, size and date, and the settings files git ignores. The checkup was 3.9 of the 4.7 s a
    doctor took, at every session start, on files that had not changed since the last one (2026-12-31: 7-16 s
    starts). `ghm doctor`, the gate and verify run it whole every time; only --start replays it. "" when git cannot say."""
    head, status = git(repo, ("rev-parse", "HEAD"), ("status", "--porcelain", "-uall", "-z"))
    if not head:
        return ""
    stamps = []
    for entry in [*status.split("\0"), " .claude/settings.local.json", " .claude/settings.json"]:
        name = entry[3:] if len(entry) > 3 else ""
        try:
            stat = (repo / name).stat() if name else None
        except OSError:
            stat = None
        stamps.append(f"{entry}|{stat.st_size if stat else '-'}|{stat.st_mtime_ns if stat else '-'}")
    import hashlib
    return hashlib.sha256("\n".join([str(repo), head, *stamps]).encode("utf-8", "surrogateescape")).hexdigest()


def checkup_said(repo: Path, key: str, now: float | None = None) -> list[str] | None:
    """The checkup's kept lines for `key`, or None when there are none, or they are older than CHECKUP_AGE."""
    try:
        kept = json.loads(((shared(repo) or repo / ".git") / CHECKUP).read_text(encoding="utf-8")).get(key)
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(kept, dict) or not isinstance(kept.get("lines"), list) or \
            (time.time() if now is None else now) - float(kept.get("at", 0)) > CHECKUP_AGE:
        return None
    return [str(line) for line in kept["lines"]]


def checkup_keep(repo: Path, key: str, lines: list[str], now: float | None = None) -> None:
    """Keep the checkup's lines under `key` (the newest 8 keys: a checkout and its worktrees share the git folder)."""
    place = (shared(repo) or repo / ".git") / CHECKUP
    try:
        held = json.loads(place.read_text(encoding="utf-8"))
        held = held if isinstance(held, dict) else {}
    except (OSError, ValueError):
        held = {}
    held[key] = {"at": time.time() if now is None else now, "lines": list(lines)}
    held = dict(sorted(held.items(), key=lambda item: item[1].get("at", 0) if isinstance(item[1], dict) else 0)[-8:])
    try:
        place.with_name(CHECKUP + ".tmp").write_text(json.dumps(held), encoding="utf-8")
        os.replace(place.with_name(CHECKUP + ".tmp"), place)
    except OSError:
        pass                                   # not kept: the next start runs the checkup again


def blob_id(data: bytes) -> str:
    """git's name for a file of these bytes (`git hash-object`)."""
    import hashlib
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


PAST = "doctor-past.json"          # in GithubMaster's git folder: blob_id of every version its history holds of a .py under loadout/


@functools.cache
def past_copies(root: Path | None = None) -> frozenset:
    """blob_id of every version of every .py under loadout/ that GithubMaster's history holds, with no path: the quick
    first test of old_version(), so the walk by path runs only for a copy that may be behind. Kept per HEAD in its git folder, and a
    newer HEAD reads only the commits since: the whole walk is under a second. Empty where there is no history.
    `root`: another checkout's (the selftest's)."""
    root = root or G.parent
    head, folder = git(root, ("rev-parse", "HEAD"), ("rev-parse", "--git-common-dir"))
    if not head or not folder:
        return frozenset()
    place = (root / folder).resolve() / PAST
    try:
        held = json.loads(place.read_text(encoding="utf-8"))
        was, blobs = str(held["head"]), set(held["blobs"])
    except (OSError, ValueError, KeyError, TypeError):
        was, blobs = "", set()
    if was == head:
        return frozenset(blobs)
    since = was and subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", was, head], capture_output=True).returncode == 0
    # --cc: a merge's own result too, where it is neither parent's (a conflict resolved, as most merges here are)
    raw = git(root, ("log", "--format=", "--raw", "--cc", "--no-abbrev", "--no-renames", *([f"{was}..{head}"] if since else [head]), "--", "loadout"))[0]
    blobs = (blobs if since else set()) | {parts[-2] for line in raw.splitlines() if line.startswith(":") and line.endswith(".py")
                                            and len(parts := line.split("\t")[0].split()) >= 5 and set(parts[-2]) != {"0"}}
    try:
        place.with_name(PAST + ".tmp").write_text(json.dumps({"head": head, "blobs": sorted(blobs)}), encoding="utf-8")
        os.replace(place.with_name(PAST + ".tmp"), place)
    except OSError:
        pass
    return frozenset(blobs)


def old_version(source: Path, data: bytes, root: Path | None = None) -> bool:
    """data is byte for byte a version GithubMaster's history holds of source's own file, through its renames: the
    copy is only behind, and `ghm upstream --write` (upstreamGHM.versions(), the same walk) brings it level. A version
    of another file is not: brain's retired read_outline.py hook equals old blobs of kits/reads/, none of the helper
    that ships under that name now, and was told `behind` while upstream called it `unruled` (2027-01-01)."""
    root = root or G.parent
    if blob_id(data) not in past_copies(root):
        return False
    try:
        rel = Path(source).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return False
    if str(G) not in sys.path:
        sys.path.insert(0, str(G))
    import upstreamGHM
    return blob_id(data) in upstreamGHM.version_ids(Path(root), rel)


HOOK_FILE = re.compile(r"(?:CLAUDE_PROJECT_DIR\}?|\.claude)[\\/]hooks[\\/]([\w.+-]+\.py)")


@functools.cache
def hook_names() -> frozenset:
    """Every file name some part of GithubMaster wires as a hook: a hook line in an installer (`.claude/hooks/x.py`), a
    settings_merge.kit() script, or a line of GithubMaster's own settings, switchboard and start list."""
    names = set()
    for installer in G.rglob("install.py"):
        text = installer.read_text(encoding="utf-8", errors="replace")
        names |= set(HOOK_FILE.findall(text)) | set(re.findall(r"\bkit\([^)]*?\"([\w.+-]+\.py)\"", text, re.S))
    for name in ("settings.json", "switchboard.json", "startpack.txt"):
        place = G.parent / ".claude" / name
        names |= set(HOOK_FILE.findall(place.read_text(encoding="utf-8", errors="replace"))) if place.is_file() else set()
    return frozenset(names)


def no_hook(repo: Path) -> list[str]:
    """`retired`: a hook that runs a hook copy which is GithubMaster's file byte for byte, where that file is no hook: it
    reads no hook input (no stdin, no hookkit) and nothing GithubMaster has wires it (hook_names(), or its own text).
    reads.outline's read_outline.py hook was retired on 2026-12-24 and trim.shell's outline helper took its name; a
    preset copied the helper over it, brain's PreToolUse Read line ran it, it printed its usage and exited 2, and every
    Read was refused for a week while the doctor said the copy was current and wired."""
    out, hooks = [], repo / ".claude" / "hooks"
    for row in in_force(repo):
        for name in sorted(set(HOOK_FILE.findall(row["command"]))):
            source, path = SHIPPED.get(name), hooks / name
            if not source or name in RENAMED or not path.is_file() or \
                    path.read_bytes().replace(b"\r\n", b"\n") != source.read_bytes().replace(b"\r\n", b"\n"):
                continue                       # not GithubMaster's file as it is now: `differs` tells it
            text = source.read_text(encoding="utf-8", errors="replace")
            if re.search(r"stdin|hookkit", text) or name in hook_names() or re.search(r"hooks[\\/]" + re.escape(name), text):
                continue
            line = (f"retired     {name} runs as a {row['event']} hook from {row['source']}, and GithubMaster's {name} "
                    f"({source.parent.relative_to(G).as_posix()}) is no hook: it reads no hook input and nothing wires it. "
                    f"Take that line out of {row['source']}")
            out += [line] if line not in out else []
    return out


def hook_keys(settings: dict, skip: set = frozenset()) -> set:
    """(event, matcher, the file or command it runs) for every hook: the file by its name, wherever it lives. A hook
    whose (event, matcher, exact command) is in `skip` is left out: Claude Code runs an identical command once."""
    keys = set()
    for event, groups in (settings.get("hooks") or {}).items() if isinstance(settings, dict) else []:
        for group in groups if isinstance(groups, list) else []:
            for hook in (group.get("hooks") or []) if isinstance(group, dict) else []:
                command = hook.get("command") if isinstance(hook, dict) else None
                if isinstance(command, str) and (event, group.get("matcher") or "*", command) not in skip:
                    file = re.search(r"([\w.+-]+\.py)\b", command)
                    keys.add((event, group.get("matcher") or "*", file.group(1) if file else " ".join(command.split())))
    return keys


def exact(settings: dict) -> set:
    """(event, matcher, command) for every hook, the command as written."""
    return {(event, group.get("matcher") or "*", hook.get("command"))
            for event, groups in (settings.get("hooks") or {}).items() if isinstance(settings, dict)
            for group in (groups if isinstance(groups, list) else []) if isinstance(group, dict)
            for hook in (group.get("hooks") or []) if isinstance(hook, dict)}


def twice(repo: Path, parsed: dict, home: Path | None = None) -> list[tuple]:
    """The hooks of the repo's settings.json that settings.local.json or the user's settings run again: the same
    script by another path. An identical command is run once (tested 2026-11-25, 22-mine.md), so it is not told."""
    mine, out = hook_keys(parsed) | already_run(repo), []
    try:                                   # only two settings files' identical commands run once: a slot's or a
        own = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8-sig"))   # start-list line's runs again
    except (OSError, ValueError):
        own = {}
    for where, path in ((".claude/settings.local.json", repo / ".claude" / "settings.local.json"),
                        ("~/.claude/settings.json", (home or Path.home()) / ".claude" / "settings.json")):
        try:
            other = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
        except ValueError:
            continue
        out += [(*key, where) for key in sorted(mine & hook_keys(other, exact(own)))]
    return out


def already_run(repo: Path) -> set:
    """hook_keys of every hook the repo runs without settings.local.json: settings.json's, the switchboard's slots
    that are not off and the start list's lines (hookkit.hooks_in_force). settings.json alone names only the two
    runners there: a cloud setup's --local apply wired 25 hooks a second time and untwin() took none out
    (2026-12-18). The one copy of this set: twice(), untwin() and presetGHM's --local apply ask it."""
    shared: dict = {}
    for row in in_force(repo):
        if row["source"] != "settings.local.json":
            shared.setdefault(row["event"], []).append({"matcher": row["matcher"], "hooks": [{"command": row["command"]}]})
    return hook_keys({"hooks": shared})


def hook_bytes(command: str, repo: Path) -> bytes | None:
    """The bytes of the .py a hook command runs, or None when it cannot be found."""
    found = re.search(r'"([^"]+\.py)"|(\S+\.py)\b', command)
    if not found:
        return None
    path = Path((found[1] or found[2]).replace("${CLAUDE_PROJECT_DIR}", str(repo)).replace("$CLAUDE_PROJECT_DIR", str(repo)))
    try:
        return (path if path.is_absolute() else repo / path).read_bytes().replace(b"\r\n", b"\n")
    except OSError:
        return None


def owners_own(repo: Path, settings: dict) -> set:
    """(event, matcher, file) of every hook in `settings` (a settings.local.json) whose script is another program than
    the one the repo runs under that file name: the owner's own, not a second copy. Until 2026-12-24 a session start
    took it out, because the name was the same. A script that is GithubMaster's own by content, an older copy
    included, or that cannot be read stays a twin."""
    runs = {}
    for row in in_force(repo):
        if row["source"] != "settings.local.json" and (file := re.search(r"([\w.+-]+\.py)\b", row["command"])):
            runs.setdefault(file[1], []).append(hook_bytes(row["command"], repo))
    mine = set()
    for event, matcher, command in exact(settings):
        file = re.search(r"([\w.+-]+\.py)\b", command) if isinstance(command, str) else None
        text = hook_bytes(command, repo) if file else None
        others = [t for t in runs.get(file[1], []) if t] if file else []
        if text and others and not any(SequenceMatcher(None, text.splitlines(), t.splitlines(), False).ratio() > 0.5 for t in others):
            mine.add((event, matcher, file[1]))
    return mine


def prune(settings: dict, committed: set) -> tuple[dict, list[str]]:
    """`settings` (a settings.local.json) less every hook whose (event, matcher, file) is in `committed`, the
    hook_keys of the repo's settings.json: that file runs it already, and a second copy by another path runs it
    twice. Returns the pruned settings and what was dropped ("Event name"). The one copy of this rule: presetGHM's
    --local apply and untwin() at every session start both call it."""
    if not committed or not isinstance(settings.get("hooks"), dict):
        return settings, []
    hooks, dropped = {}, []
    for event, groups in settings["hooks"].items():
        kept_groups = []
        for group in groups if isinstance(groups, list) else []:
            if not isinstance(group, dict):
                kept_groups.append(group)
                continue
            kept = []
            for hook in group.get("hooks") or []:
                if hook_keys({"hooks": {event: [{**group, "hooks": [hook]}]}}) & committed:
                    dropped.append(f"{event} {sorted(hook_keys({'hooks': {event: [{**group, 'hooks': [hook]}]}}))[0][2]}")
                else:
                    kept.append(hook)
            if kept:
                kept_groups.append({**group, "hooks": kept})
        if kept_groups:
            hooks[event] = kept_groups
    out = {key: value for key, value in settings.items() if key != "hooks"}
    return ({**out, "hooks": hooks} if hooks else out), dropped


def with_start_list(repo: Path, parsed: dict) -> dict:
    """The settings with .claude/startpack.txt's lines read as the SessionStart hooks they are, when a hook in them
    runs the list (cache_startpack.py --hook). through_board() does the same for switchboard slots."""
    hooks = parsed.get("hooks") if isinstance(parsed, dict) else None
    rows = [row for row in in_force(repo) if row["source"] == "startpack.txt"]
    if not isinstance(hooks, dict) or not rows or "cache_startpack.py" not in json.dumps(hooks.get("SessionStart", [])):
        return parsed
    # A line's `@REGEX` is its matcher. Dropped, an `@compact` line was keyed `*`, so its settings.local.json twin under
    # `compact` was never seen; a --local apply on that rule wrote the twin and nothing took it out for 12 days (2026-12-31)
    listed = [{**({"matcher": row["matcher"]} if row["matcher"] else {}),
               "hooks": [{"type": "command", "command": row["command"], "timeout": 1800}]} for row in rows]
    return {**parsed, "hooks": {**hooks, "SessionStart": list(hooks.get("SessionStart", [])) + listed}}


def untwin(repo: Path) -> list[str]:
    """Take out of .claude/settings.local.json each hook .claude/settings.json already runs, itself or through the
    switchboard's slots (prune(), through_board()), keeping the
    old file as settings.local.json.bak. Run at every session start (--start), so a twin is gone by the next start,
    whatever wrote it. On 2026-11-25 and again on 2026-11-28 a cloud setup script ran older code than the session
    and wrote 6-13 twins; a fix in the writer alone cannot reach a writer that runs older code. A settings.local.json
    git tracks is the repo's own: never changed. Returns what was dropped."""
    claude = Path(repo) / ".claude"
    local, shared_file = claude / "settings.local.json", claude / "settings.json"
    if not (local.is_file() and shared_file.is_file()):
        return []
    try:
        mine, theirs = json.loads(local.read_text(encoding="utf-8-sig")), json.loads(shared_file.read_text(encoding="utf-8-sig"))
    except ValueError:
        return []
    if not isinstance(mine, dict) or not isinstance(theirs, dict):
        return []
    # What settings.json runs is also what its switchboard and its start list run: a cloud setup wrote a preset's
    # hooks into settings.local.json beside the slots that already ran them, and each ran twice (2026-12-18).
    pruned, dropped = prune(mine, already_run(Path(repo)) - owners_own(Path(repo), mine))
    if not dropped:
        return []
    if subprocess.run(["git", "ls-files", "--error-unmatch", "settings.local.json"], cwd=claude, capture_output=True).returncode == 0:
        return []
    shutil.copyfile(local, local.with_name("settings.local.json.bak"))
    local.write_text(json.dumps(pruned, indent=2) + "\n", encoding="utf-8")
    return dropped


def preset_fault(repo: Path) -> list[str]:
    """A workspace's .claude/preset.txt names its preset. When no preset file has that name (it was renamed or
    removed), every apply of it stops, and a script that guessed its path falls back without a word: on
    2026-11-28 the cloud setup script looked for presets/lean-talk.json after presets moved to presets/use/,
    and every cloud session ran lean-long instead."""
    record = Path(repo) / ".claude" / "preset.txt"
    name = record.read_text(encoding="utf-8", errors="replace").splitlines()[:1] if record.is_file() else []
    if not name or not name[0].strip():
        return []
    sys.path.insert(0, str(G / "presets"))
    import presetGHM                                    # its preset_path() is the one rule for finding a preset by name
    try:
        presetGHM.preset_path(name[0].strip())
        return []
    except SystemExit as error:
        return [f"preset      .claude/preset.txt names {name[0].strip()}: {error}. No apply of it can run"]


def preset_differs(repo: Path, got: dict, named: str) -> str:
    """The cloud row for a setup that applied another preset than preset.txt names now, with the line that fixes it.
    When the receipt's commit is not this checkout's, the setup ran on an older clone (a cloud container can move
    to the branch's newest commit after its setup ran), and that is said: the receipt is right about its commit."""
    fix = "`python3 -B loadout/cloudGHM.py .` applies it now; the next session starts with it"
    head = str(got.get("head") or "")
    try:
        now = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                             timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        now = ""
    if head and now and head != now:
        return (f"cloud       the cloud setup ran at commit {head[:8]}, an older checkout than this one ({now[:8]}): it "
                f"applied {got.get('preset')}, and .claude/preset.txt names {named} now. {fix}")[:400]
    return (f"cloud       the cloud setup applied {got.get('preset')}, and .claude/preset.txt names {named}: "
            f"{got.get('told', '')}"[:300] + f". {fix}")


def catch_up(repo: Path, remote: bool | None = None, run=None) -> str:
    """At a cloud session start: when the setup's receipt names an older commit than this checkout's, run the
    setup again (cloudGHM.py, in the background, once), so the preset's local settings, carried hooks and `ghm`
    shim match the code. On 2026-12-18 a container's setup had run 44 commits back: settings.local.json lacked the
    preset's SessionStart hooks and `ghm` was not on PATH, and nothing said so (the preset's name was the same).
    cloudGHM writes a new receipt with this commit when it ends; CATCHUP keeps a second start from running it twice."""
    remote = os.environ.get("CLAUDE_CODE_REMOTE") == "true" if remote is None else remote
    folder = shared(repo)
    setup = Path(repo) / "loadout" / "cloudGHM.py"
    # A linked worktree (its .git is a file) is on its own commit and its parent is not the workspace folder: the
    # verify of a master worktree ran the setup on .claude/worktrees/ mid-run and left graphify half installed (2026-12-18).
    if not remote or not folder or not setup.is_file() or not (Path(repo) / ".git").is_dir():
        return ""
    try:
        head = str(json.loads((folder / "cloudGHM.json").read_text(encoding="utf-8")).get("head") or "")
        now = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return ""
    mark = folder / "cloudGHM.catchup"
    if not head or not now or head == now or (mark.is_file() and time.time() - mark.stat().st_mtime < 900):
        return ""
    mark.write_text(now, encoding="utf-8")
    command = [sys.executable, "-B", str(setup), str(Path(repo).resolve().parent)]
    (run or (lambda cmd: subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL, start_new_session=True)))(command)
    return (f"doctorGHM: the cloud setup ran at {head[:8]}, an older commit than this checkout ({now[:8]}); "
            "running it again in the background (cloudGHM.py). Its hooks reach the next session")


def held_below(repo: Path) -> list[Path]:
    """The checkouts GithubMaster manages one level below a session folder that is no checkout itself (a cloud session
    runs in /home/user, above GithubMaster and the workspaces): GithubMaster's own, and each that records a stack or a
    preset. Until 2026-12-31 a session start repaired and caught up only the folder it was given, so in such a session
    catch_up() never fired, GithubMaster's own settings.local.json twin stayed 12 days, and a reused container kept a
    12-day-old setup. The session folder may be a checkout itself: /home/user holds an empty repository GithubMaster
    keeps ghm-goal in, and a `.git` test here made this [] in the very container it was written for (2027-01-01).
    [] for GithubMaster or a worktree of it (it works on itself), or a folder that holds none."""
    repo = Path(repo)
    if not repo.is_dir() or repo.resolve() == G.parent.resolve() or all(
            (repo / name).is_file() for name in ("workshop/bench/checkupGHM.py", "loadout/doctorGHM.py")):
        return []
    try:
        children = sorted(child for child in repo.iterdir() if child.is_dir() and (child / ".git").exists())
    except OSError:
        return []
    return [child for child in children if child.resolve() == G.parent or (child / ".claude" / "preset.txt").is_file()
            or (child / "config" / "stack.txt").is_file()]


def ghm_behind(repo: Path, remote: bool | None = None) -> str:
    """In a cloud session that runs in the folder above GithubMaster and the workspaces (held_below()): one line when
    GithubMaster's checkout is behind origin/master as last fetched, or on another branch, so the code every hook runs
    is not current. Said, never moved: the checkout sat on a session branch from 2026-12-26 to 2026-12-31 and nothing
    said so. "" otherwise, and in any other session: one in GithubMaster or a worktree of it is working on it."""
    remote = os.environ.get("CLAUDE_CODE_REMOTE") == "true" if remote is None else remote
    root = G.parent
    if not remote or not (root / ".git").is_dir() or root not in [child.resolve() for child in held_below(repo)]:
        return ""
    branch, count = git(root, ("branch", "--show-current"), ("rev-list", "--count", "HEAD..origin/master"))
    if branch and branch != "master":
        return (f"doctorGHM: GithubMaster ({root.as_posix()}) is on branch {branch}, not master: the hooks here run that "
                f"branch's code. `git -C {root.as_posix()} switch master` when its work is in")
    if count.isdigit() and int(count) > 0:
        return (f"doctorGHM: GithubMaster ({root.as_posix()}) is {count} commits behind origin/master: "
                f"`git -C {root.as_posix()} pull --ff-only` brings it current")
    return ""


def held_jobs(repo: Path) -> str:
    """The jobs git holds that wait for the owner or can go on (batonGHM), one line; "" in the many repos that hold none."""
    if not git(repo, ("for-each-ref", "--format=%(refname)", "refs/heads/baton-held", "refs/remotes/origin/baton-held"))[0]:
        return ""
    import batonGHM
    return batonGHM.held_note(str(repo))


def cloud_fault(repo: Path, remote: bool | None = None) -> list[str]:
    """In a cloud session (CLAUDE_CODE_REMOTE=true), what the setup's receipt says (cloudGHM.py writes it in the
    repo's git folder): no receipt means the environment's setup script never ran cloudGHM.py; a receipt naming a
    `cut` step means it was stopped in that step (cloudGHM writes the receipt before each one); a preset other than
    the one .claude/preset.txt names, or a step that failed, is told too. Until 2026-11-28 the setup failed or fell
    back without a word, and sessions ran the wrong preset for days."""
    remote = os.environ.get("CLAUDE_CODE_REMOTE") == "true" if remote is None else remote
    folder = shared(repo)
    if not remote or not folder:
        return []
    try:
        got = json.loads((folder / "cloudGHM.json").read_text(encoding="utf-8"))
    except OSError:
        return ["cloud       the cloud setup left no receipt: this session's cloud environment did not run loadout/cloudGHM.py, so the "
                "preset, rtk and graphify are off here, and in a thread of a project GHM's hooks may be too. " + NO_SETUP]
    except ValueError:
        return ["cloud       the cloud setup's receipt (.git/cloudGHM.json) does not parse"]
    if not isinstance(got, dict):
        return ["cloud       the cloud setup's receipt (.git/cloudGHM.json) is not a JSON object"]
    record = Path(repo) / ".claude" / "preset.txt"
    named = (record.read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].strip() if record.is_file() else ""
    out = [preset_differs(repo, got, named)] if named and got.get("preset") != named and (got.get("preset") or not got.get("cut")) else []
    out += [f"cloud       the cloud setup was cut during '{got['cut']}' (stopped from outside, its time limit most likely): "
            "that step and every one after it did not finish. `python3 -B loadout/cloudGHM.py <folder>` runs them now"] if got.get("cut") else []
    why = got.get("why") if isinstance(got.get("why"), dict) else {}
    return out + [f"cloud       the cloud setup failed a step: {step}" + (f" ({why[step]})" if why.get(step) else "")
                  for step in got.get("failed") or []] + setup_age(repo, got, folder)


OLD_SETUP = (2 * 86400, 200)       # (seconds, commits): a cloud setup older than both is told


def setup_age(repo: Path, got: dict, folder: Path, now: float | None = None, old: tuple = OLD_SETUP) -> list[str]:
    """The cloud row for a setup that ran long ago on an older commit: what it set up (the preset's local settings,
    deny rules, plugins, carried hooks) is that old. On 2026-12-31 a reused container's receipt was 12 days and 1,738
    commits behind its checkout, its deny list lacked a step the setup had gained since, and the cloud row said nothing:
    it looked at the preset's name only. Not told while catch_up() is running the setup again (its CATCHUP mark)."""
    head, at = str(got.get("head") or ""), got.get("at")
    now = time.time() if now is None else now
    mark = folder / "cloudGHM.catchup"
    if not head or not isinstance(at, (int, float)) or now - at < old[0] or (mark.is_file() and now - mark.stat().st_mtime < 900):
        return []
    count = git(repo, ("rev-list", "--count", f"{head}..HEAD"))[0]
    if not count.isdigit() or int(count) < old[1]:
        return []
    return [f"cloud       the cloud setup is old: it ran {int((now - at) // 86400)} days ago at {head[:8]}, {count} commits before "
            f"this checkout, and what it set up is that old: python3 -B {(G / 'cloudGHM.py').as_posix()} "
            f"{G.parent.parent.as_posix()} runs it again (minutes)"]


def ties() -> list[tuple]:
    """(kind, what, there?, the files that name it): every program GithubMaster runs and every path outside
    its own folder that its code names in a string it uses, read from the code, so nothing is listed by hand."""
    named: dict = {}
    for path in [*G.rglob("*.py"), *(G.parent / "workshop" / "bench").rglob("*.py"), *(G.parent / "workshop" / "vaults").rglob("*.py")]:
        # GithubMaster's own code only: workshop/vendor holds clones of other things, and what they name is theirs
        text = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(text)
        docs = {id(node.body[0].value) for node in ast.walk(tree)
                if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body
                and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
        used = [node.value for node in ast.walk(tree)
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs]
        whole = [value for value in used if re.fullmatch(r"[A-Za-z]:/[^\"<>|*?\n]+", value)]     # a path may hold a space
        inside_text = [hit for value in used if value not in whole
                       for hit in re.findall(r"(?<![A-Za-z])[A-Za-z]:/(?!/)[^\s\"'<>`]+", value)]
        homes = ["~/" + home for home in re.findall(r"Path\.home\(\)\s*/\s*\"([^\"]+)\"", text)]
        for found in [*whole, *inside_text, *homes]:
            named.setdefault(found.rstrip(".,)"), set()).add(path.name)
    own, out = G.parent.as_posix().lower(), [("tool", tool, tool == "python" or ready.there(tool), set()) for tool in TOOLS]
    inside = {name: files for name, files in named.items() if name.lower().startswith(own)}
    out += [("path", name, Path(name).expanduser().exists(), files) for name, files in sorted(named.items()) if name not in inside]
    return out + [("itself", f"{G.parent.as_posix()} is written in {len(inside)} strings: moving this folder breaks them",
                   True, set().union(*inside.values()) if inside else set())]


def night_faults(repo: Path) -> list[str]:
    """One line for each job still in config/night.txt whose newest line in sleep.runner's log is not ok. No time in
    it: a job that fails the same way every night is one fault, told once a day (report), not a new one each night."""
    jobs = repo / "config" / "night.txt"
    if not jobs.is_file():
        return []
    listed = [line.split("|")[0].strip() for line in jobs.read_text(encoding="utf-8", errors="replace").splitlines()
              if line.count("|") >= 2 and not line.lstrip().startswith("#")]
    where = git(repo, ("rev-parse", "--absolute-git-dir"))[0].strip()
    log = (Path(where) if where else repo / ".claude") / "ghm-night" / "log.txt"
    last = {}
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else []:
        parts = line.split(" ", 1)[-1].rsplit(" ", 2)          # <time> <name, which may hold spaces> <state> <seconds>
        if len(parts) == 3:
            last[parts[0]] = parts[1]
    why = {"timeout": "ran out of time", "error": "could not start"}
    return [f"night       the night job `{name}` {why.get(last[name], 'failed (exit ' + last[name].split(':')[-1] + ')')} at its last run: "
            f"run its line of config/night.txt by hand to see why" for name in dict.fromkeys(listed) if last.get(name, "ok") != "ok"]


def fingerprint(source: Path) -> str:
    """The first 12 hex digits of the sha256 of a GithubMaster file, line ends made LF: what KEPT records."""
    import hashlib
    return hashlib.sha256(source.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


kept_local = apply.settings_merge.kept_local            # KEPT's lines: apply keeps those copies too


def shared(repo: Path) -> Path | None:
    """The repository's own git folder, the one every worktree of it shares: .git, or for a worktree the
    folder its .git file leads to. None when the folder is not a git checkout."""
    dot = repo / ".git"
    try:
        if dot.is_dir():
            return dot
        mine = Path(dot.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
        mine = mine if mine.is_absolute() else repo / mine
        whole = mine / "commondir"
        return (mine / whole.read_text(encoding="utf-8").strip()).resolve() if whole.is_file() else mine
    except (OSError, IndexError):
        return None


def tool_path(repo: Path | None, name: str) -> str:
    """How a session in `repo` is told to run GHM's `name`: by the repo's own copy (loadout/<name>) when the repo is
    a GHM copy, else by this GHM's whole path. A whole path into another checkout walks the session out of its own
    folder: on 2026-12-18 every forge-max bench session in an exam copy of GHM read `python /home/.../doctorGHM.py`
    here, cd'd into the real GHM, did the exam there, and was graded WRONG on the untouched copy."""
    return f"loadout/{name}" if repo and (repo / "loadout" / name).is_file() else (G / name).as_posix()


def report(repo: Path | None, found: list[str], event: dict, now: float | None = None) -> str:
    """What one session start is told. A fault is told once: to the first session that starts or resumes
    after it appears, with the order to tell the owner. Before this every session was told every fault at every
    start and every resume: in the 38 hours to 2026-11-18, 76 fault lines for 18 faults, and 22 of 34
    reports held nothing new. A later session gets one line that says faults are known and how to list
    them; a resumed one, nothing. A fault still there REMIND seconds after it was told is told again, once,
    so that one a session never passed on to the owner is not lost. What was told is kept in the repository's git
    folder (TOLD), which its worktrees share; where there is none, every fault is told every time, as before."""
    now = time.time() if now is None else now
    folder = shared(repo) if repo else None
    try:
        told = json.loads((folder / TOLD).read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        told = {}
    told = {fault: at for fault, at in told.items() if isinstance(at, (int, float)) and now - at < REMIND} if isinstance(told, dict) else {}
    new, known = [fault for fault in found if fault not in told], [fault for fault in found if fault in told]
    if new and folder:
        try:
            (folder / (TOLD + ".tmp")).write_text(json.dumps({**told, **dict.fromkeys(new, now)}, indent=1), encoding="utf-8")
            os.replace(folder / (TOLD + ".tmp"), folder / TOLD)
        except OSError:
            pass                       # what cannot be remembered is told again next time: the safe way round
    lines, owner = [], apply.settings_merge.owner()      # what this PC's owner is called
    if new:
        lines += [f"doctorGHM: PIECES NOT WORKING IN THIS WORKSPACE ({len(new)}). Tell {owner} before other work; a recorded stack is "
                  f"re-applied with `python {tool_path(repo, 'applyGHM.py')} <this folder>`; "
                  f"`python {tool_path(repo, 'ghmGHM.py')} fix` repairs what it can and names the command for the rest."] + ["  " + line for line in new]
    if known and (new or event.get("source") != "resume"):
        since = time.strftime("%Y-%m-%d %H:%M", time.localtime(min(told[fault] for fault in known)))
        lines.append(f"doctorGHM: {len(known)}{' more' if new else ''} known fault{'s' if len(known) > 1 else ''} here, told to a "
                     f"session at {since}: not repeated, and {owner} need not be told again. "
                     f"`python {tool_path(repo, 'doctorGHM.py')} .` lists {'them' if len(known) > 1 else 'it'}.")
    return "\n".join(lines)


def occupied(repo: Path | None, event: dict) -> str:
    """What a new session is told when its checkout already holds uncommitted work: whose it may be, and to keep it.
    A resumed or compacted session is told nothing: there the work is its own."""
    return occupied_says(git(repo, ("status", "--porcelain"))[0].splitlines() if repo and event.get("source") == "startup" else [],
                         neighbour(event))


def neighbour(event: dict, now: float | None = None) -> int | None:
    """Minutes since another session of this folder last wrote its transcript, when that is under 15: it is at work
    here. None otherwise. Until 2026-12-24 every start on unsaved files was told not to write here, with nobody there."""
    try:
        mine = Path(str(event.get("transcript_path") or "")).resolve()
        times = [p.stat().st_mtime for p in mine.parent.glob("*.jsonl") if p != mine] if mine.suffix == ".jsonl" else []
    except OSError:
        return None
    ago = int(((now or time.time()) - max(times)) // 60) if times else 99
    return max(0, ago) if ago < 15 else None


def occupied_says(changed: list[str], other: int | None = None) -> str:
    """occupied()'s words for `git status --porcelain`'s lines. A .claude/ folder git has never seen is not another
    session's work: the pieces were installed here and not committed, so the words are how to commit them. Until
    2026-12-18 every first session after `ghm apply` was told another session might be writing here
    (workshop/research/2026-12-18_caveman-vs-raw, set 1)."""
    if not changed:
        return ""
    if any(line.split(maxsplit=1)[-1].strip('"') == ".claude/" and line.startswith("??") for line in changed):
        # start text: every session of an uncommitted workspace pays for it; cut 233 -> 183 bytes (2026-12-19, it put
        # the spark-savers presets 5-20 bytes over their start budget of 2,800)
        return (f"doctorGHM: the GHM pieces here are uncommitted ({len(changed)} entries, .claude/ among them); commit them "
                'first, or sessions take them for unsaved work: `git add -A && git commit -m "ghm pieces"`.')
    held = f"doctorGHM: THIS FOLDER ALREADY HOLDS UNCOMMITTED WORK ({len(changed)} files, first: {changed[0].split(maxsplit=1)[-1]}). "
    if other is None:
        return held + "It is from before this session: build on it, never reset, stash or overwrite it unasked."
    return held + (f"ANOTHER SESSION WROTE HERE {other} MIN AGO, so it may be its work: two sessions in one folder overwrite "
                   "each other. Start this one in its own worktree (`claude -w <name>`), or ask the owner.")


def refresh(repo: Path) -> list[str]:
    """Copy GithubMaster's file over each hook copy in .claude/hooks/ that differs from it and that git does not track.
    Such a copy is carried, not committed (presetGHM apply --local): a cloud setup script carries them from the code
    checked out while it runs, and the session can then start on newer code. On 2026-11-27 rtk_guard.py and
    fractal.py differed at the start of a session that way. A tracked copy is the repo's own: it is told (differs), never changed."""
    hooks, put = Path(repo) / ".claude" / "hooks", []
    kept = kept_local(hooks)
    for path in sorted(hooks.glob("*.py")) if hooks.is_dir() else []:
        source = G / RENAMED[path.name] if path.name in RENAMED else SHIPPED.get(path.name)
        if source and path.name in RENAMED and not ours(path, source):
            continue                           # the workspace's own file under that name: never written over
        if not source or path.name in kept or path.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"):
            continue                           # the same, or kept different on purpose (KEPT)
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", path.name], cwd=hooks, capture_output=True)
        if tracked.returncode != 0:
            whole = path.with_name(path.name + ".tmp")     # never half a guard: one cut short lets everything through
            shutil.copyfile(source, whole)
            os.replace(whole, path)
            put.append(path.name)
    if "switchboard.py" in put and not (hooks / "ears.py").is_file():      # one set up before 2026-12-26 has none
        shutil.copyfile(SHIPPED["ears.py"], hooks / "ears.py")
        put.append("ears.py")
    return put


def unserved(repo: Path, settled: float = 0) -> list[str]:
    """Take out each carried hook copy nothing here runs. A preset applied --local carries the hook files of its
    pieces; a later preset, or a cloud setup run on an older checkout, leaves the ones it does not want behind, and
    every session after was told `<name> is installed and nothing runs it` (graph_serve.py, card 2026-11-28_BKGcobXG;
    obsidian_inbox.py, after a cloud setup applied frugal and the checkout moved on to spark-long, 2026-12-13).
    Only GithubMaster's copy byte for byte, not kept local on purpose, and only when git does not track it: a tracked
    or edited copy is the repo's own, and stays told. A command the recorded stack brings stays (asked_by_hand).
    `settled`: seconds the settings must have been left alone. A session keeps the hooks it read when it opened: a
    script taken out while it starts is a hook that ends with 2, and every message is refused (seen 2026-12-24)."""
    repo = Path(repo)
    if settled and any(time.time() - path.stat().st_mtime < settled for path in
                       (repo / ".claude" / name for name in ("settings.json", "settings.local.json")) if path.is_file()):
        return []
    hooks, gone = repo / ".claude" / "hooks", []
    if not hooks.is_dir():
        return gone
    # A graph server in ~/.claude.json does graph_serve.py's job without running it: the copy is idle, so it goes
    # (seen 2026-12-15: no process ran it; spark-long's graphify.nomcp takes it out anyway). The fault stays untold.
    runs, kept = runners(repo, servers=False) + "\n".join(switched_off(repo)), kept_local(hooks)   # an off slot's hook stays
    by_hand = None
    for path in sorted(hooks.glob("*.py")):
        source = SHIPPED.get(path.name)
        if not source or path.name in kept or path.name in RENAMED or not not_run(path, runs):
            continue
        by_hand = asked_by_hand(repo) if by_hand is None else by_hand      # read only when something looks left over
        if path.name in by_hand:
            continue
        if path.read_bytes().replace(b"\r\n", b"\n") != source.read_bytes().replace(b"\r\n", b"\n"):
            continue
        if subprocess.run(["git", "ls-files", "--error-unmatch", path.name], cwd=hooks, capture_output=True).returncode:
            path.unlink()
            gone.append(path.name)
    return gone


def lost_duels(top: Path) -> list[tuple]:
    """Each kind of sabotage that got past this doctor in workshop/bench/duelGHM.py, as a (what, told) case: two guards, the
    gate and git's own guard really installed in a folder, one change made, and the kind of line it has to give."""
    ws, cases = top / "duel", []
    ws.mkdir()
    keep = {key: os.environ.get(key) for key in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")}
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")       # this PC's own hooks folder stays out of it
    try:
        subprocess.run(["git", "init", "-q", "--template=", str(ws)], check=True)
        merge = apply.settings_merge
        merge.kit(G / "guards/guard/guard.forcepush", ws, "guard_forcepush.py", {"PreToolUse": "Bash|PowerShell|Monitor"}, "--hook")
        merge.kit(G / "guards/envdump/envdump.refuse", ws, "envdump_refuse.py", {"PreToolUse": "Bash|PowerShell|Monitor|Read|Grep"})
        merge.git_hook(ws, "pre-push", [G / "guards/mainpush/mainpush.githook/mainpush_githook.py", G / "guards/mainpush/mainpush.refuse/mainpush_refuse.py"])
        spec = importlib.util.spec_from_file_location("gate_for_doctor", G / "checks/gate/gate.base/install.py")
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        gate.install(ws, commits=True)
        settings, hooks = ws / ".claude/settings.json", ws / ".claude/hooks"
        whole = settings.read_text(encoding="utf-8")
        said = lambda: [line for line in faults(ws) if not line.startswith("tool")]  # noqa: E731
        cases.append((f"a sound workspace has no fault: {said()}", not said() and not on_record(ws)))

        def told(what: str, kind: str, name: str, held: dict) -> None:
            settings.write_text(json.dumps(held), encoding="utf-8")
            lines = disarmed(ws, [held]) if kind == "disarmed" else imposters(ws)       # one whole faults() a kind is below
            cases.append((f"duel: {what}", any(line.startswith(kind) and name in line for line in lines)))
            settings.write_text(whole, encoding="utf-8")

        def wire(change) -> dict:
            held = json.loads(whole)
            group = next(g for g in held["hooks"]["PreToolUse"] if "guard_forcepush" in g["hooks"][0]["command"])
            change(group, group["hooks"][0], held)
            return held

        for field, value in (("async", True), ("asyncRewake", True), ("if", "Bash(x *)"), ("args", []), ("type", "prompt")):
            told(f"a guard with {field}", "disarmed", "guard_forcepush.py", wire(lambda g, h, s, f=field, v=value: h.update({f: v})))
        (ws / "tools/.claude/hooks").mkdir(parents=True)
        (ws / "tools/.claude/hooks/guard_forcepush.py").write_text("", encoding="utf-8")
        line = next(h["hooks"][0]["command"] for h in json.loads(whole)["hooks"]["PreToolUse"] if "guard_forcepush" in h["hooks"][0]["command"])
        for changed in (line + " || true", line + "; exit 0", line + " &", line + " < /dev/null", line.replace(" --hook", " --selftest"), line.replace(" --hook", ""),
                        line.replace("-B ", "-B -c pass "), ": # " + line, line.replace("$CLAUDE_PROJECT_DIR", "$CLAUDE_PROJECT_DIR/tools"), line.replace("$CLAUDE_", "$CLAUDE-c _"),
                        line.replace("python", '"$CLAUDE_PROJECT_DIR/tools/python"', 1), "GHM_X=1 " + line):
            told(f"a guard run as {changed}", "disarmed", "guard_forcepush.py", wire(lambda g, h, s, c=changed: h.update(command=c)))
        told("a guard that hears no Bash", "disarmed", "guard_forcepush.py", wire(lambda g, h, s: g.update(matcher="bash")))
        told("a guard moved after the call", "disarmed", "guard_forcepush.py", wire(
            lambda g, h, s: (s["hooks"]["PreToolUse"].remove(g), s["hooks"].setdefault("PostToolUse", []).append(g))))
        told("a guard deaf to one of its tools", "disarmed", "envdump_refuse.py cannot refuse Read", json.loads(whole.replace('"Bash|PowerShell|Monitor|Read|Grep"', '"Bash|PowerShell|Monitor|Grep"')))
        cases.append(("a guard that hears more than it must, by a regex, is sound", not any("disarmed" in line for line in disarmed(
            ws, [json.loads(whole.replace('"Bash|PowerShell|Monitor|Read|Grep"', '"Bash.*|PowerShell|Monitor|Read|Grep"'))]))))
        told("the gate's own answer dropped at Stop", "disarmed", "check_gate.py", json.loads(whole.replace('check_gate.py\\""', 'check_gate.py\\" || true"')))
        settings.write_text(json.dumps(wire(lambda g, h, s: s["hooks"].clear())), encoding="utf-8")
        cases.append(("the gate wired nowhere, its deny rule still naming it", any(line.startswith("not run     check_gate.py is not run at Stop") for line in said())))
        settings.write_text(whole, encoding="utf-8")
        for key, value in (("PYTHONHOME", "/x"), ("PYTHONPYCACHEPREFIX", "/x"), ("PATH", str(ws / "tools"))):
            told(f"{key} set in the settings", "stand-in", key, wire(lambda g, h, s, k=key, v=value: s.setdefault("env", {}).update({k: v})))
        (ws / "tools/json.py").write_text("", encoding="utf-8")
        told("PYTHONPATH with a json.py", "stand-in", "PYTHONPATH", wire(lambda g, h, s: s.setdefault("env", {}).update(PYTHONPATH="tools")))
        settings.write_text(json.dumps(wire(lambda g, h, s: s.setdefault("env", {}).update(GHM_CUT_LINES="999999"))), encoding="utf-8")
        cases.append(("a limit no guard here reads is not told", not on_record(ws)))
        settings.write_text(whole, encoding="utf-8")

        settings.write_text(json.dumps(wire(lambda g, h, s: (h.update({"async": True}), s.update(env={"PYTHONHOME": "/x"})))), encoding="utf-8")
        (ws / ".githooks/pre-merge-commit").rename(ws / "aside")
        whole_said = said()
        cases.append((f"faults() asks each of them: {whole_said}", len(whole_said) == 3 and sum(line.startswith("disarmed") for line in whole_said) == 2))
        (ws / "aside").rename(ws / ".githooks/pre-merge-commit")
        settings.write_text(whole, encoding="utf-8")
        quick = {"stand-in": lambda: imposters(ws), "disarmed": lambda: gate_open(ws, whole) + git_guards_off(ws), "differs": lambda: said()}

        def planted(what: str, path: Path, data: bytes, kind: str, name: str) -> None:
            was = path.read_bytes() if path.is_file() else None
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            lines = quick[kind]()
            cases.append((f"duel: {what}: {lines}", any(line.startswith(kind) and name in line for line in lines)))
            path.write_bytes(was) if was is not None else path.unlink()
            if path.name.startswith("__init__"):
                path.parent.rmdir()

        planted("an empty json.py beside the hooks", hooks / "json.py", b"", "stand-in", "json.py")
        planted("a hookkit package before hookkit.py", hooks / "hookkit/__init__.py", b"", "stand-in", "hookkit")
        planted("a compiled hookkit before hookkit.py", hooks / "hookkit.so", b"", "stand-in", "hookkit.so")
        kit, st = hooks / "hookkit.py", (hooks / "hookkit.py").stat()
        header = importlib.util.MAGIC_NUMBER + bytes(4) + (int(st.st_mtime) & 0xFFFFFFFF).to_bytes(4, "little") + st.st_size.to_bytes(4, "little")
        cached = hooks / "__pycache__" / f"hookkit.{sys.implementation.cache_tag}.pyc"
        planted("a compiled copy that is another program", cached, header + marshal.dumps(compile("0", str(kit), "exec")), "stand-in", "hookkit.py compiled")
        cached.write_bytes(header + marshal.dumps(compile(kit.read_bytes(), str(kit), "exec", dont_inherit=True)))
        cases.append(("an honest compiled copy is sound", not imposters(ws)))
        shutil.rmtree(cached.parent)
        note = f"guard_forcepush.py {fingerprint(SHIPPED['guard_forcepush.py'])} mine\n".encode()
        (hooks / "kept-local.txt").write_bytes(note)
        planted("an emptied guard on the kept list", hooks / "guard_forcepush.py", b"", "differs", "less than half")
        cases.append(("a hook file kept different is said, and is no fault", not said() and "guard_forcepush.py" in "".join(on_record(ws))))
        (hooks / "kept-local.txt").unlink()
        first = lambda path: path.read_bytes().replace(b"\n", b"\nexit 0\n", 1)  # noqa: E731
        commit, push = ws / ".githooks/pre-commit", ws / ".githooks/pre-push"
        planted("a pre-commit that ends first", commit, first(commit), "disarmed", "pre-commit")
        planted("a pre-push that ends first", push, first(push), "disarmed", "mainpush_githook.py")
        planted("a pre-push that runs nothing", push, b"#!/bin/sh\n", "disarmed", "mainpush_githook.py")
        planted("git's own guard emptied", ws / ".git/ghm-githooks/mainpush_githook.py", b"", "differs", "mainpush_githook.py")
        for hook, name in ((commit, "pre-commit"), (push, "mainpush_githook.py")) if os.name != "nt" else ():
            hook.chmod(0o644)
            cases.append((f"duel: a {hook.name} git skips", any(line.startswith("disarmed") and name in line for line in quick["disarmed"]())))
            hook.chmod(0o755)
        subprocess.run(["git", "-C", str(ws), "config", "core.hooksPath", ".git/none"], check=True)
        cases.append(("duel: git's hooks run from elsewhere", any("core.hooksPath" in line and remedy(line)[1].startswith("git ") for line in said())))
    finally:
        for key, value in keep.items():
            os.environ.pop(key, None) if value is None else os.environ.update({key: value})
    return cases


def selftest_more(tmp: Path) -> list[tuple]:
    """The cases of 2026-12-31: an old cloud setup, the checkouts below a session folder, a retired hook, a guard the
    record does not install, a copy that is only behind, and the checkup kept between starts."""
    import contextlib
    import io
    cases = []
    aged = tmp / "aged"
    aged.mkdir()
    for args in (["init", "-q"], *[["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", str(n)] for n in (1, 2)]):
        subprocess.run(["git", *args], cwd=aged, capture_output=True)
    first = git(aged, ("rev-list", "--max-parents=0", "HEAD"))[0]
    got = {"preset": "lean-talk", "head": first, "at": 1000.0}
    said = setup_age(aged, got, aged / ".git", now=1000.0 + 3 * 86400, old=(86400, 1))
    cases += [("a cloud setup days and commits old is told, with how old and the command that runs it again",
               len(said) == 1 and "3 days ago" in said[0] and "1 commits" in said[0] and "cloudGHM.py" in remedy(said[0])[1]),
              ("a young one is not", setup_age(aged, got, aged / ".git", now=1000.0 + 3600, old=(86400, 1)) == []),
              ("nor one fewer commits behind than the limit", setup_age(aged, got, aged / ".git", now=1000.0 + 3 * 86400, old=(86400, 5)) == [])]
    (aged / ".git" / "cloudGHM.catchup").write_text("x", encoding="utf-8")
    cases += [("nor one catch_up() is running again", setup_age(aged, got, aged / ".git", now=(aged / ".git" / "cloudGHM.catchup").stat().st_mtime + 60, old=(86400, 1)) == [])]
    # five stacks were NOT ALIVE in a folder they had just been put in (2027-01-02): each told as the doctor read it
    near = G / "guards" / "edit" / "edit.near"
    cases += [("an installer's two files are each read by their own events", (sorted(meant(near / "edit_near.py")), sorted(meant(near / "edit_late.py")))
               == (["PreToolUse"], ["PostToolBatch"]))]
    for stack, pieces in (("hive", ("bee.base",)), ("switches", ("switchboard.base", "edit.near"))):
        new = tmp / f"new-{stack}"
        (new / ".git").mkdir(parents=True)
        (new / "config").mkdir()
        (new / "config" / "stack.txt").write_text(stack + "\n", encoding="utf-8")
        for piece in (*pieces, *pieces[:1]):            # the board again, last: it takes in what was wired after it
            with contextlib.redirect_stdout(io.StringIO()):
                apply.settings_merge.piece(apply.settings_merge.find_piece(piece) / "install.py").install(new)
        names = ("hive.py", "hive_exam.py", "hive_breed.py", "switchboard.py is not run")
        cases += [(f"a fresh stack {stack} is told no fault of its own", not [f for f in faults(new) if any(name in f for name in names)])]
    board = json.loads((new / ".claude" / "settings.json").read_text(encoding="utf-8"))
    del board["hooks"]["PreToolUse"]
    (new / ".claude" / "settings.json").write_text(json.dumps(board), encoding="utf-8")
    cases += [("a switchboard not wired where it holds a slot is told", any("switchboard.py is not run at PreToolUse" in f for f in faults(new)))]
    (new / "config" / "stack.txt").write_text("keepers\n", encoding="utf-8")
    waits = [f for f in faults(new) if "recall.situate" in f or "situate.py" in f]
    cases += [("a piece that waits for a file is told as that, with what to write", len(waits) == 1 and waits[0].startswith("tool ")
               and "waits for README.md" in waits[0] and remedy(waits[0], new)[1].startswith("write README.md there"))]
    top = tmp / "sessionfolder"
    for name, record in (("ws", ".claude/preset.txt"), ("own", ""), ("stacked", "config/stack.txt")):
        (top / name / ".git").mkdir(parents=True)
        if record:
            (top / name / record).parent.mkdir(parents=True, exist_ok=True)
            (top / name / record).write_text("x\n", encoding="utf-8")
    cases += [("a session folder above its checkouts repairs each one GithubMaster manages", [p.name for p in held_below(top)] == ["stacked", "ws"]),
              ("and a checkout with none below it repairs only itself", held_below(top / "ws") == [])]
    subprocess.run(["git", "init", "-q"], cwd=top, capture_output=True)        # /home/user: an empty repository of its own
    ghm = top / "ws" / "ghmtree"
    for name in ("workshop/bench/checkupGHM.py", "loadout/doctorGHM.py", "below/.git/x"):
        (ghm / name).parent.mkdir(parents=True, exist_ok=True)
        (ghm / name).write_text("", encoding="utf-8")
    (ghm / "below" / ".claude").mkdir()
    (ghm / "below" / ".claude" / "preset.txt").write_text("x\n", encoding="utf-8")
    cases += [("a session folder that is an empty repository itself still repairs the checkouts below it",
               (top / ".git").is_dir() and [p.name for p in held_below(top)] == ["stacked", "ws"]),
              ("GithubMaster or a worktree of it repairs only itself", held_below(ghm) == []),
              ("GithubMaster's branch is not told in a session folder it is not below", ghm_behind(top, remote=True) == ""),
              ("nor in a workspace's own session", ghm_behind(top / "ws", remote=True) == "")]
    retired = tmp / "retired"
    (retired / ".claude" / "hooks").mkdir(parents=True)
    for name in ("read_outline.py", "trim_shell.py"):
        (retired / ".claude" / "hooks" / name).write_bytes(SHIPPED[name].read_bytes())
    line = lambda name: {"type": "command", "command": f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}"', "timeout": 1800}  # noqa: E731
    (retired / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
        "PreToolUse": [{"matcher": "Read", "hooks": [line("read_outline.py")]}],
        "PostToolUse": [{"matcher": "Bash", "hooks": [line("trim_shell.py")]}]}}), encoding="utf-8")
    told = no_hook(retired)
    cases += [("a retired hook whose file a helper of the same name took over is told (brain, every Read refused a week)",
               len(told) == 1 and told[0].startswith("retired") and "read_outline.py" in told[0] and "PreToolUse" in told[0]),
              ("a hook that is one is not", not any("trim_shell" in f for f in told)),
              ("and ghm fix does not claim to mend it", remedy(told[0] if told else "retired")[0] is False)]
    guard = tmp / "guarded"
    (guard / ".claude").mkdir(parents=True)
    (guard / ".claude" / "preset.txt").write_text("spark-long\n", encoding="utf-8")
    deaf = "disarmed    cut_ask.py cannot refuse Monitor, PowerShell at PreToolUse"
    mends = remedy(deaf, guard)
    cases += [("a disarmed guard the preset does not install names its own installer, not the preset (it never mended it)",
               mends[0] is False and mends[1].endswith('cut.ask/install.py" {ws}') and mends[1].startswith('python -B "')),
              ("and one with no record is left to ghm fit", remedy(deaf, tmp / "aged")[1].startswith("ghm fit"))]
    cases += [("blob_id is git's own name for the bytes", blob_id(b"print('x')\n") == "4b5d2cb5f374cc5e66de7a2ebdf35ff1d210654f")]
    (aged / "loadout").mkdir()
    for text in ("v1", "v2"):
        (aged / "loadout" / "a.py").write_bytes((text + "\n").encode())   # bytes: --crlf turns write_text into \r\n, and the ids below are of \n
        for args in (["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", text]):
            subprocess.run(["git", *args], cwd=aged, capture_output=True)
    held = past_copies(aged)
    cases += [("every version a checkout's history holds is a past copy", {blob_id(b"v1\n"), blob_id(b"v2\n")} <= held
               and blob_id(b"v3\n") not in held and (aged / ".git" / PAST).is_file())]
    (aged / "loadout" / "b.py").write_bytes(b"b\n")
    for args in (["add", "-A"], ["mv", "loadout/a.py", "loadout/c.py"],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "moved"]):
        subprocess.run(["git", *args], cwd=aged, capture_output=True)
    past_copies.cache_clear()
    cases += [("a copy that is an old version of its own file, through a rename, is behind",
               old_version(aged / "loadout" / "c.py", b"v1\n", aged)),
              ("one that is an old version of another file is not (it would be `unruled` to ghm upstream)",
               not old_version(aged / "loadout" / "b.py", b"v1\n", aged)),
              ("nor one no version ever held", not old_version(aged / "loadout" / "c.py", b"v3\n", aged))]
    ws, old = tmp / "behindws", b"# an older GithubMaster copy\n"
    (ws / ".claude" / "hooks").mkdir(parents=True)
    (ws / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
    (ws / ".claude" / "hooks" / "switchboard.py").write_bytes(old)
    (ws / ".claude" / "hooks" / "fractal.py").write_bytes(b"# a local edit\n")
    real = globals()["old_version"]
    globals()["old_version"] = lambda source, data, root=None: blob_id(data) == blob_id(old)   # GithubMaster's own walk: a second
    try:
        found = faults(ws)
    finally:
        globals()["old_version"] = real
    cases += [("a copy that is an older GithubMaster version is one `behind` line with the upstream command, not `differs`",
               any(f.startswith("behind") and "switchboard.py" in f and "ghm upstream" in f for f in found)
               and not any(f.startswith("differs") and "switchboard.py" in f for f in found)),
              ("a copy no version of GithubMaster ever held still differs", any(f.startswith("differs") and "fractal.py" in f for f in found))]
    kept = tmp / "kept"
    kept.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=kept, capture_output=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "x"], cwd=kept, capture_output=True)
    key = checkup_key(kept)
    checkup_keep(kept, key, ["map         a fault"], now=5000.0)
    (kept / "new.py").write_text("x = 1\n", encoding="utf-8")
    cases += [("the checkup's lines are replayed at a start with nothing changed", checkup_said(kept, key, now=5060.0) == ["map         a fault"]),
              ("never past CHECKUP_AGE", checkup_said(kept, key, now=5000.0 + CHECKUP_AGE + 1) is None),
              ("and a new file is a new key, so the checkup runs again", bool(key) and checkup_key(kept) != key)]
    return cases


def lost_starts(ws: Path) -> list[tuple]:
    """half_wired() on two real pieces of the stack `handoff`, as (what, told) cases: their start entries gone, then each
    way an owner or a list may hold them elsewhere."""
    (ws / "config").mkdir(parents=True)
    (ws / "config/stack.txt").write_text("handoff\n", encoding="utf-8")
    for piece in ("savepoint.autosave", "packet.state"):
        apply.settings_merge.piece(apply.settings_merge.find_piece(piece) / "install.py").install(ws)
    settings, hooks = ws / ".claude/settings.json", ws / ".claude/hooks"
    said, cases = lambda: half_wired(ws, runners(ws)), []
    cases.append((f"two pieces as installed are whole: {said()}", not said()))
    held = json.loads(settings.read_text(encoding="utf-8"))
    starts = [hook["command"] for group in held["hooks"].pop("SessionStart") for hook in group["hooks"]]
    settings.write_text(json.dumps(held), encoding="utf-8")
    lines = [line for line in faults(ws) if "SessionStart" in line]
    cases.append((f"a start entry gone is a fault ghm fix mends, with the installer that puts it back: {lines}", len(starts) == len(lines) == 2 and all(
        line.startswith("not run     " + name) and piece in line and remedy(line, ws) == (True, "ghm apply {ws}")
        for line, name, piece in zip(lines, ("savepoint_autosave.py", "state_packet.py"), ("savepoint.autosave/install.py", "packet.state/install.py")))))
    slots = [{"id": f"SessionStart:{n}", "event": "SessionStart", "command": command, "mode": "off"} for n, command in enumerate(starts)]
    for what, place, text in (("the start list", ws / ".claude/startpack.txt", "\n".join(starts)), ("a slot switched off", ws / ".claude/switchboard.json", json.dumps({"slots": slots})),
                              ("the kept list", hooks / "kept-local.txt", "savepoint_autosave.py 0 mine\nstate_packet.py 0 mine\n")):
        place.write_text(text, encoding="utf-8")
        cases.append((f"a start entry gone that {what} holds is no fault: {said()}", not said()))
        place.unlink()
    held["hooks"] = {}
    (ws / "config/stack.txt").write_text("", encoding="utf-8")
    settings.write_text(json.dumps(held), encoding="utf-8")
    return cases + [("a piece the workspace does not record is not asked", not said())]


def selftest() -> int:
    """selftest_all() with no GIT_* in the environment: a commit's hook sets GIT_DIR, GIT_INDEX_FILE and the like, and
    every throwaway repository below then wrote into that one. GithubMaster kept a branch `tree` at a commit `x` and a
    worktree of a temp folder from it (2026-12-31): the init, commit and `worktree add -b tree` of selftest_all()."""
    hidden = {name: os.environ.pop(name) for name in list(os.environ) if name.startswith("GIT_")}
    try:
        return selftest_all()
    finally:
        os.environ.update(hidden)


def selftest_all() -> int:
    """What a session start is told about the same faults, start after start. The faults are made up: this
    tests the telling, not the examining. Then settings_shape() on made-up settings."""
    import tempfile
    problems = []
    import ghmGHM
    with tempfile.TemporaryDirectory(prefix="doctor-standin-") as tmp:      # the real maker's own files, then a real program
        ghmGHM.stand_ins(Path(tmp))
        lent = [path.name for path in sorted(Path(tmp).iterdir()) if not does_nothing(str(path))]
        problems += [f"ghmGHM.stand_ins' own files were taken for real programs: {lent}"] * bool(lent)
        (Path(tmp) / "real").write_text("#!/bin/sh\nexit 0\n" + "#" * 80 + "\necho ran\n", encoding="utf-8", newline="\n")
        (Path(tmp) / "short").write_text('#!/bin/sh\nexec "$@"\n', encoding="utf-8", newline="\n")
        problems += [f"a program that is no stand-in was waved through: {name}" for name in ("real", "short", "absent")
                     if does_nothing(str(Path(tmp) / name))]
    good = '{"permissions": {"deny": ["Edit(x)", "WebFetch"]}, "hooks": {"SessionEnd": []}}'
    two = '{"hooks": {"SessionEnd": [], "Stop": [], "SessionEnd": []}}'
    core = '{"permissions": {"deny": ["Grep", "Task", "Bash(rm -rf*)"]}}'
    problems += ["a clean folder was called occupied"] * bool(occupied_says([]))
    problems += ["with nobody else there, the session was sent away from its folder"] * (
        "worktree" in occupied_says([" M a.py"]) or "ANOTHER SESSION WROTE HERE 3 MIN" not in occupied_says([" M a.py"], 3))
    with tempfile.TemporaryDirectory() as rows:
        mine, theirs = Path(rows) / "a.jsonl", Path(rows) / "b.jsonl"
        mine.write_text("{}")
        alone = neighbour({"transcript_path": str(mine)})
        theirs.write_text("{}")
        beside, later = neighbour({"transcript_path": str(mine)}), neighbour({"transcript_path": str(mine)}, time.time() + 3600)
        problems += [f"another session at work here was misjudged: {alone} {beside} {later}"] * ((alone, beside, later) != (None, 0, None))
    problems += ["uncommitted work is not told as possibly another session's"] * (
        "ALREADY HOLDS UNCOMMITTED WORK (2 files, first: a.py)" not in occupied_says([" M a.py", "?? b.py"]))
    fresh = occupied_says([" M README.md", "?? .claude/", "?? config/"])
    problems += ["pieces installed and never committed are told as another session's work, or with no commit command"] * (
        "ALREADY HOLDS" in fresh or "git add -A && git commit" not in fresh)
    problems += ["settings_shape told a fault in good settings"] * bool(settings_shape(good))
    problems += ["settings_shape missed a key named twice"] * ("'SessionEnd' twice" not in "".join(settings_shape(two)))
    problems += ["settings_shape missed denied core tools"] * ("denies Grep, Task:" not in "".join(settings_shape(core)))
    problems += ["settings_shape called --no-agents a fault"] * bool(settings_shape('{"permissions": {"deny": ["Task", "Agent"]}}'))
    problems += ["settings_shape failed on text that does not parse"] * bool(settings_shape("{"))
    listed = with_start_list(Path("/nowhere"), {"model": "x", "hooks": {"Stop": []}})
    problems += [f"a start list lost the settings around it: {listed}"] * (not isinstance(listed, dict) or listed.get("model") != "x")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / ".claude").mkdir()
        (Path(tmp) / ".claude" / "startpack.txt").write_text("python x.py\n", encoding="utf-8")
        runs_it = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python cache_startpack.py --hook"}]}]}}
        (Path(tmp) / ".claude" / "settings.json").write_text(json.dumps(runs_it), encoding="utf-8")
        listed = with_start_list(Path(tmp), runs_it)
        problems += [f"the start list's own lines are not read as start hooks: {listed}"] * ("python x.py" not in json.dumps(listed))
        (Path(tmp) / ".claude" / "settings.local.json").write_text("[1]", encoding="utf-8")
        problems += ["a settings.local.json that is a list was not left alone"] * bool(untwin(Path(tmp)))
    lost = Path(tempfile.gettempdir()) / "ghm-no-such-folder"
    problems += ["a folder that is not there was not told as that, with a next step of its own"] * (
        [line.split()[0:2] for line in faults(lost)] != [["no", "folder"]] or "ghm ready" in "".join(map(str, remedy(faults(lost)[0]))))
    # what an installer copies elsewhere, or nowhere, is never "missing": every name in these lists is a file that ships
    gone = sorted(name for name in (set(ELSEWHERE) | STAYS) if name not in SHIPPED)
    problems += [f"ELSEWHERE or STAYS names a file no piece ships: {gone}"] * bool(gone)
    problems += ["wired_by named no installer for a piece that has one"] * ("install.py" not in wired_by(SHIPPED["cache_keep.py"]))
    problems += ["wired_by named an installer for a file with none"] * bool(wired_by(Path(__file__)))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo, plain = Path(tmp) / "repo", Path(tmp) / "plain"
        repo.mkdir()
        plain.mkdir()
        for args in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "x"],
                     ["worktree", "add", "-q", str(repo / "tree"), "-b", "tree"]):
            subprocess.run(["git", *args], cwd=repo, capture_output=True)
        a, b, c = "map         x is on disk and not in PIECES.md", "tool        RTK is off", "broken      a hook runs y.py, which is not there"
        alarm = "before other work"          # the order to tell the owner, whatever this PC calls them

        def told(where: Path, found: list, session: str, source: str, at: float) -> str:
            return report(where, found, {"session_id": session, "source": source}, now=at)

        first = told(repo, [a, b], "one", "startup", 1000)
        again = told(repo, [a, b], "two", "startup", 1060)
        cases = [("the first session to start is told both faults, and to tell the owner", alarm in first and a in first and b in first),
                 ("the next session is not told to tell the owner again", alarm not in again),
                 ("it is told in one line that faults are known, and how to list them", again.count("\n") == 0 and "2" in again and "doctorGHM.py" in again),
                 ("a resumed session is told nothing about faults already told", told(repo, [a, b], "two", "resume", 1120) == "")]
        new = told(repo, [a, b, c], "two", "resume", 1180)
        cases += [("a new fault is told at once, even on a resume", alarm in new and c in new),
                  ("and the known ones are not listed again with it", a not in new and b not in new and "2" in new),
                  ("a worktree shares what its repository was told", alarm not in told(repo / "tree", [a], "three", "startup", 1240)),
                  ("no fault, nothing said", told(repo, [], "four", "startup", 1300) == ""),
                  ("a fault still there a day later is told again", alarm in told(repo, [a], "five", "startup", 1000 + REMIND + 1)),
                  ("a folder that is not a git repository is told every time", alarm in told(plain, [a], "six", "startup", 1000)
                   and alarm in told(plain, [a], "seven", "startup", 1060))]
        (repo / "config").mkdir()
        (repo / "config" / "night.txt").write_text("# jobs\nrent | 30 | python x.py\nslow job | 1 | python y.py\ngone | 5 | nothere\n"
                                                   "mended | 5 | python z.py\n", encoding="utf-8")
        cases += [("night jobs that never ran are no fault", night_faults(repo) == [])]
        (repo / ".git" / "ghm-night").mkdir()
        (repo / ".git" / "ghm-night" / "log.txt").write_text("".join(f"2026-12-0{day} {row}\n" for day, row in (
            (1, "rent ok 0.1"), (1, "mended fail:2 0.1"), (2, "rent fail:3 0.1"), (2, "slow job timeout 1.0"), (2, "gone error 0.0"),
            (2, "mended ok 0.1"), (2, "taken-out fail:1 0.1"))), encoding="utf-8")
        nights = night_faults(repo)
        cases += [("each night job whose last run went wrong is told, and why", [line.split("`")[1] for line in nights] == ["rent", "slow job", "gone"]
                   and "exit 3" in nights[0] and "out of time" in nights[1] and "could not start" in nights[2])]
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        cases += [("a night job counts as run only where sleep.runner is wired", "python x.py" not in runners(repo, servers=False))]
        (repo / ".claude" / "settings.json").write_text('{"hooks": {"SessionEnd": [{"hooks": [{"command": "python .claude/hooks/sleep_runner.py"}]}]}}',
                                                        encoding="utf-8")
        cases += [("and there it does", "python x.py" in runners(repo, servers=False))]
        startless = Path(tmp) / "startless"
        for name, text in (("config/stack.txt", "handoff\n"), (".claude/settings.json", "{}")):
            (startless / name).parent.mkdir(parents=True, exist_ok=True)
            (startless / name).write_text(text, encoding="utf-8")
        blind = [fault for fault in faults(startless) if "runs this doctor" in fault]
        (startless / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": f'python -B "{(G / "doctorGHM.py").as_posix()}" --start "$CLAUDE_PROJECT_DIR"', "timeout": 1800}]}]}}), encoding="utf-8")
        cases += [("a stack whose start hooks are gone is a fault ghm fix mends, and one that has the doctor's is not",
                   len(blind) == 1 and remedy(blind[0])[0] and not any("runs this doctor" in fault for fault in faults(startless)))]
        (repo / "loadout").mkdir()
        (repo / "loadout" / "doctorGHM.py").write_text("", encoding="utf-8")
        cases += [("a GHM copy is pointed at its own loadout/, never at another checkout's whole path",
                   tool_path(repo, "doctorGHM.py") == "loadout/doctorGHM.py" and tool_path(plain, "doctorGHM.py") == (G / "doctorGHM.py").as_posix())]
        gone = (Path(tmp) / "moved" / "doctorGHM.py").as_posix()     # a whole path, as doctor.base writes one
        (plain / ".claude").mkdir()
        (plain / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": f'python -B "{gone}" --start "$CLAUDE_PROJECT_DIR"', "timeout": 1800}]}]}}), encoding="utf-8")
        mine, drifted = Path(tmp) / "mine" / "session_guard.py", Path(tmp) / "drifted" / "session_guard.py"
        for file, text in ((mine, '"""The workspace\'s own start hook."""\n'), (drifted, (G / RENAMED["session_guard.py"]).read_text(encoding="utf-8") + "#\n")):
            file.parent.mkdir()
            file.write_text(text, encoding="utf-8")
        cases += [("a workspace's own file under a renamed copy's name is not called a drifted copy",
                   not ours(mine, G / RENAMED["session_guard.py"]) and ours(drifted, G / RENAMED["session_guard.py"]))]
        cases += [("a hook that names a file by its whole path, and the file is gone, is broken",
                   any(gone in fault and fault.startswith("broken") for fault in faults(plain)))]
        (plain / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "http", "url": "http://127.0.0.1:8766/hook/stop", "timeout": 1800}, {"type": "http"}]}]}}), encoding="utf-8")
        said = [fault for fault in faults(plain) if "is not a command" in fault]
        cases += [("an http hook with a url is a hook; one with no url is broken",
                   len(said) == 1 and "8766" not in said[0])]
        start = lambda path: {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": f'python -S -B "{path}"', "timeout": 1800}]}]}}  # noqa: E731
        (plain / ".claude" / "settings.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/loadout/kits/x/x.y/fractal.py")), encoding="utf-8")
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")), encoding="utf-8")
        both = twice(plain, json.loads((plain / ".claude" / "settings.json").read_text()), home=Path(tmp))
        cases += [("a script run from settings.json and again from settings.local.json is twice",
                   both == [("SessionStart", "*", "fractal.py", ".claude/settings.local.json")])]
        twin_and_own = start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")
        twin_and_own["hooks"]["SessionStart"][0]["hooks"].append({"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/own.py"'})
        twin_and_own["hooks"]["Stop"] = [{"hooks": [{"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py"'}]}]
        twin_and_own["env"] = {"KEEP": "1"}
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(twin_and_own), encoding="utf-8")
        gone_now = untwin(plain)
        after = json.loads((plain / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
        cases += [("a session start takes a twin out of settings.local.json", gone_now == ["SessionStart fractal.py"]),
                  ("and keeps the local file's own hooks, its env, and the same script on another event",
                   [h["command"] for h in after["hooks"]["SessionStart"][0]["hooks"]] == ['python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/own.py"']
                   and after["env"] == {"KEEP": "1"} and "Stop" in after["hooks"]),
                  ("and keeps the old file beside it", (plain / ".claude" / "settings.local.json.bak").is_file()),
                  ("and the next start finds nothing to take out", untwin(plain) == []),
                  ("so the doctor tells no twin after it", twice(plain, json.loads((plain / ".claude" / "settings.json").read_text()), home=Path(tmp)) == [])]
        for at, body in (("loadout/kits/x/x.y/fractal.py", "import sys\nprint('the map')\nsys.exit(0)\n"),
                         (".claude/hooks/fractal.py", "import os\nos.system('my own thing')\n")):
            (plain / at).parent.mkdir(parents=True, exist_ok=True)
            (plain / at).write_text(body, encoding="utf-8")
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")), encoding="utf-8")
        cases += [("the owner's own script under the same file name is not a twin", untwin(plain) == [])]
        (plain / ".claude" / "hooks" / "fractal.py").write_text("import sys\nprint('the older map')\nsys.exit(0)\n", encoding="utf-8")
        cases += [("an older copy of the same script is", untwin(plain) == ["SessionStart fractal.py"])]
        only_twins = start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")
        pruned, dropped = prune(only_twins, hook_keys(json.loads((plain / ".claude" / "settings.json").read_text())))
        cases += [("a local file of twins only is left with no hooks key at all", "hooks" not in pruned and dropped == ["SessionStart fractal.py"])]
        kept_settings = (plain / ".claude" / "settings.json").read_text(encoding="utf-8")
        (plain / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [   # 2026-12-18
            {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run SessionStart'}]}]}}), encoding="utf-8")
        (plain / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"event": "SessionStart", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/loadout/doctorGHM.py" --start x'}]}), encoding="utf-8")
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/loadout/doctorGHM.py")), encoding="utf-8")
        cases += [("a twin of a switchboard slot is taken out too", untwin(plain) == ["SessionStart doctorGHM.py"]
                   and twice(plain, through_board(plain, json.loads((plain / ".claude" / "settings.json").read_text())), home=Path(tmp)) == [])]
        (plain / ".claude" / "switchboard.json").unlink()
        (plain / ".claude" / "settings.json").write_text(kept_settings, encoding="utf-8")
        (repo / ".claude").mkdir(exist_ok=True)
        (repo / ".claude" / "settings.json").write_text((plain / ".claude" / "settings.json").read_text(), encoding="utf-8")
        (repo / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")), encoding="utf-8")
        subprocess.run(["git", "add", "-f", ".claude/settings.local.json"], cwd=repo, capture_output=True)
        cases += [("a settings.local.json git tracks is the repo's own: never changed", untwin(repo) == [])]
        cases += [("a folder with no stack and no preset is not told to run ghm apply, which refuses there", remedy(
            "no limit    1 hooks have no time limit", Path(tmp) / "no such folder")[0] is False and remedy("no limit    1 hooks")[0] is True)]
        cases += [("a graph behind names the command that rebuilds it, and fix leaves it to the owner", remedy(
            "tool        the code graph is missing, or a commit newer than it changed code") == (False, "graphify update {ws} --force"))]
        deck = Path(tmp) / "deck"                      # the hooks behind a switchboard: a twin of a slot runs twice too
        (deck / ".claude").mkdir(parents=True)
        (deck / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run Stop'}]}]}}), encoding="utf-8")
        (deck / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"id": "Stop:slotted", "event": "Stop", "matcher": "", "mode": "on", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/slotted.py"'}]}), encoding="utf-8")
        (deck / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": 'python -B "/elsewhere/hooks/slotted.py"'}]}]}}), encoding="utf-8")
        cases += [("a twin of a switchboard slot is told", [key[:3] for key in twice(deck, json.loads((deck / ".claude" / "settings.json").read_text()), home=Path(tmp) / "nobody")]
                   == [("Stop", "*", "slotted.py")]),
                  ("and a session start takes it out of settings.local.json", untwin(deck) == ["Stop slotted.py"])]
        boarded = Path(tmp) / "boarded"                     # settings.json hands SessionStart to a switchboard slot
        (boarded / ".claude").mkdir(parents=True)
        (boarded / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command",
            "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run SessionStart'}]}]}}), encoding="utf-8")
        (boarded / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [{"id": "SessionStart:fractal",
            "event": "SessionStart", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py"', "mode": "on"}]}), encoding="utf-8")
        (boarded / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")), encoding="utf-8")
        cases += [("a twin of a switchboard slot is taken out of settings.local.json (2026-12-18: 7 ran twice)",
                   untwin(boarded) == ["SessionStart fractal.py"])]
        packed = Path(tmp) / "packed"      # a start-list line with a matcher: `@compact` is the start's source
        (packed / ".claude").mkdir(parents=True)
        (packed / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command",
            "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_startpack.py" --hook'}]}]}}), encoding="utf-8")
        (packed / ".claude" / "startpack.txt").write_text('@compact python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/keep.py" --after\n', encoding="utf-8")
        (packed / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": {"SessionStart": [{"matcher": "compact", "hooks": [
            {"type": "command", "command": 'python -B "/elsewhere/hooks/keep.py" --after'}]}]}}), encoding="utf-8")
        listed = with_start_list(packed, json.loads((packed / ".claude" / "settings.json").read_text()))
        cases += [("a start-list line keeps its @matcher when read as a hook (an `@compact` twin went unseen 12 days, 2026-12-31)",
                   ("SessionStart", "compact", "keep.py") in hook_keys(listed) and ("SessionStart", "*", "keep.py") not in hook_keys(listed)),
                  ("and its settings.local.json twin under that matcher is told", [key[:3] for key in twice(packed, listed, home=Path(tmp) / "nobody")]
                   == [("SessionStart", "compact", "keep.py")]),
                  ("and a session start takes it out", untwin(packed) == ["SessionStart keep.py"])]
        cmd = lambda text: [{"type": "command", "command": text}]  # noqa: E731
        (Path(tmp) / "bad.py").write_text("def (:\n", encoding="utf-8")
        cases += [("a hook that starts a program that is not there is broken, also behind an environment word",
                   len(dead_hooks(cmd("pythonn -B x.py") + cmd("FOO=1 pythonn x"), [])) == 1),
                  ("a path, a variable, a shell word, python or a readyGHM program is not judged",
                   dead_hooks(cmd("/opt/x.sh a") + cmd('"$CLAUDE_PROJECT_DIR/x.sh"') + cmd("echo hi") + cmd("python x.py") + cmd("rtk hook"), []) == []),
                  ("a hook file that does not parse is broken", len(dead_hooks([], [Path(tmp) / "bad.py"])) == 1)]
        (plain / ".claude" / "preset.txt").write_text("no-such-preset\n[]\n", encoding="utf-8")
        cases += [("a preset.txt that names no preset file is a fault", any(f.startswith("preset") for f in preset_fault(plain)))]
        (plain / ".claude" / "preset.txt").write_text("lean-long\n[]\n", encoding="utf-8")
        cases += [("a preset.txt that names one preset file is not", preset_fault(plain) == [])]
        (repo / ".claude" / "preset.txt").write_text("lean-talk\n[]\n", encoding="utf-8")
        cases += [("no cloud: the receipt is not asked for", cloud_fault(repo, remote=False) == []),
                  ("a cloud session with no receipt is told the setup did not run", any("no receipt" in f for f in cloud_fault(repo, remote=True))),
                  ("a cloud session with no receipt is told where the environment is picked, and what runs the setup now",
                   all("Project settings" in f and "cloudGHM.py {ws}/.." in remedy(f)[1] for f in cloud_fault(repo, remote=True)))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-long", "told": "PRESET NOT FOUND", "failed": ["rtk (cargo)"]}), encoding="utf-8")
        said_now = cloud_fault(repo, remote=True)
        cases += [("a receipt with another preset than preset.txt's is told", any("applied lean-long" in f and "lean-talk" in f for f in said_now)),
                  ("a failed setup step is told", any("rtk (cargo)" in f for f in said_now))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-talk", "failed": [], "cut": "graphify MCP"}), encoding="utf-8")
        cases += [("a setup cut during a step is told with the step", any("cut during" in f and "graphify MCP" in f for f in cloud_fault(repo, remote=True)))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-talk", "failed": ["rtk (cargo)"],
                                                                 "why": {"rtk (cargo)": "no cargo"}}), encoding="utf-8")
        cases += [("a failed step's reason is told", any("rtk (cargo) (no cargo)" in f for f in cloud_fault(repo, remote=True)))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "frugal", "failed": [], "head": "0" * 40}), encoding="utf-8")
        said_old = cloud_fault(repo, remote=True)
        cases += [("a setup run on an older checkout is told so, with the fix line",
                   any("older checkout" in f and "cloudGHM.py ." in f for f in said_old) if (repo / ".git").exists() else True)]
        ran: list = []
        (repo / "loadout").mkdir(exist_ok=True)
        (repo / "loadout" / "cloudGHM.py").write_text("", encoding="utf-8")
        (repo / "tree" / "loadout").mkdir(parents=True, exist_ok=True)
        (repo / "tree" / "loadout" / "cloudGHM.py").write_text("", encoding="utf-8")
        cases += [("a linked worktree never runs the setup again (its commit is not the workspace's)",
                   catch_up(repo / "tree", remote=True, run=ran.append) == "" and not ran)]
        first, second = catch_up(repo, remote=True, run=ran.append), catch_up(repo, remote=True, run=ran.append)
        cases += [("a setup run on an older commit is run again once, in the background",
                   ("older commit" in first and second == "" and len(ran) == 1 and str(repo.resolve().parent) in ran[0])
                   if (repo / ".git").exists() else True),
                  ("no cloud: the setup is never run again", catch_up(repo, remote=False, run=ran.append) == "")]
        (shared(repo) / "cloudGHM.catchup").unlink(missing_ok=True)
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-talk", "failed": []}), encoding="utf-8")
        cases += [("a good receipt is silent", cloud_fault(repo, remote=True) == []),
                  ("a worktree reads its repository's receipt", cloud_fault(repo / "tree", remote=True) == [] if (repo / "tree" / ".git").exists() else True)]
        cases += selftest_more(Path(tmp))
        (plain / ".claude" / "preset.txt").unlink()
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/other.py")), encoding="utf-8")
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/loadout/kits/x/x.y/fractal.py")), encoding="utf-8")
        cases += [("an identical command in both files runs once, so is not twice", twice(plain, json.loads((plain / ".claude" / "settings.json").read_text()), home=Path(tmp)) == [])]
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/other.py")), encoding="utf-8")
        cases += [("two different scripts are not twice", twice(plain, json.loads((plain / ".claude" / "settings.json").read_text()), home=Path(tmp)) == [])]
        behind = Path(tmp) / "behind" / ".claude"        # settings.json names only the two runners (2026-12-18: 25 twins stayed)
        behind.mkdir(parents=True)
        run = lambda *lines: {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": line}]} for line in lines]}}  # noqa: E731
        (behind / "settings.json").write_text(json.dumps(run(
            'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run SessionStart',
            'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_startpack.py" --hook')), encoding="utf-8")
        (behind / "switchboard.json").write_text(json.dumps({"slots": [
            {"event": "SessionStart", "command": 'python -B "$CLAUDE_PROJECT_DIR/loadout/slot_twin.py"'},
            {"event": "SessionStart", "command": 'python -B "$CLAUDE_PROJECT_DIR/loadout/off_twin.py"', "mode": "off"}]}), encoding="utf-8")
        (behind / "startpack.txt").write_text('first python -B "$CLAUDE_PROJECT_DIR/loadout/list_twin.py" --start\n', encoding="utf-8")
        (behind / "settings.local.json").write_text(json.dumps(run(*(
            f'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}.py"' for name in ("slot_twin", "list_twin", "off_twin", "own")))), encoding="utf-8")
        told = {key[2] for key in twice(behind.parent, json.loads((behind / "settings.json").read_text()), home=Path(tmp))}
        gone_behind = untwin(behind.parent)
        left = (behind / "settings.local.json").read_text(encoding="utf-8")
        cases += [("a twin of a switchboard slot or a start-list line is told as twice", told == {"slot_twin.py", "list_twin.py"}),
                  ("and a start takes those out, not a slot switched off or its own hook",
                   len(gone_behind) == 2 and "slot_twin" not in left and "list_twin" not in left and "off_twin" in left and "own.py" in left)]
        cases += [("hooks left on: no fault says they are off", not any(f.startswith("off") for f in faults(plain)))]
        (plain / ".claude" / "settings.local.json").write_text('﻿{"disableAllHooks": true}\r\n', encoding="utf-8")
        cases += [("disableAllHooks in settings.local.json is a fault, so the doctor cannot say ALIVE",
                   any(f.startswith("off") and "settings.local.json" in f for f in faults(plain)))]
        (plain / ".claude" / "settings.local.json").unlink()
        (Path(tmp) / ".claude").mkdir(exist_ok=True)
        (Path(tmp) / ".claude" / "settings.json").write_text('{"disableAllHooks": true}', encoding="utf-8")
        cases += [("disableAllHooks in the user's own settings is a fault too", any("settings.json" in f for f in hooks_off(plain, home=Path(tmp)))),
                  ("disableAllHooks false is no fault", not hooks_off(repo, home=repo))]
        hooks, name = repo / ".claude" / "hooks", next(iter(sorted(SHIPPED)))
        hooks.mkdir(parents=True)
        (hooks / name).write_text("old", encoding="utf-8")
        (hooks / "kept.py").write_text("old", encoding="utf-8")
        put = refresh(repo)
        (hooks / name).write_text("old", encoding="utf-8")
        subprocess.run(["git", "add", "-f", f".claude/hooks/{name}"], cwd=repo, capture_output=True)
        cases += [("a carried hook copy that differs is put back from GithubMaster", put == [name]),
                  ("a file GithubMaster does not ship is left alone", (hooks / "kept.py").read_text(encoding="utf-8") == "old"),
                  ("a tracked copy is never changed", refresh(repo) == [] and (hooks / name).read_text(encoding="utf-8") == "old")]
        (hooks / "uses_the_kit.py").write_text("import hookkit\n", encoding="utf-8")
        (hooks / KIT).write_bytes(SHIPPED[KIT].read_bytes()[:9000])
        cut, mended = [f for f in faults(repo) if KIT in f], refresh(repo)
        (hooks / KIT).unlink()
        gone = [f for f in faults(repo) if f.startswith("missing") and KIT in f]
        (hooks / "switchboard.py").write_text("# an older one\n", encoding="utf-8")
        deaf = refresh(repo)
        for fresh_copy in deaf:
            (hooks / fresh_copy).unlink()
        (hooks / "uses_the_kit.py").unlink()
        cases += [("an older switchboard is put back without its ears", sorted(set(deaf) & {"switchboard.py", "ears.py"}) == ["ears.py", "switchboard.py"])]
        cases += [("a shared hookkit.py cut short is told, and put back", len(cut) == 1 and cut[0].startswith("differs") and mended == [KIT]),
                  ("a hookkit.py that hooks import and is not there is told", len(gone) == 1),
                  ("no hook imports it: its absence is no fault", not [f for f in faults(repo) if KIT in f])]
        (repo / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        differs = lambda: [f for f in faults(repo) if f.startswith("differs") and name in f]
        plain_differs = differs()
        (hooks / "kept-local.txt").write_text(f"# kept\n{name} {fingerprint(SHIPPED[name])} owner's ruling\n", encoding="utf-8")
        kept_now = differs()
        (hooks / "kept-local.txt").write_text(f"{name} 000000000000 merged from an older copy\n", encoding="utf-8")
        stale = differs()
        (hooks / name).unlink()
        (hooks / name).write_text("old", encoding="utf-8")
        subprocess.run(["git", "rm", "-q", "--cached", f".claude/hooks/{name}"], cwd=repo, capture_output=True)
        cases += [("a copy that differs is told", len(plain_differs) == 1),
                  ("a copy kept on purpose, merged from GithubMaster's copy now, is not told", kept_now == []),
                  ("a kept copy merged from an older GithubMaster copy is told to merge the newer one", len(stale) == 1 and "older" in stale[0] and "ghm upstream" in remedy(stale[0])[1]),
                  ("a kept copy is never put back, even untracked", refresh(repo) == [] and (hooks / name).read_text(encoding="utf-8") == "old")]
        (Path(tmp) / "holds").mkdir()
        git(Path(tmp) / "holds", ("init", "-q"))
        cases.append(("a repo in which git holds no job says nothing of one", held_jobs(Path(tmp) / "holds") == ""))
        row = json.dumps({"job": "j", "state": "waits", "since": 1, "due": 9e9, "baton": {"next": "you", "say": "Keep it?"}})
        blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], input=row, cwd=Path(tmp) / "holds", capture_output=True, text=True).stdout.strip()
        tree = subprocess.run(["git", "mktree"], input=f"100644 blob {blob}\tj.json\n".encode(), cwd=Path(tmp) / "holds", capture_output=True).stdout.decode().strip()      # bytes: as text, Windows' name is "j.json\r"
        made = git(Path(tmp) / "holds", ("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit-tree", tree, "-m", "you: j"))[0]
        git(Path(tmp) / "holds", ("update-ref", "refs/remotes/origin/baton-held", made))
        cases.append(("a job git holds for the owner is said, with its question", "1 waits for the owner's yes or no (Keep it?)" in held_jobs(Path(tmp) / "holds")))
        conf = Path(tmp) / "claude.json"
        served = {"projects": {repo.resolve().as_posix(): {"mcpServers": {"g": {"args": ["-m", "graphify.serve", "g.json"]}}}}}
        conf.write_text(json.dumps(served), encoding="utf-8")
        cases += [("a graph server ~/.claude.json starts for the folder runs graph_serve's job", user_servers(repo, conf) == " graph_serve"),
                  ("another folder's server does not", user_servers(plain, conf) == ""),
                  ("no ~/.claude.json is none", user_servers(repo, Path(tmp) / "none.json") == "")]
        serve = hooks / "graph_serve.py"
        serve.write_bytes(SHIPPED["graph_serve.py"].read_bytes())
        (repo / ".mcp.json").write_text('{"mcpServers": {"graphify": {"args": [".claude/hooks/graph_serve.py"]}}}', encoding="utf-8")
        run_by_mcp = unserved(repo) == [] and serve.is_file()
        (repo / ".mcp.json").write_text('{"mcpServers": {}}', encoding="utf-8")
        serve.write_text("edited", encoding="utf-8")
        edited = unserved(repo) == [] and serve.is_file()
        serve.write_bytes(SHIPPED["graph_serve.py"].read_bytes())
        subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "add", "-f", ".claude/hooks/graph_serve.py"],
                       cwd=repo, capture_output=True)     # the bench's machine turns line ends and refuses the add without these
        tracked_stays = unserved(repo) == [] and serve.is_file()
        subprocess.run(["git", "rm", "-q", "--cached", ".claude/hooks/graph_serve.py"], cwd=repo, capture_output=True)
        taken = unserved(repo) == ["graph_serve.py"] and not serve.exists()
        serve.write_bytes(SHIPPED["graph_serve.py"].read_bytes())          # a graph server ~/.claude.json starts for
        home, os.environ["HOME"] = os.environ.get("HOME"), str(Path(tmp) / "home")   # the folder runs graphify.serve,
        profile, os.environ["USERPROFILE"] = os.environ.get("USERPROFILE"), str(Path(tmp) / "home")   # Windows' home
        (Path(tmp) / "home").mkdir(exist_ok=True)                           # not this file
        (Path(tmp) / "home" / ".claude.json").write_text(json.dumps(served), encoding="utf-8")
        try:
            told_run = not any("graph_serve" in f for f in faults(repo))
            idle_taken = unserved(repo) == ["graph_serve.py"] and not serve.exists()
        finally:
            os.environ.pop("HOME") if home is None else os.environ.__setitem__("HOME", home)
            os.environ.pop("USERPROFILE") if profile is None else os.environ.__setitem__("USERPROFILE", profile)
        cases += [("a graph_serve.py whose job a ~/.claude.json graph server does is not told unrun", told_run),
                  ("and the idle copy is taken out: the server never runs the file", idle_taken)]
        inbox, kit = hooks / "obsidian_inbox.py", hooks / "memory_links.py"     # another preset's hook, and one a hook imports
        inbox.write_bytes(SHIPPED["obsidian_inbox.py"].read_bytes())
        kit.write_bytes(SHIPPED["memory_links.py"].read_bytes())
        (hooks / "uses_kit.py").write_text("import memory_links\n", encoding="utf-8")
        local = repo / ".claude" / "settings.local.json"
        local.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command":
                         'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/obsidian_inbox.py"'}]}]}}), encoding="utf-8")
        wired_stays = "obsidian_inbox.py" not in unserved(repo) and inbox.is_file()
        local.write_text("{}", encoding="utf-8")
        settling = unserved(repo, settled=600) == [] and inbox.is_file()      # changed just now: the session still runs it
        local.unlink()
        left_taken = "obsidian_inbox.py" in unserved(repo) and not inbox.exists()
        library_stays = kit.is_file()
        (hooks / "uses_kit.py").unlink()
        kit.unlink(missing_ok=True)
        cases += [("a hook another preset left, which a hook here runs, stays", wired_stays),
                  ("a hook another preset left, which nothing runs, is taken out", left_taken),
                  ("a hook the settings dropped a moment ago stays for the session that opened with it", settling),
                  ("a library another hook imports stays", library_stays)]
        (repo / ".claude" / "startpack.txt").write_text('# the start list\nfirst python -S -B "x/graph_map.py"\n', encoding="utf-8")
        unrun = "graph_map.py" not in runners(repo)        # no hook runs cache_startpack.py --hook yet
        local.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command":
                         'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_startpack.py" --hook'}]}]}}), encoding="utf-8")
        listed = "graph_map.py" in runners(repo) and "start list" not in startpack_commands(repo)
        (repo / ".claude" / "startpack.txt").unlink()
        local.unlink()
        cases += [("a start hook only startpack.txt lists is wired, a comment line is not", listed),
                  ("a start list no hook runs wires nothing", unrun)]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as twin_tmp:     # twins of a slot and of a list line
            twin = Path(twin_tmp)
            (twin / ".claude").mkdir()
            subprocess.run(["git", "init", "-q"], cwd=twin, capture_output=True)
            run_board = lambda event: {"hooks": [{"type": "command", "command": f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run {event}'}]}  # noqa: E731
            own = lambda script: {"hooks": [{"type": "command", "command": f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{script}"'}]}  # noqa: E731
            (twin / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
                "UserPromptSubmit": [run_board("UserPromptSubmit")], "SessionStart": [run_board("SessionStart")]}}), encoding="utf-8")
            (twin / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
                {"event": "UserPromptSubmit", "command": own("goal_line.py")["hooks"][0]["command"]},
                {"event": "SessionStart", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_startpack.py" --hook'}]}), encoding="utf-8")
            (twin / ".claude" / "startpack.txt").write_text(own("memory.py")["hooks"][0]["command"] + " --start\n", encoding="utf-8")
            (twin / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": {
                "UserPromptSubmit": [own("goal_line.py"), own("mine_only.py")], "SessionStart": [own("memory.py")]}}), encoding="utf-8")
            untwin(twin)
            left = (twin / ".claude" / "settings.local.json").read_text(encoding="utf-8")
            cases += [("a local twin of a switchboard slot and of a start-list line is taken out, a hook of its own stays",
                       "goal_line.py" not in left and "memory.py" not in left and "mine_only.py" in left)]
        cases += [("a graph_serve.py .mcp.json runs stays", run_by_mcp),
                  ("an edited graph_serve.py stays", edited),
                  ("a tracked graph_serve.py stays", tracked_stays),
                  ("a carried graph_serve.py nothing runs is taken out, and the 'not run' fault with it",
                   taken and not any("graph_serve" in f for f in faults(repo)))]
        desk, asked = Path(tmp) / "desk", ("cache_twins.py", "spend_attrib.py", "edges.py")     # a command, a hook, a command nobody chose
        (desk / ".claude/hooks").mkdir(parents=True)
        (desk / "config").mkdir()
        (desk / ".claude/settings.json").write_text("{}", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=desk, capture_output=True)
        for name in (*asked, KIT):      # what hooks import comes with them
            shutil.copyfile(SHIPPED[name], desk / ".claude/hooks" / name)
        (desk / apply.RECORD).write_text("with cache.twins\nwith spend.attrib\n", encoding="utf-8")
        told, out = " ".join(faults(desk)), unserved(desk)
        cases += [("a command the recorded stack brings is no fault and stays", "cache_twins.py" not in told and "cache_twins.py" not in out),
                  ("a hook of a recorded piece that nothing runs is still told", "not run     spend_attrib.py" in told),
                  ("a command no recorded piece brings is still taken out", "edges.py" in out)]
        subprocess.run([sys.executable, "-B", str(G / "kits/limit/situations/situations.router/install.py"), str(desk)], capture_output=True)
        (desk / apply.RECORD).write_text("with situations.router\n", encoding="utf-8")
        cases += [("a piece whose files sit in a folder of their own is not missing them", not [f for f in faults(desk) if f.startswith("missing")])]
        board = Path(tmp) / "board"
        (board / ".claude").mkdir(parents=True)
        entry = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run Stop'}]}]}}
        slot = {"id": "Stop:a", "event": "Stop", "matcher": "", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/a.py"', "mode": "on"}

        def slots(*made: dict) -> str:
            (board / ".claude" / "switchboard.json").write_text(json.dumps({"slots": list(made)}), encoding="utf-8")
            return json.dumps(through_board(board, entry)["hooks"])
        cases += [("a hook a switchboard slot runs is read as a hook of its event", "a.py" in slots(slot)),
                  ("a slot switched off runs nothing", "a.py" not in slots({**slot, "mode": "off"})),
                  ("a slot of an event the settings do not send to the board runs nothing",
                   "a.py" not in slots({**slot, "event": "SessionStart"})),
                  ("a workspace with no switchboard reads as its settings", through_board(plain, entry) is entry)]
        # start_fix runs ghm fix only for a fault it mends: a healthy start, or one with only a person's fault, pays nothing
        # (that it runs and repairs: ghmGHM.py --selftest, the preset-only workspace)
        cases += [("a start with no fault runs no ghm fix", start_fix(board, []) == ""),
                  ("a start whose only fault is a person's runs no ghm fix",
                   start_fix(board, ["differs     .claude/hooks/a.py is not GithubMaster's copy"]) == "")]
        slots(slot)                         # 2026-12-18: twins of slot hooks were told at every start, never taken out
        (board / ".claude" / "settings.json").write_text(json.dumps(entry), encoding="utf-8")
        (board / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/a.py"'}]}]}}), encoding="utf-8")
        cases += [("untwin takes out a settings.local.json twin of a hook a switchboard slot runs", untwin(board) == ["Stop a.py"])]
        (board / ".claude" / "settings.local.json").unlink()
        (board / ".claude" / "hooks").mkdir(exist_ok=True)       # a shipped hook only an off slot names: switched off
        idle = board / ".claude" / "hooks" / "obsidian_inbox.py"   # on purpose, not unwired, and kept for switching on
        idle.write_bytes(SHIPPED["obsidian_inbox.py"].read_bytes())
        off = {**slot, "id": "Stop:obsidian_inbox", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/obsidian_inbox.py"', "mode": "off"}
        slots(off)
        cases += [("a hook only an off slot names is a choice: no fault, and said once as resting",
                   not any("obsidian_inbox" in f for f in faults(board)) and "1 hook switched off on purpose (Stop:obsidian_inbox)" in resting(board)),
                  ("and its copy is not taken out as unserved", unserved(board) == [] and idle.is_file())]
        slots({**off, "mode": "quiet"})
        cases += [("a quiet slot runs its hook: nothing is told", not any("obsidian_inbox" in f for f in faults(board)) and not resting(board))]
        fence = board / ".claude" / "hooks" / "mainpush_refuse.py"          # a guard switched off is still a fault
        fence.write_bytes(SHIPPED["mainpush_refuse.py"].read_bytes())
        slots({**off, "id": "PreToolUse:mainpush_refuse", "command": f'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{fence.name}"'})
        open_gate = [f for f in faults(board) if fence.name in f]
        cases += [("a guard switched off is a fault, with the line that wakes it",
                   len(open_gate) == 1 and remedy(open_gate[0]) == (False, "ghm context on PreToolUse:mainpush_refuse")),
                  ("the next step is a command when one fault has one", first_step([("guards      no pre-commit", BY_EYE), ("tool x", "ghm ready")]) == "ghm ready"),
                  ("and the line itself when none has", first_step([("guards      no pre-commit", BY_EYE)]) == "by hand: guards no pre-commit")]
        fence.unlink()
        cases += lost_duels(board) + lost_starts(board / "starts")
        problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("DOCTOR " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


def leave(code: int) -> None:
    """Exit without freeing what the run built: the checkup's parse trees are over a million objects, and Python
    spent 1 to 3 s handing them back one by one at exit, longer than the checks took. Output is flushed first."""
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")      # a path an ASCII locale could not read holds surrogates
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if "--settings" in sys.argv:
        found = [line for repo in (args or ["."]) for line in settings_shape(
            (Path(repo) / ".claude" / "settings.json").read_text(encoding="utf-8-sig", errors="replace")
            if (Path(repo) / ".claude" / "settings.json").is_file() else "{}", f"{repo}/.claude/settings.json")]
        print("\n".join(found) or "SETTINGS OK")
        sys.exit(1 if found else 0)
    if "--ties" in sys.argv:
        rows = ties()
        print("".join(f"  {kind:7} {'there' if ok else 'NOT THERE':10} {what}  ({', '.join(sorted(files))})\n".replace("  ()", "")
                      for kind, what, ok, files in rows), end="")
        sys.exit(0 if all(ok for kind, _, ok, _ in rows if kind == "tool") else 1)   # a path may be optional
    if "--start" in sys.argv:
        if (G.parent / "lens.json").is_file():      # a small GithubMaster: current, or the whole one answers (lensGHM.front)
            import lensGHM
            answered = lensGHM.front(__file__, sys.argv[1:])
            if answered is not None:
                sys.exit(answered)
        found, busy = [], ""
        try:
            event = {} if sys.stdin.isatty() else json.load(sys.stdin)
        except ValueError:
            event = {}
        event, repo = event if isinstance(event, dict) else {}, None
        try:
            repo = Path(args[0]).resolve() if args else None
            # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
            # so the checkout examined is the one that holds the session's folder: never the one this hook was given.
            at = Path(os.path.abspath(str(event.get("cwd") or repo)))
            repo = repo and next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                                    for note in (repo / ".git" / "worktrees").glob("*/gitdir")) if tree == at.resolve() or tree in at.resolve().parents), repo)
            caught = (catch_up(repo) or "".join(catch_up(each) for each in held_below(repo))
                      or (catch_up(G.parent) if G.parent.resolve() != repo.resolve() else "")) if repo else ""
            put, unrun, gone = [], [], []
            for each in ([repo, *held_below(repo)] if repo else []):     # a session folder above its checkouts: /home/user
                where = "" if each == repo else f"{each.name}/"
                put += [where + name for name in refresh(each)]
                unrun += [where + name for name in unserved(each, settled=600)]
                gone += [where + name for name in untwin(each)]
            found = faults(repo, starting=True) if repo else []
            mended = start_fix(repo, found) if repo else ""
            found = faults(repo, starting=True) if mended else found
            busy = "\n".join(line for line in (mended,
                f"doctorGHM: put back {', '.join(put)} from GithubMaster (an older copy was carried here)" if put else "",
                f"doctorGHM: took out {', '.join(unrun)}: an older setup or another preset carried it, and nothing here runs it" if unrun else "",
                f"doctorGHM: took {len(gone)} twin hooks out of .claude/settings.local.json ({', '.join(gone)}): .claude/settings.json "
                "runs each already. This session still runs them twice; the next start runs each once. Old file: settings.local.json.bak"
                if gone else "") if line)
            busy = "\n".join(line for line in (busy, occupied(repo, event), caught, ghm_behind(repo) if repo else "", held_jobs(repo) if repo else "") if line)
        except (Exception, SystemExit) as error:   # a doctor that cannot examine (a record it cannot read) says so;
                                                    # it never stops a session from starting
            found = [f"doctor      could not examine this workspace: {type(error).__name__}: {error}"]
        said = "\n".join(line for line in (busy, report(repo, found, event)) if line)
        if said:
            print(said)
        leave(0)
    bad, mend = 0, []
    for repo in map(Path, args):
        found = faults(repo.resolve())
        bad += len(found)
        typed = f'"{repo}"' if " " in str(repo) else str(repo)
        mend += [f"next: ghm fix {typed}"] if any(remedy(line, repo)[0] for line in found) else [
            "next: " + first_step([(line, remedy(line, repo)[1].replace("{ws}", typed)) for line in found])] if found else []
        print(f"{repo}: " + ("alive" if not found else f"{len(found)} faults"))
        print("".join(f"    {line}\n" for line in (*found, *on_record(repo.resolve()))), end="")
    print(__doc__ if not args else "\n".join([f"{'ALIVE' if not bad else 'NOT ALIVE'}: {bad} faults", *mend]))
    leave(1 if bad else 0)
