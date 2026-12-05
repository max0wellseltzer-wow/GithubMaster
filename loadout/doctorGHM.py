"""doctorGHM, GithubMaster's doctor (GHM marks a tool that lives in GithubMaster). Says whether a workspace's pieces are present, current and running. It changes nothing, except at a session start (refresh(), untwin()).

    python <GithubMaster>/loadout/doctorGHM.py <repo> [<repo> ...]   one line per fault, exit 1 if any
    python <GithubMaster>/loadout/doctorGHM.py --start <repo>        the same for a SessionStart hook: silent when
                                                                 nothing is wrong, never exit 1. It also tells a new
                                                                 session when the folder already holds uncommitted
                                                                 work, which may be another session's (occupied()). It first
                                                                 puts back each hook copy git does not track that
                                                                 differs from GithubMaster's (refresh()), and takes
                                                                 out of settings.local.json each hook settings.json
                                                                 already runs (untwin())
    python <GithubMaster>/loadout/doctorGHM.py --ties                what GithubMaster itself needs outside
                                                                 its own folder, and whether it is there

applyGHM.py brings a workspace up to date; this says whether it is. Installed is not the same as working: on
2026-11-16 RTK was installed in no workspace and nobody knew, and a graph was seven commits behind.
    differs       a hook file under .claude/hooks/ is not the copy GithubMaster holds now: an older
                  install, or an edit made in the workspace that never came back here
    not run       a hook file is there, and no hook and no check in the workspace runs it
    broken        a hook in the settings runs a file that is not there
    missing       a piece of a stack the workspace recorded ships a hook file that is not there. A piece the
                  workspace left out (`without` in its config/stack.txt) is not looked for; one it added is
    no limit      hooks without the time limit installers now write
    twice         one script runs twice on one event: a hook of .claude/settings.json and one of
                  settings.local.json (or ~/.claude/settings.json) run the same file, a copy and its kit
                  path. Both run (tested); an identical command runs once and is not told. What a start
                  hook prints then enters every request twice (22-mine.md: 6 of 13 local hooks here).
                  A session start takes a settings.local.json twin out itself (untwin()), so this is told
                  only of ~/.claude/settings.json, which is never edited, or of a tracked settings.local.json
    preset        .claude/preset.txt names a preset no file under loadout/presets/ is called
    cloud         GithubMaster in a cloud session: the setup's receipt (cloudGHM.py) is missing, names a cut step, names another
                  preset than preset.txt, or lists a failed step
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
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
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
           "budget_count.py", "cache_lint.py", "changelog.py", "check_line.py", "chunk_store.py", "defs_map.py",
           "digests.py", "recall_probe.py", "skill_cap.py", "trigram_index.py",
           "guide_why.py", "guide_whyline.py",     # guide.why, guide.whyline: tools run on demand
           "fractal_helper.py", "fractal_vault.py"}  # fractal.herdr, fractal.obsidian: "No hook", by their docstrings
ELSEWHERE = {"first_bad.py": ".claude/skills/first-bad"}     # copied by its installer outside .claude/hooks/
RENAMED = {"session_guard.py": "guards/layout/guard.py"}      # the one file an installer copies under another name
SHIPPED = {path.name: path for path in sorted(G.rglob("*.py"))     # only files a piece's installer copies, at any depth: a
           if path.name != "install.py" and (path.parent / "install.py").is_file()}  # workspace's own alive.py is not ours
TOOLS = ("python", *ready.PROGRAMS)       # every program a piece runs: readyGHM.PROGRAMS is the one list
TOLD = "doctor-told.json"     # in the repository's own git folder, which its worktrees share: each fault told, and when
REMIND = 24 * 3600            # seconds: a fault still there this long after it was told is told again, once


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


def faults(repo: Path, starting: bool = False) -> list[str]:
    out, hooks = [], repo / ".claude" / "hooks"
    settings = repo / ".claude" / "settings.json"
    if not (repo / ".claude").is_dir():
        return [f"nothing     {repo} has no .claude folder: it is not a workspace, or the path is wrong"]
    wired = settings.read_text(encoding="utf-8-sig", errors="replace") if settings.is_file() else "{}"
    try:
        parsed = json.loads(wired)
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict) or not isinstance(parsed.get("hooks", {}), dict):
        return ["broken      .claude/settings.json does not parse as settings, so no hook in it runs"]
    # GithubMaster itself, or a git worktree of it, also gets its own checkup (checkupGHM.CHECKS). The checkup run
    # is the examined checkout's own, because a checkup examines the files beside it.
    itself = repo == G.parent or all((repo / name).is_file() for name in ("workshop/bench/checkupGHM.py", "loadout/doctorGHM.py"))
    if itself:
        sys.path.insert(0, str(repo / "workshop" / "bench"))
        import checkupGHM
        checkupGHM.ask()                       # its git questions are answered while the hooks below are read
    checks = repo / "config" / "checks.txt"
    # what runs a copied file: a hook, a check, a server .mcp.json starts (graph_serve.py), or a person by hand
    # settings.local.json too: a --local apply wires its hooks there only (compact_indra.py was called unrun, 2026-11-28)
    runs = wired + "".join(place.read_text(encoding="utf-8", errors="replace")
                           for place in (checks, repo / ".mcp.json", repo / ".claude" / "settings.local.json",
                                         repo / ".claude" / "briefs.json") if place.is_file())   # briefs.base runs the start hooks it holds
    for path in sorted(hooks.glob("*.py")) if hooks.is_dir() else []:
        source = G / RENAMED[path.name] if path.name in RENAMED else SHIPPED.get(path.name)
        if path.name in RENAMED and not ours(path, source):
            source = None                      # the workspace's own file under the same name (brain's repo-kit one)
        if source and path.read_bytes().replace(b"\r\n", b"\n") != source.read_bytes().replace(b"\r\n", b"\n"):
            out.append(f"differs     {path.name} is not the copy GithubMaster holds ({source.relative_to(G).as_posix()})")
        whole = re.compile(r"(?<![\w.])" + re.escape(path.stem) + r"(?![\w])")     # rule_guard.py is not guard.py
        if source and path.name not in BY_HAND and not whole.search(runs) and not any(whole.search(other.read_text(encoding="utf-8", errors="replace"))
                                                         for other in hooks.glob("*.py") if other != path):
            out.append(f"not run     {path.name} is installed and nothing runs it")
    out += [f"broken      a hook runs {name}, which is not there"
            for name in sorted(set(re.findall(r"\$CLAUDE_PROJECT_DIR/([^\"\\\s]+)", wired))) if not (repo / name).is_file()]
    for piece, _, source in apply.lineup(*apply.chosen(repo)):      # its stacks, less what it left out, plus what it added
        out += [f"missing     {path.name} ({piece}, {source})" for path in sorted((G / piece).glob("*.py"))
                if path.name != "install.py" and not (repo / ELSEWHERE.get(path.name, ".claude/hooks") / path.name).is_file()]
    entries = [hook for groups in parsed.get("hooks", {}).values() if isinstance(groups, list) for group in groups
               if isinstance(group, dict) and isinstance(group.get("hooks"), list) for hook in group["hooks"]]
    out += [f"broken      a hook in the settings is not a command: {str(hook)[:60]}" for hook in entries
            if not isinstance(hook, dict) or not isinstance(hook.get("command"), str)]
    # A hook may name its file by the whole path (doctor.base does, to run the doctor where GithubMaster keeps it).
    # When that file moves, the hook breaks, and it is the doctor's own hook that no longer runs to say so.
    root = r"[A-Za-z]:/" if os.name == "nt" else r"/"     # a quoted whole path may hold a space (C:/Users/Max Smith/...)
    named = re.compile(r'"(' + root + r'[^"]+\.py)"|(?<![\w$/"])(' + root + r'[^"\'\s]+\.py)\b')
    out += [f"broken      a hook runs {name}, which is not there"
            for name in sorted({quoted or bare for hook in entries if isinstance(hook, dict) and isinstance(hook.get("command"), str)
                                for quoted, bare in named.findall(hook["command"])}) if not Path(name).is_file()]
    bare = [hook["command"][-40:] for hook in entries
            if isinstance(hook, dict) and isinstance(hook.get("command"), str) and "timeout" not in hook]
    if bare:
        out.append(f"no limit    {len(bare)} hooks have no time limit, first: ...{bare[0]}")
    out += [f"twice       {event} ({matcher}) runs {name} from .claude/settings.json and from {where}"
            for event, matcher, name, where in twice(repo, parsed)]
    out += preset_fault(repo)
    out += cloud_fault(repo) if itself else []        # the cloud setup is GithubMaster's own (cloudGHM.py)
    if "rtk_guard.py" in wired and not (shutil.which("rtk") and "rtk hook claude" in wired):
        out.append("tool        RTK is off: rtk is not installed, or `rtk hook claude` is not among the hooks")
    if shutil.which("hc") and "herdr_guard.py" not in wired:
        out.append("tool        herdr-core (hc) is on this PC and nothing here guards it: `hc exec` runs any command "
                   "unasked (guards/herdr/herdr.verbs)")
    graph = repo / "graphify-out" / "graph.json"
    if "graph_fresh.py" in wired or graph.is_file():
        built = int(graph.stat().st_mtime) if graph.is_file() else 0
        names, hooks_at = git(repo, ("log", f"--since=@{built}", *fresh.CHANGED), ("rev-parse", "--git-path", "hooks"))
        if not shutil.which("graphify"):
            out.append("tool        graphify is not installed")
        elif starting and "graph_fresh.py" in wired:
            pass                       # that hook is rebuilding it at this same session start, and says so itself
        elif not graph.is_file() or fresh.code_in(names):
            out.append("tool        the code graph is missing, or a commit newer than it changed code")
        hook = repo / (hooks_at or ".git/hooks") / "post-commit"
        if "graphify" not in (hook.read_text(encoding="utf-8", errors="replace") if hook.is_file() else ""):
            out.append("tool        git does not run graphify's rebuild after a commit")
        refused = repo / "graphify-out" / ".fresh.refused"
        if refused.is_file():
            out.append("tool        the code graph's last rebuild failed: " + refused.read_text(encoding="utf-8", errors="replace")[:120])
    out += levers(repo, parsed, entries)
    if itself:
        out += checkupGHM.faults()
    return out


# Settings-file env names a host that manages the session's provider drops (seen live 2026-11-24, CLI 2.1.331:
# "Ignoring CLAUDE_CODE_SUBAGENT_MODEL from localSettings - this session's provider routing is managed by the host",
# a line shown only under --debug). Exported in the shell that starts Claude Code, they still hold.
DROPPED = ("CLAUDE_CODE_SUBAGENT_MODEL",)
HOSTED = "CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST"
SKILLS = 0.01          # skillListingBudgetFraction's default: a larger value lets the listing grow, it caps nothing
WEEK = 7 * 24 * 3600


def launched() -> dict | None:
    """The environment Claude Code was started with, before any settings file added to it: on Linux the
    claude process's own /proc environ (CLAUDE_PID, else the first `claude` above this process). Outside a
    session it is this process's own; None inside one when it cannot be read."""
    if os.environ.get("CLAUDECODE") != "1":
        return dict(os.environ)
    pid = os.environ.get("CLAUDE_PID") or ""
    here = str(os.getpid())
    for _ in range(12):
        if pid:
            break
        try:
            stat = Path(f"/proc/{here}/stat").read_text().rsplit(")", 1)[1].split()
            here = stat[1]
            if Path(f"/proc/{here}/comm").read_text().strip() == "claude":
                pid = here
        except (OSError, IndexError):
            break
    try:
        raw = Path(f"/proc/{pid}/environ").read_bytes() if pid else b""
    except OSError:
        raw = b""
    pairs = [part.split(b"=", 1) for part in raw.split(b"\0") if b"=" in part]
    return {key.decode(errors="replace"): value.decode(errors="replace") for key, value in pairs} if pairs else None


def script(command: str, repo: Path) -> tuple[str, str, Path | None]:
    """(file name, the arguments after it, the file) of the python script a hook command runs; ('', command, None)
    for a command that runs no .py file (`rtk hook claude`)."""
    words = re.findall(r'"[^"]*"|\'[^\']*\'|\S+', command)
    for at, word in enumerate(words):
        bare = word.strip("\"'")
        if bare.endswith(".py"):
            path = re.sub(r"^\$\{?CLAUDE_PROJECT_DIR(:-[^}]*)?\}?", repo.as_posix(), bare)
            return Path(bare).name, " ".join(w.strip("\"'") for w in words[at + 1:]), Path(path)
    return "", command.strip(), None


def levers(repo: Path, parsed: dict, entries: list, environ: dict | None = None, start: dict | None = None,
           procs: list | None = None) -> list[str]:
    """Silent levers and clashes: settings that make a measured saving vanish with no error. Each line says
    the fix. environ is the session's environment (this process's, plus the settings files' env, which the
    settings win), start the one Claude Code was launched with, procs (age s, orphaned) of live idle timers:
    given by the selftest, read from this PC otherwise."""
    out, sm = [], apply.settings_merge
    local = repo / ".claude" / "settings.local.json"
    try:
        mine = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
    except ValueError:
        mine = {}
    mine = mine if isinstance(mine, dict) else {}
    merged = {**parsed, **{k: v for k, v in mine.items() if k != "env"}}
    files = {"settings.json": parsed.get("env") or {}, "settings.local.json": mine.get("env") or {}}
    files = {name: env for name, env in files.items() if isinstance(env, dict)}
    written = {key: str(value) for env in files.values() for key, value in env.items()}
    env = {**(dict(os.environ) if environ is None else environ), **written}
    start = launched() if start is None else start
    hooked = [(event, group.get("matcher") or "", hook) for event, groups in parsed.get("hooks", {}).items()
              if isinstance(groups, list) for group in groups if isinstance(group, dict) and isinstance(group.get("hooks"), list)
              for hook in group["hooks"] if isinstance(hook, dict) and isinstance(hook.get("command"), str)]
    # lever: a preset's env name the host drops, or one no settings file here holds
    hosted = (start or {}).get(HOSTED) or env.get(HOSTED)
    for name in DROPPED:
        where = [file for file, values in files.items() if name in values]
        if where and hosted and start is not None and name not in start:
            out.append(f"lever       {name} in {where[0]} is dropped: this session's provider is managed by the host, "
                       f"so subagents run on the parent's model. Export it in the shell that starts claude, or give the "
                       f"agent a model in .claude/agents/<name>.md frontmatter (subagents.lean); Explore and Plan are "
                       f"model: inherit either way")
    preset = repo / ".claude" / "preset.txt"
    # the record's first line is the name (two JSON lines follow it); presets sit in folders under presets/
    name = (preset.read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].strip() if preset.is_file() else ""
    found = sorted((G / "presets").rglob(f"{name}.json")) if re.fullmatch(r"[\w.+-]+", name) else []
    try:
        wants = json.loads(found[0].read_text(encoding="utf-8")).get("env", {}) if found else {}
    except (OSError, ValueError, AttributeError):
        wants = {}
    absent = sorted(key for key in (wants if isinstance(wants, dict) else {}) if key not in env)
    if absent:
        out.append(f"lever       preset {name} sets {len(absent)} env names no settings file here holds and the "
                   f"session does not have ({', '.join(absent)}): re-apply the preset")
    # doubled: one event and matcher, the same script and arguments, or the same file and arguments
    seen: dict = {}
    for event, matcher, hook in hooked:
        base, args, path = script(hook["command"], repo)
        try:
            digest = hashlib.sha1(path.read_bytes()).hexdigest() if path and path.is_file() else None
        except OSError:
            digest = None
        for key in {(event, matcher, base or hook["command"], args), (event, matcher, digest, args) if digest else None} - {None}:
            if key in seen and seen[key] != hook["command"]:
                shown = f"{base} {args}".strip() if base else hook["command"]
                line = (f"doubled     {event}{' ' + matcher if matcher else ''} runs {shown} twice (two paths to one hook): "
                        f"every such event pays it twice; remove one entry")
                if line not in out:
                    out.append(line)
            seen.setdefault(key, hook["command"])
    # limit: a time limit other than the one installers write
    for event, _, hook in hooked:
        if "timeout" in hook and hook["timeout"] != sm.limit(event, hook):
            base = script(hook["command"], repo)[0] or hook["command"][:40]
            out.append(f"limit       {base} on {event} has timeout {hook['timeout']}, installers write {sm.limit(event, hook)}: "
                       f"re-run its installer (settings_merge --limits)")
    handoff = any("idle_handoff.py" in hook["command"] for _, _, hook in hooked)
    waited = env.get("GHM_HANDOFF_WAIT", "")
    if handoff and waited.isdigit() and int(waited) > max(sm.LONGER.values()) - 60:
        out.append(f"limit       GHM_HANDOFF_WAIT is {waited} s, past the idle timer's own limit of {max(sm.LONGER.values())} s "
                   f"less a minute: the timer is killed before it can speak")
    # clashes between idle compaction, the idle handoff, the cache TTL and the compaction threshold
    idle = merged.get("idleCompaction") is True
    if idle and handoff:
        out.append("clash       idleCompaction is on beside cache.handoff's idle timer: both act on the same idle spell, "
                   "and a compaction after a handoff pays twice. Turn one off (idleCompaction: false in the settings)")
    ttl = env.get("CLAUDE_CODE_PROMPT_CACHE_TTL") == "5m" or merged.get("promptCacheTtl") == "5m"
    if ttl and (idle or handoff):
        out.append("clash       the prompt cache lives 5 minutes (5m TTL) while idleCompaction or cache.handoff wait out "
                   "a 60-minute cache: they act after the cache is already gone. Use the 1h TTL or turn them off")
    window = merged.get("autoCompactWindow") or env.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW")
    pct = env.get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE") or (start or {}).get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE")
    size = env.get("GHM_HANDOFF_SIZE", "270000")
    # a copy of idle_handoff.py with limit() holds the stop 40,000 under the window it reads, whatever GHM_HANDOFF_SIZE says
    # (cache.handoff, wave 1): only an older copy, which holds it at GHM_HANDOFF_SIZE alone, can come after compaction
    copy = Path(repo) / ".claude" / "hooks" / "idle_handoff.py"
    adapts = copy.is_file() and "def limit(repo" in copy.read_text(encoding="utf-8", errors="replace")
    if handoff and not adapts and merged.get("autoCompactEnabled") is not False and str(window).isdigit() and size.isdigit():
        # the CLI's own rule, read off its autocompact_state event 2026-11-28 (2.1.332): the window less 20,000, then
        # 13,000 under that, or that times the override where it is lower (100,000 -> 67,000; 300,000 -> 267,000, at 92% 257,600)
        whole = int(window) - 20000
        threshold = min(whole - 13000, whole * int(pct) // 100) if str(pct).isdigit() else whole - 13000
        how = f"x {pct}%" if str(pct).isdigit() and threshold < whole - 13000 else "less 13,000"
        if threshold < int(size):
            out.append(f"clash       compaction comes at {threshold:,} tokens ((autoCompactWindow {int(window):,} - 20,000) {how}), "
                       f"before cache.handoff's size check at {int(size):,} (GHM_HANDOFF_SIZE): the handoff never speaks "
                       f"for size. Lower GHM_HANDOFF_SIZE or raise the window")
    fraction = merged.get("skillListingBudgetFraction")
    if isinstance(fraction, (int, float)) and fraction <= 0:      # seen live 2026-11-28 (2.1.332): outputStyle, window, env all gone
        out.append(f"setting     skillListingBudgetFraction is {fraction}: the CLI refuses it and drops the whole settings file that "
                   f"holds it, every other key and limit with it (only a text-mode -p warns, on stderr; stream-json says nothing). Use 0.001 or leave the key out")
    if isinstance(fraction, (int, float)) and fraction > SKILLS:
        out.append(f"setting     skillListingBudgetFraction is {fraction}: that lets the skill listing grow to {fraction:.0%} of "
                   f"the context, {fraction / SKILLS:g} times the default {SKILLS}; it is no cap")
    if env.get("ENABLE_TOOL_SEARCH", "").lower() == "false":
        out.append("setting     ENABLE_TOOL_SEARCH=false: every MCP tool's schema is sent at every request; remove it")
    if env.get("CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS"):
        out.append("setting     CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS is set: tool search and other beta savings are off; remove it")
    # programs and folders the hooks need
    if any(re.match(r"python(\s|$)", hook["command"]) for _, _, hook in hooked) and not shutil.which("python", path=env.get("PATH")):
        out.append("tool        `python` is not on PATH, and the hooks here run `python ...`: every one of them fails. "
                   "Install python, or link python to python3")
    folder = env.get("GHM_HANDOFF_DIR")
    place = repo / folder if folder else None         # a relative one is read from the repo (idle_handoff.py, state_packet.py)
    if folder and not place.is_dir():
        out.append(f"folder      GHM_HANDOFF_DIR ({folder}) is not there: no handoff note can be written. Make it, or unset it")
    elif folder and not os.access(place, os.W_OK):
        out.append(f"folder      GHM_HANDOFF_DIR ({folder}) cannot be written: no handoff note can be written there")
    # idle timers that outlived their limit or their session, and old timer state
    if procs is None:
        procs, home = [], Path(os.path.realpath(repo))
        try:
            tick, boot = os.sysconf("SC_CLK_TCK"), time.time() - float(Path("/proc/uptime").read_text().split()[0])
            for cmd in Path("/proc").glob("[0-9]*/cmdline"):
                try:
                    line = cmd.read_bytes().replace(b"\0", b" ").decode(errors="replace")
                    where = Path(os.path.realpath(cmd.parent / "cwd"))       # this repo or a folder in it, not a worktree in it
                    if "idle_handoff.py" in line and "--wait" in line and (where == home or (home in where.parents
                                                                                              and home / ".claude" / "worktrees" not in (where, *where.parents))):
                        stat = (cmd.parent / "stat").read_text().rsplit(")", 1)[1].split()
                        procs.append((time.time() - boot - int(stat[19]) / tick, stat[1] == "1"))
                except (OSError, ValueError, IndexError):
                    continue
        except (OSError, ValueError, AttributeError):
            pass
    stray = [age for age, orphan in procs if orphan or age > max(sm.LONGER.values()) + 60]
    if stray:
        out.append(f"stray       {len(stray)} idle timers (idle_handoff.py --wait) still run past their limit or their session: "
                   f"end them (pkill -f 'idle_handoff.py --wait')")
    state = Path(tempfile.gettempdir()) / "ghm-idle-handoff"
    old = [path for path in state.glob("*") if path.is_file() and time.time() - path.stat().st_mtime > WEEK] if handoff and state.is_dir() else []
    if old:
        out.append(f"stale       {len(old)} idle-handoff state files in {state.as_posix()} are over a week old: delete them")
    # portable: a whole path to this workspace's own files, which another clone or PC does not have
    commands = [hook["command"] for _, _, hook in hooked]
    try:
        servers = json.loads((repo / ".mcp.json").read_text(encoding="utf-8-sig")).get("mcpServers", {})
        commands += [" ".join(map(str, [server.get("command", ""), *server.get("args", [])])) for server in servers.values() if isinstance(server, dict)]
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    own = repo.as_posix().lower().rstrip("/") + "/"
    for found in sorted({hit.strip("\"'") for text in commands for hit in re.findall(r"(?<![\w$/{}.:-])(?:[A-Za-z]:[/\\]|/)[^\"'\s]+", text)}):
        parts = Path(found.replace("\\", "/")).parts
        tail = next((Path(*parts[at:]) for at in range(1, len(parts) - 1) if (repo / Path(*parts[at:])).is_file()), None)
        inside = found.replace("\\", "/").lower().startswith(own)
        if inside or tail:
            rest = found.replace("\\", "/")[len(own):] if inside else tail.as_posix()
            out.append(f"portable    a hook or server names {found} by its whole path: in another clone it is not there. "
                       f"Write \"$CLAUDE_PROJECT_DIR/{rest}\"")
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
    mine, out = hook_keys(parsed), []
    for where, path in ((".claude/settings.local.json", repo / ".claude" / "settings.local.json"),
                        ("~/.claude/settings.json", (home or Path.home()) / ".claude" / "settings.json")):
        try:
            other = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
        except ValueError:
            continue
        out += [(*key, where) for key in sorted(mine & hook_keys(other, exact(parsed)))]
    return out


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


def untwin(repo: Path) -> list[str]:
    """Take out of .claude/settings.local.json each hook .claude/settings.json already runs (prune()), keeping the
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
    pruned, dropped = prune(mine, hook_keys(theirs))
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
        return ["cloud       the cloud setup left no receipt: the environment's setup script did not run loadout/cloudGHM.py. "
                "Its one line is in cloudGHM.py's docstring"]
    except ValueError:
        return ["cloud       the cloud setup's receipt (.git/cloudGHM.json) does not parse"]
    if not isinstance(got, dict):
        return ["cloud       the cloud setup's receipt (.git/cloudGHM.json) is not a JSON object"]
    record = Path(repo) / ".claude" / "preset.txt"
    named = (record.read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].strip() if record.is_file() else ""
    out = [f"cloud       the cloud setup applied {got.get('preset')}, and .claude/preset.txt names {named}: {got.get('told', '')}"[:300]
           ] if named and got.get("preset") != named and (got.get("preset") or not got.get("cut")) else []
    out += [f"cloud       the cloud setup was cut during '{got['cut']}' (stopped from outside, its time limit most likely): "
            "that step and every one after it did not finish. `python3 -B loadout/cloudGHM.py <folder>` runs them now"] if got.get("cut") else []
    why = got.get("why") if isinstance(got.get("why"), dict) else {}
    return out + [f"cloud       the cloud setup failed a step: {step}" + (f" ({why[step]})" if why.get(step) else "")
                  for step in got.get("failed") or []]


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
    if new and folder and os.environ.get("GHM_SUBAGENT") != "1":    # a subagent's start must not use up the telling
        try:
            (folder / (TOLD + ".tmp")).write_text(json.dumps({**told, **dict.fromkeys(new, now)}, indent=1), encoding="utf-8")
            os.replace(folder / (TOLD + ".tmp"), folder / TOLD)
        except OSError:
            pass                       # what cannot be remembered is told again next time: the safe way round
    lines, owner = [], apply.settings_merge.owner()      # what this PC's owner is called
    if new:
        lines += [f"doctorGHM: PIECES NOT WORKING IN THIS WORKSPACE ({len(new)}). Tell {owner} before other work; a recorded stack is "
                  f"re-applied with `python {(G / 'applyGHM.py').as_posix()} <this folder>`."] + ["  " + line for line in new]
    if known and (new or event.get("source") != "resume"):
        since = time.strftime("%Y-%m-%d %H:%M", time.localtime(min(told[fault] for fault in known)))
        lines.append(f"doctorGHM: {len(known)}{' more' if new else ''} known fault{'s' if len(known) > 1 else ''} here, told to a "
                     f"session at {since}: not repeated, and {owner} need not be told again. "
                     f"`python {(G / 'doctorGHM.py').as_posix()} .` lists {'them' if len(known) > 1 else 'it'}.")
    return "\n".join(lines)


def occupied(repo: Path | None, event: dict) -> str:
    """What a new session is told when its checkout already holds uncommitted work: the work may be another
    session's, and two sessions in one folder overwrite each other. A resumed or compacted session is told
    nothing: there the work is its own."""
    changed = git(repo, ("status", "--porcelain"))[0].splitlines() if repo and event.get("source") == "startup" else []
    return (f"doctorGHM: THIS FOLDER ALREADY HOLDS UNCOMMITTED WORK ({len(changed)} files, first: {changed[0].split(maxsplit=1)[-1]}). "
            "If another session is working here, do not write here: two sessions in one folder overwrite each other. "
            "Start this one in its own worktree (`claude -w <name>`).") if changed else ""


def refresh(repo: Path) -> list[str]:
    """Copy GithubMaster's file over each hook copy in .claude/hooks/ that differs from it and that git does not track.
    Such a copy is carried, not committed (presetGHM apply --local): a cloud setup script carries them from the code
    checked out while it runs, and the session can then start on newer code. On 2026-11-27 rtk_guard.py and
    fractal.py differed at the start of a session that way. A tracked copy is the repo's own: it is told (differs), never changed."""
    hooks, put = Path(repo) / ".claude" / "hooks", []
    for path in sorted(hooks.glob("*.py")) if hooks.is_dir() else []:
        source = G / RENAMED[path.name] if path.name in RENAMED else SHIPPED.get(path.name)
        if source and path.name in RENAMED and not ours(path, source):
            continue                           # the workspace's own file under that name: never written over
        if not source or path.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"):
            continue
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", path.name], cwd=hooks, capture_output=True)
        if tracked.returncode != 0:
            shutil.copyfile(source, path)
            put.append(path.name)
    return put


def selftest() -> int:
    """What a session start is told about the same faults, start after start. The faults are made up: this
    tests the telling, not the examining."""
    import tempfile
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo, plain = Path(tmp) / "repo", Path(tmp) / "plain"
        repo.mkdir()
        plain.mkdir()
        for args in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"],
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
        gone = (Path(tmp) / "Max Smith" / "doctorGHM.py").as_posix()  # a whole path, as doctor.base writes one; a space, as on Windows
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
        os.environ["GHM_SUBAGENT"] = "1"
        try:
            under = told(repo, ["fresh       z"], "nine", "startup", 1400)
        finally:
            del os.environ["GHM_SUBAGENT"]
        cases += [("a subagent's start is told a new fault and stamps nothing", alarm in under
                   and alarm in told(repo, ["fresh       z"], "ten", "startup", 1460))]
        # the silent levers, from planted settings
        ws = Path(tmp) / "ws"
        (ws / ".claude" / "hooks").mkdir(parents=True)
        (ws / ".claude" / "hooks" / "a_b.py").write_text("x\n", encoding="utf-8")
        (ws / "loadout").mkdir()
        (ws / "loadout" / "doctorGHM.py").write_text("x\n", encoding="utf-8")
        short = 90           # a limit no installer writes; named, so the checkup's one-limit scan does not take it for one
        planted = {"idleCompaction": True, "autoCompactWindow": 300000, "skillListingBudgetFraction": 0.03,
                   "env": {"CLAUDE_CODE_SUBAGENT_MODEL": "haiku", "ENABLE_TOOL_SEARCH": "false"}, "hooks": {
                       "SessionStart": [{"hooks": [
                           {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/a_b.py" --start', "timeout": 1800},
                           {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/loadout/kits/a/a.b/a_b.py" --start', "timeout": 1800},
                           {"type": "command", "command": 'python -B "C:/GithubMaster/loadout/doctorGHM.py" --start', "timeout": 1800}]}],
                       "Stop": [{"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/idle_handoff.py"', "timeout": short}]}]}}
        hosted = {HOSTED: "1", "PATH": os.environ.get("PATH", ""), "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "92"}
        lines = levers(ws, planted, [], environ={**hosted, "GHM_HANDOFF_DIR": "/proc/nope"}, start=dict(hosted), procs=[(4000.0, False), (10.0, False)])
        (ws / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
        (ws / ".claude" / "hooks" / "idle_handoff.py").write_text("def limit(repo):\n    return 217600\n", encoding="utf-8")
        adapted = levers(ws, planted, [], environ=dict(hosted), start=dict(hosted), procs=[])
        (ws / ".claude" / "hooks" / "idle_handoff.py").unlink()

        def has(word: str, part: str) -> bool:
            return any(line.startswith(word) and part in line for line in lines)
        cases += [("a host-dropped subagent model in a settings file is a lever fault", has("lever", "CLAUDE_CODE_SUBAGENT_MODEL")),
                  ("exported at launch, it is not", not any(line.startswith("lever") for line in levers(
                      ws, planted, [], environ=dict(hosted), start={**hosted, "CLAUDE_CODE_SUBAGENT_MODEL": "haiku"}, procs=[]))),
                  ("one hook by two paths is doubled", has("doubled", "a_b.py --start")),
                  ("a limit other than the installer's is told", has("limit", "timeout 90")),
                  ("idleCompaction beside the idle handoff is a clash", has("clash", "idleCompaction")),
                  ("257,600 under 270,000 is a clash", has("clash", "257,600")),
                  ("a listing fraction of 0 drops its settings file", any(line.startswith("setting") and "drops the whole" in line
                                                                          for line in levers(ws, {**planted, "skillListingBudgetFraction": 0}, [], environ=dict(hosted), start=dict(hosted), procs=[]))),
                  ("with no override the CLI's own 267,000 is a clash", any(line.startswith("clash") and "267,000" in line for line in levers(
                      ws, planted, [], environ={HOSTED: "1", "PATH": os.environ.get("PATH", "")}, start={HOSTED: "1"}, procs=[]))),
                  ("a 0.03 listing fraction is not a cap", has("setting", "no cap")),
                  ("a handoff copy that holds 40,000 under the window is no clash", not any("257,600" in line for line in adapted)),
                  ("ENABLE_TOOL_SEARCH=false is told", has("setting", "ENABLE_TOOL_SEARCH")),
                  ("a handoff folder that is not there is told", has("folder", "/proc/nope")),
                  ("a timer past its limit is stray, a young one is not", has("stray", "1 idle timers")),
                  ("a whole path to the workspace's own file is not portable", has("portable", "$CLAUDE_PROJECT_DIR/loadout/doctorGHM.py")),
                  ("a relative handoff folder is read from the repo: there, it is no fault", not any(line.startswith("folder") for line in levers(
                      ws, planted, [], environ={**hosted, "GHM_HANDOFF_DIR": ".claude"}, start=dict(hosted), procs=[]))),
                  ("a relative handoff folder the repo lacks is told", any(line.startswith("folder") and "(notes)" in line for line in levers(
                      ws, planted, [], environ={**hosted, "GHM_HANDOFF_DIR": "notes"}, start=dict(hosted), procs=[]))),
                  ("python missing from PATH is told", any("`python` is not on PATH" in line for line in levers(
                      ws, planted, [], environ={**hosted, "PATH": str(ws)}, start=dict(hosted), procs=[]))),
                  ("clean settings say nothing", levers(ws, {"hooks": {}}, [], environ=dict(hosted), start=dict(hosted), procs=[]) == [])]
        # the record presetGHM writes: name, then two JSON lines; the preset itself sits in a folder under presets/
        record = next(iter(sorted((G / "presets").rglob("*.json"))), None)
        if record:
            wanted = json.loads(record.read_text(encoding="utf-8")).get("env", {})
            (ws / ".claude" / "preset.txt").write_text(record.stem + "\n" + json.dumps(sorted(wanted)) + "\n[]\n", encoding="utf-8")
            told_preset = levers(ws, {"hooks": {}}, [], environ=dict(hosted), start=dict(hosted), procs=[])
            held_preset = levers(ws, {"hooks": {}}, [], environ={**hosted, **{k: str(v) for k, v in wanted.items()}}, start=dict(hosted), procs=[])
            (ws / ".claude" / "preset.txt").unlink()
            cases += [("a recorded preset's env missing from the session is a lever fault",
                       not wanted or any(line.startswith("lever") and f"preset {record.stem} " in line for line in told_preset)),
                      ("a recorded preset whose env the session holds says nothing", held_preset == [])]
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
        only_twins = start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")
        pruned, dropped = prune(only_twins, hook_keys(json.loads((plain / ".claude" / "settings.json").read_text())))
        cases += [("a local file of twins only is left with no hooks key at all", "hooks" not in pruned and dropped == ["SessionStart fractal.py"])]
        (repo / ".claude").mkdir(exist_ok=True)
        (repo / ".claude" / "settings.json").write_text((plain / ".claude" / "settings.json").read_text(), encoding="utf-8")
        (repo / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py")), encoding="utf-8")
        subprocess.run(["git", "add", "-f", ".claude/settings.local.json"], cwd=repo, capture_output=True)
        cases += [("a settings.local.json git tracks is the repo's own: never changed", untwin(repo) == [])]
        (plain / ".claude" / "preset.txt").write_text("no-such-preset\n[]\n", encoding="utf-8")
        cases += [("a preset.txt that names no preset file is a fault", any(f.startswith("preset") for f in preset_fault(plain)))]
        (plain / ".claude" / "preset.txt").write_text("lean-long\n[]\n", encoding="utf-8")
        cases += [("a preset.txt that names one preset file is not", preset_fault(plain) == [])]
        (repo / ".claude" / "preset.txt").write_text("lean-talk\n[]\n", encoding="utf-8")
        cases += [("no cloud: the receipt is not asked for", cloud_fault(repo, remote=False) == []),
                  ("a cloud session with no receipt is told the setup did not run", any("no receipt" in f for f in cloud_fault(repo, remote=True)))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-long", "told": "PRESET NOT FOUND", "failed": ["rtk (cargo)"]}), encoding="utf-8")
        said_now = cloud_fault(repo, remote=True)
        cases += [("a receipt with another preset than preset.txt's is told", any("applied lean-long" in f and "lean-talk" in f for f in said_now)),
                  ("a failed setup step is told", any("rtk (cargo)" in f for f in said_now))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-talk", "failed": [], "cut": "graphify MCP"}), encoding="utf-8")
        cases += [("a setup cut during a step is told with the step", any("cut during" in f and "graphify MCP" in f for f in cloud_fault(repo, remote=True)))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-talk", "failed": ["rtk (cargo)"],
                                                                 "why": {"rtk (cargo)": "no cargo"}}), encoding="utf-8")
        cases += [("a failed step's reason is told", any("rtk (cargo) (no cargo)" in f for f in cloud_fault(repo, remote=True)))]
        (shared(repo) / "cloudGHM.json").write_text(json.dumps({"preset": "lean-talk", "failed": []}), encoding="utf-8")
        cases += [("a good receipt is silent", cloud_fault(repo, remote=True) == []),
                  ("a worktree reads its repository's receipt", cloud_fault(repo / "tree", remote=True) == [] if (repo / "tree" / ".git").exists() else True)]
        (plain / ".claude" / "preset.txt").unlink()
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/other.py")), encoding="utf-8")
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/loadout/kits/x/x.y/fractal.py")), encoding="utf-8")
        cases += [("an identical command in both files runs once, so is not twice", twice(plain, json.loads((plain / ".claude" / "settings.json").read_text()), home=Path(tmp)) == [])]
        (plain / ".claude" / "settings.local.json").write_text(json.dumps(start("$CLAUDE_PROJECT_DIR/.claude/hooks/other.py")), encoding="utf-8")
        cases += [("two different scripts are not twice", twice(plain, json.loads((plain / ".claude" / "settings.json").read_text()), home=Path(tmp)) == [])]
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
        problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("DOCTOR " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if "--ties" in sys.argv:
        rows = ties()
        print("".join(f"  {kind:7} {'there' if ok else 'NOT THERE':10} {what}  ({', '.join(sorted(files))})\n".replace("  ()", "")
                      for kind, what, ok, files in rows), end="")
        sys.exit(0 if all(ok for kind, _, ok, _ in rows if kind == "tool") else 1)   # a path may be optional
    if "--start" in sys.argv:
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
            repo = repo and next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                                    for note in (repo / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), repo)
            put = refresh(repo) if repo else []
            gone = untwin(repo) if repo else []
            found = faults(repo, starting=True) if repo else []
            busy = "\n".join(line for line in (
                f"doctorGHM: put back {', '.join(put)} from GithubMaster (an older copy was carried here)" if put else "",
                f"doctorGHM: took {len(gone)} twin hooks out of .claude/settings.local.json ({', '.join(gone)}): .claude/settings.json "
                "runs each already. This session still runs them twice; the next start runs each once. Old file: settings.local.json.bak"
                if gone else "") if line)
            busy = "\n".join(line for line in (busy, occupied(repo, event)) if line)
        except (Exception, SystemExit) as error:   # a doctor that cannot examine (a record it cannot read) says so;
                                                    # it never stops a session from starting
            found = [f"doctor      could not examine this workspace: {type(error).__name__}: {error}"]
        said = "\n".join(line for line in (busy, report(repo, found, event)) if line)
        if said:
            print(said)
        sys.exit(0)
    bad = 0
    for repo in map(Path, args):
        found = faults(repo.resolve())
        bad += len(found)
        print(f"{repo}: " + ("alive" if not found else f"{len(found)} faults"))
        print("".join(f"    {line}\n" for line in found), end="")
    print(__doc__ if not args else f"{'ALIVE' if not bad else 'NOT ALIVE'}: {bad} faults")
    sys.exit(1 if bad else 0)
