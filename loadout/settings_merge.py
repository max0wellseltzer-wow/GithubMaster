"""Add to a repo's shared files without removing anything, so pieces stack in any order.

Every guard and kit writes the files other pieces also write through these four functions.
Each only appends what is missing, so a second install adds nothing and no piece can drop
another's entries.

    merge(repo, hooks, deny, ask)  .claude/settings.json: hook groups, deny and ask rules. A `Bash(...)` rule is
                                   written for PowerShell and for `git -C <folder>` too. A group that runs the
                                   same script with other python flags is replaced where it stands, so
                                   a newer installer run on an old workspace updates the hook and never
                                   doubles it. That re-run is the whole migrate step. Each hook it
                                   writes is given three times Claude Code's time limit (LIMIT).
    check(repo, commands)          config/checks.txt: commands that must pass before a session ends
                                   (checks/gate/gate.base runs them). The list is protected here: only
                                   an installer adds a line, and no session edits or removes one.
    unhook(repo, needle, matcher)  .claude/settings.json: a piece removes its own retired hook; with `matcher`,
                                   only the groups on exactly that matcher
    piece(path)                    another piece's install.py, imported by path
    kit(piece, repo, script, hooks) a small kit's whole install: its script and kits/hookkit.py copied to
                                   .claude/hooks/, then each event's matcher -> hook running the script
    git_hook(repo, name, scripts)  a plain git hook for a person or a tool outside Claude Code: the
                                   scripts copied into the git folder, the hook written only where none is
    find_piece(name)               a piece's folder by its name (`rtk.base`), at any depth under loadout/; the old
                                   path form (`kits/shrink/rtk/rtk.base`) a stack.txt records is read by its last part
    allow_new(repo, patterns)      config/allowed-new.txt: where a kit's files may go, which
                                   every layout guard reads, so a kit's files are never strays
    ignore(repo, lines)            .gitignore
    mcp_server(repo, name, spec)   .mcp.json: one server, others kept
    start_hook(repo, program)      SessionStart: one of GithubMaster's own tools, by a path that holds on any PC
    plugins(repo, switches)        .claude/settings.json: enabledPlugins, a switch already set is kept
    env(repo, values)              .claude/settings.json: env, a variable already set is kept
    owner()                        what this PC's owner is called, for every message and note a piece writes.
                                   merge() also writes it into the workspace's settings as GHM_OWNER, where
                                   the hooks read it: a hook is copied byte for byte and holds no name
    name_owner(name)               sets that name for this PC (applyGHM.py --owner)
    repo_arg(args, doc, flags)     an install.py's first argument as its repo; no argument, a flag (`--help`),
                                   a path that is no folder or an option the piece does not have is refused with
                                   the piece's usage lines, and nothing is written. unmade_repo(script) is the
                                   selftest case for it
    repo_folder(repo)              the repo, refused when it is no folder: every writer here and every piece's
                                   install() starts with it, so a mistyped path is never made

    python settings_merge.py --selftest
    python settings_merge.py --limits <repo>    every hook already in a hand-wired workspace gets the limit
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCHEMA = "https://json.schemastore.org/claude-code-settings.json"
CHECKS = "config/checks.txt"
PROTECTED = "config/do-not-edit.txt"
PYTHON_FLAGS = re.compile(r"^(?:sh \"\$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun\" )?python(\s+-[A-Za-z]+)*\s+")
WARM_HOOK = 'sh "$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun" '    # loadout/hookd: the hook runs in a warm server
SCRIPT_FOLDER = re.compile(r'"?[^"\s]*[\\/]([\w.+-]+\.py)"?')      # "<any folder>/x.py" -> x.py
# A hook's `timeout`, in seconds. Claude Code gives a command hook 600, and 30 on UserPromptSubmit
# (code.claude.com/docs/en/hooks, read 2026-11-17). Every hook an installer writes gets three times that;
# a timeout already written on a hook is kept. Running an installer again stamps a workspace made before this.
LIMIT, LIMITS = 1800, {"UserPromptSubmit": 90}
# One hook is allowed longer: cache.handoff's idle timer waits 50 minutes before it may speak, so it gets an hour
# (Max, 2026-11-24: "THe rule gets a exception for that hook."). Keyed by a part of the hook's command.
LONGER = {'idle_handoff.py" --wait': 3600,
          # run.long's long: message runs a whole leanp job inside the hook (route job: minutes), so it too gets an hour
          'long_mode.py"': 3600}


def limit(event: str, hook: dict) -> int:
    """The time limit a hook gets: its own where LONGER names its command, else its event's, else LIMIT."""
    return next((seconds for part, seconds in LONGER.items() if part in hook.get("command", "")), LIMITS.get(event, LIMIT))


# What this PC's owner is called. One line in a file in the home folder, so it is the same for every clone and
# worktree of GithubMaster on the PC and is never committed with it. NOBODY is said where no name was given.
OWNER_FILE = Path.home() / ".claude" / "ghm-owner.txt"
NOBODY = "the owner"
NAME = re.compile(r"[^\W_][\w .-]{0,39}")      # it becomes a file name and a note header's value: no quote, no colon


def owner() -> str:
    """What this PC's owner is called: GHM_OWNER when the shell or the session sets it, else the line
    name_owner() wrote, else NOBODY. A name NAME does not allow is not used."""
    try:
        name = (os.environ.get("GHM_OWNER") or OWNER_FILE.read_text(encoding="utf-8")).strip()
    except OSError:
        name = ""
    return name if NAME.fullmatch(name) else NOBODY


def name_owner(name: str) -> str:
    """Set what this PC's owner is called. A workspace takes the name the next time a piece is installed in it."""
    name = name.strip()
    if not NAME.fullmatch(name):
        raise SystemExit(f"REFUSED: {name!r} cannot be the owner's name. It starts with a letter or a digit and holds "
                         "letters, digits, spaces, dots and hyphens, 40 at most: it becomes a file name and a note header.")
    OWNER_FILE.parent.mkdir(parents=True, exist_ok=True)
    OWNER_FILE.write_text(name + "\n", encoding="utf-8", newline="\n")
    return name


def save(target: Path, settings: dict) -> None:
    """Write the settings whole beside the file, then swap it in: a session starting meanwhile never reads
    half a file. A settings file is read as utf-8-sig, so one PowerShell saved with a mark still parses;
    one that does not parse raises here in the installer, and is never written over.
    Where the workspace runs a switchboard (.claude/switchboard.json), every plain hook written is moved into it
    as a slot first, so an installer run after `ghm context adopt` still stacks (kits/limit/switchboard)."""
    board = target.with_name("switchboard.json")
    if target.name == "settings.json" and board.is_file():    # a switchboard workspace: new hooks become its slots
        slots = json.loads(board.read_text(encoding="utf-8-sig"))
        settings = switchboard().absorb(settings, slots)
        board.write_text(json.dumps(slots, indent=2) + "\n", encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    whole = target.with_name(target.name + ".tmp")
    whole.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    os.replace(whole, target)


def usage_lines(doc: str | None) -> str:
    """What a refusal prints after its reason: the indented `python ...` lines of a piece's docstring. Python 3.13
    strips a docstring's common indent at compile time, so where the usage lines are the only indented ones they
    arrive at column 0 (2026-12-13: four installers printed no usage on 3.13 only); a line is told by its words."""
    lines = [line.strip() for line in (doc or "").splitlines() if line.lstrip().startswith("python ")]
    return "\nusage: " + "\n       ".join(lines) if lines else ""


def git_bash(platform: str = sys.platform, which=shutil.which) -> str | None:
    """The bash a hook command runs in. On Windows: Git for Windows' bash.exe beside git.exe (<git>/../bin or
    <git>/../usr/bin), or None; never the bash PATH names, which can be System32's (or WindowsApps') WSL launcher:
    with no Linux installed it waits forever, and PowerShell hung on it (card 2026-11-30_mj9cAZig). Elsewhere: PATH's."""
    if platform != "win32":
        return which("bash")
    git = which("git")
    for near in ((Path(git).resolve().parent.parent / sub / "bash.exe") for sub in ("bin", "usr/bin")) if git else ():
        if near.is_file():
            return str(near)
    return None


def repo_folder(repo: Path) -> Path:
    """The repo a piece writes into. Refused when it is no folder: a mistyped path (or `--help`, taken for one) is
    not made, so every writer below leaves nothing behind for it. When the program that was run is a piece's own
    install.py, its usage lines are printed too."""
    for part in (".claude", ".claude/hooks", "config"):      # a link in a cloned repo must not make an install write outside it
        if (Path(repo) / part).exists() and not (Path(repo) / part).resolve().is_relative_to(Path(repo).resolve()):
            raise SystemExit(f"REFUSED: {Path(repo) / part} is a link to somewhere outside the repo. Nothing was written.")
    if not Path(repo).is_dir():
        ran = sys.modules.get("__main__")
        by_hand = Path(getattr(ran, "__file__", None) or "").name == "install.py"
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written." + (usage_lines(ran.__doc__) if by_hand else ""))
    return Path(repo)


def script(group: dict) -> tuple:
    """What a hook group runs, without python's own flags or the folder the script is in: `python -B x.py --stop`,
    `python -S -B x.py --stop` and `python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py" --stop` are the same hook.
    No two hook files share a name (checkupGHM), so the name is the hook."""
    return (group.get("matcher"),
            tuple(SCRIPT_FOLDER.sub(r"\1", PYTHON_FLAGS.sub("python ", hook.get("command", "")))
                  for hook in group.get("hooks", [])))


def runs_where_it_lives(group: dict) -> bool:
    """A hook that runs its script where it lives in this repo, not from a copy in .claude/hooks/: GithubMaster
    runs its own pieces so (checkupGHM in_place). An install that would add the copy's hook beside it keeps this
    one, or the hook runs twice (lean-long applied to GithubMaster, 2026-11-24)."""
    commands = [hook.get("command", "") for hook in group.get("hooks", [])]
    return bool(commands) and all('"$CLAUDE_PROJECT_DIR/' in c and "/.claude/hooks/" not in c for c in commands)


def forms(rules: list) -> list:
    """Claude Code matches a rule against the command as typed. So each `Bash(...)` rule is written for both
    shells, and each git rule also as `git -C <folder> ...`. Any other rule is returned as it is."""
    out = []
    for rule in rules:
        typed = rule[5:-1] if rule.startswith("Bash(") else ""
        spelled = [typed] + ([typed.replace("git ", "git -C * ", 1)] if typed.startswith("git ") else [])
        out += [f"{shell}({form})" for form in spelled for shell in ("Bash", "PowerShell")] if typed else [rule]
    return out


def merge(repo: Path, hooks: dict | None = None, deny: list | None = None, ask: list | None = None) -> dict:
    """Append each hook group, deny rule and ask rule that is not already present, a shell rule in every
    form (forms). Returns the new settings."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    for kind, rules in (("deny", deny), ("ask", ask)):
        if rules:
            have = settings.setdefault("permissions", {}).setdefault(kind, [])
            have.extend(rule for rule in forms(rules) if rule not in have)
    for event, groups in (hooks or {}).items():
        have = settings.setdefault("hooks", {}).setdefault(event, [])
        for group in groups:
            for hook in group.get("hooks", []):          # Max, 2026-11-17: three times the time a hook is allowed
                hook.setdefault("timeout", limit(event, hook))
            same = [i for i, old in enumerate(have) if script(old) == script(group)]
            if same and runs_where_it_lives(have[same[0]]) and not runs_where_it_lives(group):
                continue                                      # it already runs where it lives: no copy beside it
            if same and all(old.get("command", "") == WARM_HOOK + new.get("command", "") for old, new in
                            zip(have[same[0]].get("hooks", []), group.get("hooks", []))):
                continue                                      # it already runs warm (hookd): kept as wired
            if same:
                for new, old in zip(group.get("hooks", []), have[same[0]].get("hooks", [])):
                    if "timeout" in old:
                        new["timeout"] = old["timeout"]       # a limit already written on the hook is kept
                have[same[0]] = group
            else:
                have.append(group)
    if owner() != NOBODY:           # a hook says the owner's name, and reads it from the session's environment
        settings.setdefault("env", {})["GHM_OWNER"] = owner()
    target.parent.mkdir(parents=True, exist_ok=True)
    save(target, settings)
    return settings


def limits(repo: Path) -> int:
    """Give every hook already in the settings the time limit. For a workspace wired by hand, whose hooks
    no installer writes (`python settings_merge.py --limits <repo>`). Returns how many hooks got one."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    bare = [(event, hook) for event, groups in settings.get("hooks", {}).items() for group in groups
            for hook in group.get("hooks", []) if "timeout" not in hook]
    for event, hook in bare:
        hook["timeout"] = limit(event, hook)
    if bare:
        save(target, settings)
    return len(bare)


LOADOUT = Path(__file__).resolve().parent


_PIECES: dict = {}


def _pieces(root: Path, fresh: bool = False) -> dict:
    """Every piece under root by name, from one walk of the tree. find_piece walked the tree once per name: the bench
    names 307 pieces at import, and each walk took ~35 ms, so `import benchGHM` cost 7-11 s, paid again by every
    process that imports it (2026-12-04). Only the real loadout/ is kept between calls; a selftest's temp root is not."""
    key = Path(root).resolve()
    if fresh or key not in _PIECES:
        found: dict = {}
        for path in sorted(Path(root).rglob("install.py")):
            if "__pycache__" not in path.parts:
                found.setdefault(path.parent.name, []).append(path.parent)
        if key != LOADOUT:
            return found
        _PIECES[key] = found
    return _PIECES[key]


def piece_folders(root: Path = LOADOUT) -> list:
    """Every piece folder under root (one that holds an install.py), from the walk find_piece makes, not another."""
    return [folder for folders in _pieces(root).values() for folder in folders]


FLOOR = ["kits/limit/breath/breath.ladder",   # save points: told, then held, at commit, push and merge (Max, 2026-12-05)
         "checks/doctor/doctor.base"]          # self-heals: hook copies older than GithubMaster's are refreshed at start.
# Under every stack (applyGHM) and every preset (presetGHM), last; `--without <name>` leaves one out. Found 2026-12-05:
# a cloud folder kept a graph_fresh.py from before its fix and failed graphify at every session start, unseen.


def find_piece(name: str, root: Path = LOADOUT) -> Path:
    """`rtk.base` -> loadout/kits/<group>/rtk/rtk.base, found at any depth, so a piece can move to another folder.
    A path (`kits/shrink/rtk/rtk.base`, as old stacks and workspaces record it) is read by its last part.
    A name with a `+option` falls back to the piece without it. Names are unique: two hits are an error."""
    name = name.replace("\\", "/").rstrip("/").split("/")[-1]
    for want in dict.fromkeys([name, name.split("+")[0]]):
        hits = _pieces(root).get(want, [])
        if len(hits) != 1 or not (hits[0] / "install.py").is_file():
            hits = _pieces(root, fresh=True).get(want, [])     # a miss, a clash or a moved piece: look again, whole
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            raise LookupError(f"{name}: {len(hits)} pieces carry that name: " + ", ".join(h.relative_to(root).as_posix() for h in hits))
    raise LookupError(f"{name}: no piece of that name under {root}")


def piece(path: Path):
    """Import another piece's file by its path, so one installer can call another's install()."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(re.sub(r"\W", "_", path.parent.name + "_" + path.stem), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def switchboard():
    """kits/limit/switchboard's code: absorb() and unhook() for a workspace whose hooks run through one."""
    return piece(LOADOUT / "kits" / "limit" / "switchboard" / "switchboard.base" / "switchboard.py")


def start_hook(repo: Path, program: Path) -> str:
    """The SessionStart hook that runs one of GithubMaster's own tools (`<program> --start <workspace>`) on a
    workspace. The command names the tool where GithubMaster is kept on this PC; in GithubMaster's own settings
    it names it under $CLAUDE_PROJECT_DIR, so a clone on any PC or in the cloud runs it (the doctor's hook named
    C:/GithubMaster and ran nowhere else). A hook for the same tool at another path is rewritten where it
    stands, never moved: the order of a settings file is not changed. Returns the command."""
    repo, program = Path(repo).resolve(), Path(program).resolve()
    inside = program.is_relative_to(repo)
    quote = lambda path: re.sub(r'([\\"$`])', r"\\\1", path)   # inside double quotes: a $ or backtick in the path is not run
    # the path is escaped, never the variable before it: an escaped \$CLAUDE_PROJECT_DIR is a literal folder that
    # does not exist, and the hook went silent in every session (found 2026-12-12 applying spark-long here)
    place = "$CLAUDE_PROJECT_DIR/" + quote(program.relative_to(repo).as_posix()) if inside else quote(program.as_posix())
    command = f'python -B "{place}" --start "$CLAUDE_PROJECT_DIR"'
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    tail, stale = f'/{program.name}" --start "$CLAUDE_PROJECT_DIR"', 0
    for group in settings.get("hooks", {}).get("SessionStart", []):
        for hook in group.get("hooks", []):
            if hook.get("command", "").endswith(tail) and hook["command"] != command:
                hook["command"], stale = command, stale + 1
    if stale:
        save(target, settings)
    # The same hook at another path in a switchboard slot or a startpack.txt line is rewritten there too: left
    # alone, the merge below added the new path beside it and the tool ran twice at every start (2026-12-18).
    board_code = switchboard()
    board = board_code.json_in(repo, board_code.MANIFEST)
    slots = [slot for slot in (board or {}).get("slots", []) if slot.get("event") == "SessionStart"
             and str(slot.get("command", "")).endswith(tail) and slot["command"] != command]
    for slot in slots:
        slot["command"] = command
    if slots:
        board_code.write_whole(repo / board_code.MANIFEST, board)
    listed = repo / ".claude" / "startpack.txt"
    lines = listed.read_text(encoding="utf-8").split("\n") if listed.is_file() else []
    fresh = [line[:len(line) - len(line.lstrip())] + re.sub(r'python -B ".*$', lambda found: command, line.lstrip())
             if line.rstrip().endswith(tail) and not line.lstrip().startswith("#") and command not in line else line for line in lines]
    if fresh != lines:
        listed.write_text("\n".join(fresh), encoding="utf-8")
    if not any(command in line and not line.lstrip().startswith("#") for line in fresh):    # the start list runs it already
        merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]})
    return command


def place(piece: Path, repo: Path, *names: str) -> Path:
    """Copy a piece's files to <repo>/.claude/hooks/, where a workspace keeps its hooks and its tools. Refused
    before anything is written: a repo that is no folder (a mistyped path is not made), a file the piece lacks.
    A copy already there is replaced. Returns the first copy."""
    repo, missing = Path(repo).resolve(), [name for name in names if not (Path(piece) / name).is_file()]
    if not repo.is_dir() or missing:
        raise SystemExit(f"REFUSED: {repo} is not a folder." if not repo.is_dir() else
                         f"REFUSED: {piece} lacks {', '.join(missing)}. Nothing was written.")
    repo_folder(repo)
    dest = repo / ".claude" / "hooks"
    dest.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copyfile(Path(piece) / name, dest / name)
    return dest / names[0]


def rewire(repo: Path, line: str, hooks: dict) -> int:
    """A kit runs its script on one matcher per event. An older install of it on another matcher (the piece's
    matcher was widened or narrowed since) is taken out first, or the old and new group both run the script on
    the tools they share: the hook runs twice (secrets.write widened to Bash, 2026-12-10). Returns groups taken out."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    if not target.is_file():
        return 0
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    mine = script({"hooks": [{"command": line}]})[1]
    gone = 0
    for event, match in hooks.items():
        have = settings.get("hooks", {}).get(event, [])
        keep = [g for g in have if runs_where_it_lives(g)                     # GithubMaster's own in-place hooks stay
                or not (script(g)[1] == mine and g.get("matcher", "") != (match or ""))]
        gone += len(have) - len(keep)
        if gone:
            settings["hooks"][event] = keep
    if gone:
        save(target, settings)
    # A switchboard slot is a hook too: the older install on another matcher is taken out of the manifest the same
    # way, or the slot and the new matcher's hook both run the script (2026-12-18).
    board_code = switchboard()
    board = board_code.json_in(repo_folder(repo), board_code.MANIFEST)
    as_group = lambda slot: {"matcher": slot.get("matcher", ""), "hooks": [{"command": str(slot.get("command", ""))}]}  # noqa: E731
    old = [slot for slot in (board or {}).get("slots", []) if slot.get("event") in hooks
           and not runs_where_it_lives(as_group(slot)) and script(as_group(slot))[1] == mine
           and (slot.get("matcher") or "") != (hooks[slot["event"]] or "")]
    if old:
        board["slots"] = [slot for slot in board["slots"] if slot not in old]
        board_code.write_whole(repo_folder(repo) / board_code.MANIFEST, board)
        settings = board_code.json_in(repo_folder(repo), board_code.SETTINGS)
        board_code.wire(settings, board)
        board_code.write_whole(repo_folder(repo) / board_code.SETTINGS, settings)
    return gone + len(old)


def kit(piece: Path, repo: Path, script: str, hooks: dict, args: str = "") -> Path:
    """Install a kit built on kits/hookkit.py: copy its script and hookkit beside it, then wire `hooks`
    ({event: matcher or ""}) to run the script. Returns the copied script."""
    copied = place(piece, repo, script)
    place(LOADOUT / "kits", repo, "hookkit.py")
    line = f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{script}"' + (f" {args}" if args else "")
    rewire(Path(repo).resolve(), line, hooks)
    merge(Path(repo).resolve(), {name: [{**({"matcher": match} if match else {}),
                                        "hooks": [{"type": "command", "command": line}]}]
                                 for name, match in hooks.items()})
    return copied


def git_hook(repo: Path, name: str, scripts: list) -> str:
    """A plain git hook (`name`: pre-push, pre-commit), for a person or a tool outside Claude Code. `scripts` are
    files (paths), copied with kits/hookkit.py into <git folder>/ghm-githooks/ (never tracked, never in the work
    tree); the hook runs the first of them from there. It is written into the folder git runs hooks from, only if that is
    inside the git folder and holds no hook of that name: a hook is never replaced, and a hooks folder in the work tree
    (core.hooksPath=.githooks) or shared by every repo is the owner's to edit. Returns one line saying which it did.
    `--no-verify` skips any git hook; this is no wall, it is the check a plain `git push` or `git commit` meets."""
    repo = Path(repo).resolve()
    ask = lambda *a: (repo / subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout.strip()).resolve()  # noqa: E731
    scripts, runs = [Path(n) for n in scripts], Path(scripts[0]).name
    missing = [n.name for n in scripts if not n.is_file()]
    if missing:
        raise SystemExit(f"REFUSED: {', '.join(missing)} is missing.")
    if not (repo / ".git").exists():       # told, not stopped: `safe` stacks on any folder (2026-12-12)
        return f"left alone: {repo} is not a git checkout; there is no {name} to add"
    gitdir, hooks = ask("rev-parse", "--git-common-dir"), ask("rev-parse", "--git-path", "hooks")
    if gitdir not in hooks.parents:
        return f"left alone: git runs hooks from {hooks}, which is not inside {gitdir}; add the line to its {name} yourself: {runs}"
    kept = gitdir / "ghm-githooks"
    kept.mkdir(exist_ok=True)
    for n in scripts:
        shutil.copyfile(n, kept / n.name)
    shutil.copyfile(LOADOUT / "kits" / "hookkit.py", kept / "hookkit.py")
    body = ('#!/bin/sh\n# GithubMaster: runs the guard copied into the git folder. `--no-verify` skips it, as it skips any git hook.\n'
            f'PY=$(command -v python3 || command -v python) || exit 0\nexec "$PY" -S -B "{(kept / runs).as_posix()}" "$@"\n')
    hook = hooks / name
    if hook.is_file() and hook.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n") != body:
        return f"left alone: {hook} is already a hook that is not this one; add the line yourself: {runs}"
    hooks.mkdir(parents=True, exist_ok=True)
    hook.write_text(body, encoding="utf-8", newline="\n")
    hook.chmod(0o755)                      # git skips a hook without the x bit on Linux and macOS
    return f"{name} written: {hook}"


def unhook(repo: Path, needle: str, matcher: str | None = None) -> int:
    """Remove every hook group whose command mentions `needle`. For a piece retiring its OWN old hook
    when it is run on an older workspace; never for another piece's. Returns how many were removed.
    A piece whose hook kept its command and changed only its matcher names the old `matcher`: without it the
    hook it has now is removed too and added back at the end of the list, so a second install moves it."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    removed = 0
    for event, groups in list(settings.get("hooks", {}).items()):
        kept = [group for group in groups if (matcher is not None and group.get("matcher") != matcher)
                or not any(needle in hook.get("command", "") for hook in group.get("hooks", []))]
        removed += len(groups) - len(kept)
        if kept:
            settings["hooks"][event] = kept
        else:
            del settings["hooks"][event]
    if removed:
        save(target, settings)
    if (target.parent / "switchboard.json").is_file():
        removed += switchboard().unhook(repo_folder(repo), needle, matcher)
    return removed


def append_lines(path: Path, lines: list, header: str = "") -> list:
    """Append each line not already in the file. Returns the lines added. Only appends: a line already there is never
    read and written back, so an ignore line like `/a\\x85b/` is not cut into `/a` and `b/` (splitlines() cuts at \\x85,
    \\u2028, \\x0b...; git, the reader of .gitignore and .git/info/exclude, only at \\n)."""
    rows = path.read_text(encoding="utf-8").split("\n") if path.is_file() else [""]
    have = rows[:-1] if rows[-1] == "" else rows
    missing = [line for line in lines if line not in have]
    if missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        block = ([header] if header and header not in have else []) + missing
        lead = "\n" if have and have[-1] else ""
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(lead + "\n".join(block) + "\n")
    return missing


def name_in_readme(repo: Path, path: str, by: str = "") -> bool:
    """A folder's README lists what is in it: the house rule a session is told to rely on. So a piece that
    puts a file or folder somewhere says so in that folder's README, in one added line. Nothing is written
    when the folder has no README, the name is already in it, or the name starts with a dot."""
    folder = path.endswith(("/", "/*"))
    rel = Path(path[:-1] if path.endswith("*") else path)
    name = rel.name
    readme = Path(repo) / rel.parent / "README.md"
    if not name or name.startswith(".") or "*" in name or not readme.is_file():
        return False
    if name in readme.read_text(encoding="utf-8", errors="replace"):
        return False
    append_lines(readme, [f"- `{name}{'/' if folder else ''}`: added by {by or 'a piece'}; "
                          "that piece's docstring in GithubMaster says what it is."])
    return True


def allow_new(repo: Path, patterns: list, by: str = "") -> list:
    for pattern in patterns:              # what a piece registers as its own, the folder's README names
        name_in_readme(repo, pattern, by)
    return append_lines(repo_folder(repo) / "config" / "allowed-new.txt", patterns, "# added by " + by if by else "")


def check(repo: Path, commands: list, by: str = "") -> list:
    """Add commands to the check list, creating and protecting it. Returns the commands added."""
    repo = repo_folder(repo)
    append_lines(repo / CHECKS, ["# One command per line, run from the repo root. Each must exit 0 before a session ends.",
                                 "# Only an installer adds a line. Sessions cannot edit this file."])
    append_lines(repo / PROTECTED, [CHECKS])
    merge(repo, deny=[f"Edit({CHECKS})", f"Write({CHECKS})"])
    name_in_readme(repo, CHECKS, by or "checks/gate/gate.base")
    return append_lines(repo / CHECKS, commands, "# added by " + by if by else "")


def ignore(repo: Path, lines: list, by: str = "") -> list:
    return append_lines(repo_folder(repo) / ".gitignore", lines, "# added by " + by if by else "")


def mcp_server(repo: Path, name: str, spec: dict) -> None:
    target = repo_folder(repo) / ".mcp.json"
    config = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    config.setdefault("mcpServers", {})[name] = spec
    target.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def plugins(repo: Path, switches: dict) -> dict:
    """Set enabledPlugins entries the repo's settings do not have yet. One already there is kept."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    have = settings.setdefault("enabledPlugins", {})
    for name, on in switches.items():
        have.setdefault(name, on)
    target.parent.mkdir(parents=True, exist_ok=True)
    save(target, settings)
    return have


def env(repo: Path, values: dict, replace: bool = False) -> dict:
    """Set environment variables for the workspace's sessions that its settings do not set yet.
    replace=True is for a variable the installer owns and must keep true (where GithubMaster is)."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    have = settings.setdefault("env", {})
    for name, value in values.items():
        have[name] = value if replace else have.get(name, value)
    target.parent.mkdir(parents=True, exist_ok=True)
    save(target, settings)
    return have


LAYER = re.compile(r"[a-z]+")


def layer(repo: Path, role: str) -> dict | None:
    """A layer's file, `.claude/layers/<role>.json`: what its owner published, or None when there is none or it cannot be
    read. The layer contract (ticket 19): a role a stack fills at most once; only its owner writes the file, any piece
    may read it. A role name that is not plain lowercase letters is refused."""
    if not LAYER.fullmatch(role):
        raise ValueError(f"a layer is named by plain lowercase letters, not {role!r}")
    try:
        data = json.loads((Path(repo) / ".claude" / "layers" / f"{role}.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


UNSIGNED = ("commit.gpgsign", "tag.gpgsign")


LENT = ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX")     # check_gate.GIT_LENDS: what git lends a hook


def own_repo() -> None:
    """Forget, in this process, the repo git lends a hook. A tool that is given its folder (apply, a preset, the
    cloud setup) must read and write that folder's repo: with GIT_DIR set, every `git -C <folder>` it runs would
    answer for the repo of the commit under way instead."""
    for key in LENT:
        os.environ.pop(key, None)


def unsigned(env: dict | None = None) -> dict:
    """A copy of the environment in which git signs nothing, for running an installer or a selftest.

    A piece proves itself with commits in a throwaway repo before it installs. Those commits take the machine's git
    config, and where that says "sign every commit" with a signer that is not up, each one fails and the piece
    refuses to install: on 2026-12-04 a cloud container's setup lost its whole preset this way at memory.clock
    (commit.gpgsign=true, the signing program not yet there). GIT_CONFIG_COUNT is git's own way to set a key from
    the environment; it wins over every config file and loses only to a `-c` on the command. Keys already passed
    this way are kept.

    What git lends a hook is dropped: GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE and GIT_PREFIX name the repo of the
    commit under way, and a piece started from a hook would run its throwaway commits, and its install, in that
    repo instead of the folder it was given (2026-12-04: 48 selftests failed with GIT_DIR set; git sets it for
    every hook of a worktree). The gate drops the same four before its checks."""
    env = {key: value for key, value in (os.environ if env is None else env).items() if key not in LENT}
    try:
        count = int(env.get("GIT_CONFIG_COUNT", "0"))
    except ValueError:
        count = -1
    if count < 0:                                            # no count git would take: the keys that are there, counted
        count = next(n for n in range(len(env) + 1) if f"GIT_CONFIG_KEY_{n}" not in env)
    have = {env.get(f"GIT_CONFIG_KEY_{n}", "").lower(): n for n in range(count)}
    for key in UNSIGNED:
        n = have.get(key, count)
        env[f"GIT_CONFIG_KEY_{n}"], env[f"GIT_CONFIG_VALUE_{n}"] = key, "false"
        count += n == count
    env["GIT_CONFIG_COUNT"] = str(count)
    return env


HOSTILE = """[commit]
\tgpgsign = true
\tverbose = true
\ttemplate = \"{here}/no-such-template\"
[tag]
\tgpgsign = true
[gpg]
\tformat = ssh
[gpg "ssh"]
\tprogram = \"{here}/no-such-signer\"
[user]
\tsigningkey = \"{here}/no-such-key.pub\"
[core]
\thooksPath = \"{here}/hooks\"
\tautocrlf = true
\tsafecrlf = true
\teditor = false
[init]
\ttemplateDir = \"{here}/template\"
\tdefaultBranch = trunk
[pull]
\trebase = true
\tff = only
[merge]
\tff = only
[push]
\tdefault = nothing
[status]
\tshort = true
\tbranch = true
[log]
\tshowSignature = true
[diff]
\tnoprefix = true
[color]
\tui = always
"""


def hostile(folder: Path, env: dict | None = None) -> dict:
    """A copy of the environment naming a git config no selftest may lean on, written into `folder`.

    The machine it plays signs every commit with a signer that is gone, has no name, runs its own failing
    pre-commit and commit-msg (core.hooksPath) and plants one in every new repo (init.templateDir), turns line
    ends, calls the first branch trunk and reshapes what status, log and diff print. Each of these broke
    selftests that passed here: 41 of 290 on 2026-12-04, found by running them all under each. The bench runs
    every piece's selftest in this environment, so a throwaway repo that takes the machine's config fails at
    the commit gate and not on somebody's computer. The text encoding is ASCII too, where the system has a C
    locale: a file read or written with no encoding named fails here as it does on such a machine."""
    folder = Path(folder).resolve()
    for hooks, names in ((folder / "hooks", ("pre-commit", "commit-msg")), (folder / "template" / "hooks", ("pre-commit",))):
        hooks.mkdir(parents=True, exist_ok=True)
        for name in names:
            (hooks / name).write_bytes(b"#!/bin/sh\necho 'a hook of the machine: a throwaway repo must not run it' >&2\nexit 1\n")
            os.chmod(hooks / name, 0o755)
    (folder / "gitconfig").write_text(HOSTILE.format(here=folder.as_posix().replace("\\", "\\\\").replace('"', '\\"')), encoding="utf-8")   # quoted there: a#b, a;b
    env = {key: value for key, value in (os.environ if env is None else env).items() if key not in LENT}   # as unsigned()
    for key in [key for key in env if key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) or key in (
            "GIT_CONFIG_COUNT", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL")]:
        del env[key]
    env.update(GIT_CONFIG_GLOBAL=str(folder / "gitconfig"), GIT_CONFIG_NOSYSTEM="1", LC_ALL="C", LANG="C", PYTHONUTF8="0")
    env.pop("PYTHONIOENCODING", None)
    return env


def repo_arg(args: list, doc: str | None, flags: tuple | None = None) -> Path:
    """The repo an install.py was given: its first argument. Refused before anything is written: no argument, a
    flag (`--help` is not a folder to make) or a path that is no folder; with `flags` (the options the piece has),
    a later argument that starts with `-` and is none of them too. The piece's own usage lines (the indented
    `python ...` lines of its docstring) are printed instead."""
    odd = [arg for arg in args[1:] if arg.startswith("-") and arg not in flags] if flags is not None else []
    if args and not args[0].startswith("-") and Path(args[0]).is_dir() and not odd:
        return Path(args[0])
    why = f"{odd[0]} is not an option of this piece" if odd else f"{args[0]} is not a folder" if args else "no repo was given"
    raise SystemExit(f"REFUSED: {why}. Nothing was written." + usage_lines(doc))


def unmade_repo(script: Path, usage: bool = True) -> list:
    """For an install.py's selftest: what went wrong when it was run with no repo, with a flag and with a path that
    is no folder, each from an empty folder. A refused run exits 1, prints its usage and leaves no folder behind.
    usage=False (the bench, over every piece) asks only that the flag and the path leave nothing behind."""
    import tempfile
    if str(LOADOUT) not in sys.path:
        sys.path.insert(0, str(LOADOUT))
    import warmrun

    bad = []
    for args in ([], ["--help"], ["no/such"])[0 if usage else 1:]:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
            # warm (warmrun.py): the bench runs this for every piece, twice, ~60 ms of interpreter start each
            done = warmrun.shared().run([sys.executable, "-B", str(script), *args], cwd=empty, capture=True)
            left, run = sorted(path.name for path in Path(empty).iterdir()), f"`install.py {' '.join(args)}`".replace(" `", "`")
            bad += [f"{run} was not refused (exit {done.returncode})"] * (usage and (done.returncode != 1 or "REFUSED" not in done.stderr))
            bad += [f"{run} printed no usage line"] * (usage and "usage: python " not in done.stderr)
            bad += [f"{run} left {', '.join(left)} behind"] * bool(left)
    return bad


def selftest() -> int:
    import tempfile

    global OWNER_FILE
    problems = []
    problems += ["usage lines lost to 3.13's docstring dedent"] * (usage_lines("a: b.\n\npython -B install.py <repo>   x\n")
                                                                    != "\nusage: python -B install.py <repo>   x")
    problems += ["prose read as usage"] * (usage_lines("a: b.\n\n    python x\nthe python way\n") != "\nusage: python x")
    os.environ.pop("GHM_OWNER", None)                  # this PC's own name stays out of the test
    os.environ.update(GIT_DIR="x/.git", GIT_PREFIX="a/")
    own_repo()                                          # the repo of a commit under way stays out too, when a hook runs this
    lent_left = [key for key in LENT if key in os.environ]
    with tempfile.TemporaryDirectory() as tmp:
        OWNER_FILE, repo = Path(tmp) / "home" / "owner.txt", Path(tmp) / "repo"
        try:
            merge(repo, deny=["Read(.env)"])
            problems.append("merge made a repo that was no folder")
        except SystemExit as stop:
            if repo.exists() or "usage:" in str(stop):
                problems.append("merge refused a repo that was no folder and still made it, or printed a usage that is no piece's")
        repo.mkdir()
        nameless = merge(repo, deny=["Read(.env)"]).get("env")
        name_owner("Ada Lovelace")
        named = merge(repo, deny=["Read(.env)"]).get("env")
        if owner() != "Ada Lovelace" or nameless is not None or named != {"GHM_OWNER": "Ada Lovelace"}:
            problems.append(f"the owner's name was not kept, or not written where hooks read it: {nameless}, {named}")
        os.environ["GHM_OWNER"] = "Zed"
        if owner() != "Zed":
            problems.append("GHM_OWNER did not win over the name on file")
        os.environ["GHM_OWNER"] = 'a "quoted": name'
        try:
            name_owner('a "quoted": name')
            problems.append("a name a note header cannot hold was taken")
        except SystemExit:
            if owner() != NOBODY:
                problems.append("a name a note header cannot hold was used")
        os.environ.pop("GHM_OWNER")
        OWNER_FILE = Path(tmp) / "home" / "nobody.txt"      # no name for the cases below: they count every key
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        if layer(repo, "price") is not None:
            problems.append("a missing layer file was read as something")
        (repo / ".claude" / "layers").mkdir(parents=True)
        (repo / ".claude" / "layers" / "price.json").write_text('{"next_turn_usd_cold": 0.5}\n', encoding="utf-8")
        (repo / ".claude" / "layers" / "bad.json").write_text("not json", encoding="utf-8")
        (repo / ".claude" / "layers" / "list.json").write_text("[1, 2]", encoding="utf-8")
        if layer(repo, "price") != {"next_turn_usd_cold": 0.5}:
            problems.append("layer did not read a published layer file")
        if layer(repo, "bad") is not None or layer(repo, "list") is not None:
            problems.append("layer read a file that is not a JSON object as a layer")
        for name in ("../price", "Price", "price2", ""):
            try:
                layer(repo, name)
                problems.append(f"layer accepted the role name {name!r}")
            except ValueError:
                pass
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        plugins(repo, {"a@m": False, "b@m": False})
        merge(repo, deny=["Read(.env)"])
        if plugins(repo, {"a@m": True, "c@m": False}) != {"a@m": False, "b@m": False, "c@m": False}:
            problems.append("plugins changed a switch already set, or dropped one")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text(json.dumps({
            "model": "opus", "env": {"X": "1"}, "permissions": {"allow": ["Bash(ls)"], "deny": ["Read(.env)"]},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "a"}]}]}}), encoding="utf-8")
        b = {"hooks": [{"type": "command", "command": "b"}]}
        merge(repo, {"Stop": [b], "SessionStart": [b]}, ["Read(.env)", "Bash(rm -rf*)"])
        merge(repo, ask=["Bash(git commit*)"])
        out = merge(repo, {"Stop": [b]}, ["Bash(rm -rf*)"], ["Bash(git commit*)", "Bash(git push*)"])
        commit = ["Bash(git commit*)", "PowerShell(git commit*)", "Bash(git -C * commit*)", "PowerShell(git -C * commit*)"]
        if out["permissions"]["ask"] != commit + [rule.replace("commit", "push") for rule in commit]:
            problems.append("ask is not the union in order, in every form: " + str(out["permissions"]["ask"]))
        if out.get("model") != "opus" or out.get("env") != {"X": "1"}:
            problems.append("a key it was not given changed")
        if env(repo, {"X": "2", "Y": "3"}) != {"X": "1", "Y": "3"}:
            problems.append("env changed a variable already set, or did not add a new one")
        if out["permissions"]["allow"] != ["Bash(ls)"]:
            problems.append("permissions.allow changed")
        if out["permissions"]["deny"] != ["Read(.env)", "Bash(rm -rf*)", "PowerShell(rm -rf*)"]:
            problems.append("deny is not the union in order: " + str(out["permissions"]["deny"]))
        if [g["hooks"][0]["command"] for g in out["hooks"]["Stop"]] != ["a", "b"]:
            problems.append("an existing Stop hook was dropped, or a group was added twice")
        if out["hooks"]["SessionStart"] != [b]:
            problems.append("a new event was not added")
        if b["hooks"][0].get("timeout") != LIMIT or "timeout" in out["hooks"]["Stop"][0]["hooks"][0]:
            problems.append("a hook it wrote has no time limit, or one it did not write was given one")
        old, new = ({"matcher": "Bash", "hooks": [{"type": "command", "command": f"python {flags}x.py --stop"}]}
                    for flags in ("-B ", "-S -B "))
        merge(repo, {"PreToolUse": [old, b]})
        if merge(repo, {"PreToolUse": [new]})["hooks"]["PreToolUse"] != [new, b]:
            problems.append("a hook given new python flags was doubled or moved")
        warm = {"matcher": "Bash", "hooks": [{"type": "command", "command": WARM_HOOK + new["hooks"][0]["command"]}]}
        merge(repo, {"PreToolUse": [warm, b]})
        if merge(repo, {"PreToolUse": [json.loads(json.dumps(new))]})["hooks"]["PreToolUse"] != [warm, b]:
            problems.append("a hook wired warm (hookd) was doubled, moved or unwired by its plain form")
        check(repo, ["python t.py"], "kit")
        check(repo, ["python t.py", "python u.py"], "kit")
        listed = [line for line in (repo / CHECKS).read_text(encoding="utf-8").splitlines() if line[:1] not in "#"]
        if listed != ["python t.py", "python u.py"] or CHECKS not in (repo / PROTECTED).read_text(encoding="utf-8"):
            problems.append("check did not add each command once, or left the list unprotected: " + str(listed))
        (repo / ".gitignore").write_text("x/\n", encoding="utf-8")
        ignore(repo, ["y/", "x/"], "kit")
        ignore(repo, ["y/"], "kit")
        if (repo / ".gitignore").read_text(encoding="utf-8").splitlines() != ["x/", "", "# added by kit", "y/"]:
            problems.append("ignore did not append once: " + repr((repo / ".gitignore").read_text()))
        for cut in ("\N{LINE SEPARATOR}", "\N{PARAGRAPH SEPARATOR}", "\x85", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e"):   # git cuts only at \n
            (repo / ".gitignore").write_text(f"/a{cut}b/\n", encoding="utf-8")
            ignore(repo, ["/a", "y/"], "kit")
            rows = (repo / ".gitignore").read_text(encoding="utf-8").split("\n")
            if rows[0] != f"/a{cut}b/" or "/a" not in rows:
                problems.append(f"an ignore line with {cut!r} was cut, or read as the line /a: " + repr((repo / ".gitignore").read_text()))
        allow_new(repo, [".obsidian/*"])
        allow_new(repo, [".obsidian/*"])
        if (repo / "config/allowed-new.txt").read_text(encoding="utf-8") != ".obsidian/*\n":
            problems.append("allow_new did not add exactly once")
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "o"}}}), encoding="utf-8")
        mcp_server(repo, "graphify", {"command": "g"})
        servers = json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
        if set(servers) != {"other", "graphify"}:
            problems.append("mcp_server dropped another server")
        old, new, other = ({"matcher": m, "hooks": [{"type": "command", "command": c}]}
                           for m, c in (("Bash", "python x_y.py"), ("Bash|PowerShell", "python x_y.py"), ("Read", "python z.py")))
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"PostToolUse": [old, new, other]}}), encoding="utf-8")
        gone = unhook(repo, "x_y.py", "Bash")
        left = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
        if gone != 1 or left != [new, other]:
            problems.append("unhook with a matcher did not remove exactly the group on that matcher, in place")
        if unhook(repo, "x_y.py") != 1 or unhook(repo, "z.py") != 1 or json.loads(
                (repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]:
            problems.append("unhook without a matcher did not remove every group that names the script")
        live = {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/loadout/kits/k/k.base/k_hook.py" --go'}]}
        copy = {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/k_hook.py" --go'}]}
        old_place = {"hooks": [{"type": "command", "command": 'python -B "C:/GithubMaster/loadout/kits/k/k.base/k_hook.py" --go'}]}
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [live]}}), encoding="utf-8")
        merge(repo, {"SessionStart": [json.loads(json.dumps(copy))]})
        held = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        if [h["command"] for g in held for h in g["hooks"]] != [live["hooks"][0]["command"]]:
            problems.append("a hook that runs where it lives got its .claude/hooks copy beside it, or was replaced by it")
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [old_place]}}), encoding="utf-8")
        merge(repo, {"SessionStart": [json.loads(json.dumps(copy))]})
        held = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        if [h["command"] for g in held for h in g["hooks"]] != [copy["hooks"][0]["command"]]:
            problems.append("a hook at another PC's path was not replaced in place by the copy's hook")
        doc, absent = "What it does.\n\n    python install.py <repo>\n    python install.py --selftest\n\nMore.\n", Path(tmp) / "no" / "such"
        if repo_arg([str(repo), "--help"], doc) != repo:
            problems.append("repo_arg did not return a repo that is a folder")
        if repo_arg([str(repo), "--keep", "Tool"], doc, flags=("--keep",)) != repo:
            problems.append("repo_arg refused an option the piece has")
        for args in ([], ["--help"], ["--selftest", str(repo)], [str(absent)], [str(repo), "--keep", "--help"]):
            try:
                repo_arg(args, doc, flags=("--keep",))
                problems.append(f"repo_arg took {args} as a repo")
            except SystemExit as stop:
                if not str(stop).startswith("REFUSED: ") or "usage: python install.py <repo>\n       python install.py --selftest" not in str(stop):
                    problems.append(f"repo_arg refused {args} without the usage lines: {stop}")
        if absent.parent.exists():
            problems.append("repo_arg made a folder for a path it refused")
    for line in problems:
        print("  " + line, file=sys.stderr)
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:           # planted: a machine that signs every commit, its signer gone
        config, repo = Path(tmp) / "gitconfig", Path(tmp) / "repo"
        config.write_text("[user]\n name = t\n email = t@t\n signingkey = /no/such/key.pub\n[commit]\n gpgsign = true\n"
                          "[tag]\n gpgsign = true\n[gpg]\n format = ssh\n[gpg \"ssh\"]\n program = /no/such/signer\n", encoding="utf-8")
        gone = {**os.environ, "GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_COUNT": "1",
                   "GIT_CONFIG_KEY_0": "core.autocrlf", "GIT_CONFIG_VALUE_0": "false"}
        repo.mkdir()

        def commit(env: dict) -> int:
            try:
                subprocess.run(["git", "init", "-q"], cwd=repo, env=env, capture_output=True)
                return subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "t"], cwd=repo, env=env,
                                      capture_output=True).returncode
            except OSError:
                return -1
        if commit(gone) > 0:                              # git older than GIT_CONFIG_GLOBAL signs nothing here: no proof either way
            calm = unsigned(gone)
            if commit(calm):
                problems.append("unsigned(): a commit still failed on a machine whose signer is gone")
            if calm.get("GIT_CONFIG_COUNT") != "3" or calm.get("GIT_CONFIG_KEY_0") != "core.autocrlf":
                problems.append(f"unsigned() lost a key already passed in the environment: {calm.get('GIT_CONFIG_COUNT')}")
            if unsigned(calm) != calm:
                problems.append("unsigned() twice is not unsigned() once")
            if "GIT_CONFIG_COUNT" in gone and gone["GIT_CONFIG_COUNT"] != "1":
                problems.append("unsigned() changed the environment it was given")
        machine, repo2 = hostile(Path(tmp) / "a#b;c machine"), Path(tmp) / "repo2"   # a name git would cut at # or ; unquoted
        repo2.mkdir()

        def git(*args: str, env: dict = machine) -> subprocess.CompletedProcess:
            return subprocess.run(["git", *args], cwd=repo2, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if shutil.which("git"):                              # no git here: nothing to prove, and that is said
            git("init", "-q")
            naive = git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "t").returncode
            planted = (repo2 / ".git" / "hooks" / "pre-commit").is_file()
            if naive > 0 and not planted:
                problems.append("hostile(): the machine's template planted no hook in a new repo")
            if git("config", "--global", "core.hooksPath").stdout.strip() != (Path(tmp).resolve() / "a#b;c machine" / "hooks").as_posix():
                problems.append("hostile(): a folder named with # or ; was cut in the config")
            if naive == 0 and git("config", "--global", "commit.gpgsign").stdout.strip() == "true":
                problems.append("hostile(): a commit that takes the machine's config went through")
            if naive > 0 and git("commit", "-q", "--allow-empty", "--no-verify", "-m", "t", env=unsigned(
                    {**machine, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})).returncode:
                problems.append("hostile(): no commit can be made at all, so every selftest would fail under it")
        else:
            print("  (no git on PATH: hostile() and unsigned() were not proven against a real commit)")
        if hostile(Path(tmp) / "machine", {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.name", "GIT_CONFIG_VALUE_0": "x"}).get("GIT_CONFIG_KEY_0"):
            problems.append("hostile() kept a git key the caller's environment passed")
        if unsigned({"GIT_CONFIG_COUNT": "junk"}).get("GIT_CONFIG_COUNT") != "2":
            problems.append("unsigned() did not survive a GIT_CONFIG_COUNT that is no number")
        lent = unsigned({"GIT_DIR": "x/.git", "GIT_WORK_TREE": "x", "GIT_INDEX_FILE": "x/.git/index", "GIT_PREFIX": "a/", "PATH": "p"})
        if set(lent) & set(LENT) or lent.get("PATH") != "p":
            problems.append("unsigned() passed on the repo git lends a hook, or dropped something else")
        if lent_left:
            problems.append(f"own_repo() left {lent_left} in the environment")
        for junk in ("junk", "-3"):
            kept = unsigned({"GIT_CONFIG_COUNT": junk, "GIT_CONFIG_KEY_0": "user.name", "GIT_CONFIG_VALUE_0": "x"})
            if (kept.get("GIT_CONFIG_KEY_0"), kept.get("GIT_CONFIG_VALUE_0"), kept.get("GIT_CONFIG_COUNT")) != ("user.name", "x", "3"):
                problems.append(f"unsigned() wrote over a key passed beside a count of {junk}")
    with tempfile.TemporaryDirectory() as tmp:            # a widened matcher replaces the old group, never doubles it
        line = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/w.py"'
        other = {"matcher": "Write", "hooks": [{"type": "command", "command": "python -B other.py"}]}
        (Path(tmp) / ".claude").mkdir()
        (Path(tmp) / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [
            {"matcher": "Write|Edit", "hooks": [{"type": "command", "command": line}]}, other]}}), encoding="utf-8")
        taken = rewire(Path(tmp), line, {"PreToolUse": "Write|Edit|Bash"})
        merge(Path(tmp), {"PreToolUse": [{"matcher": "Write|Edit|Bash", "hooks": [{"type": "command", "command": line}]}]})
        left = json.loads((Path(tmp) / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        if taken != 1 or [g.get("matcher") for g in left] != ["Write", "Write|Edit|Bash"]:
            problems.append(f"rewire left a widened hook twice, or took another hook out: {[g.get('matcher') for g in left]}")
        if rewire(Path(tmp), line, {"PreToolUse": "Write|Edit|Bash"}) != 0:
            problems.append("rewire took out the group on the very matcher it wires")
        here = {"matcher": "Write", "hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/loadout/w.py"'}]}
        (Path(tmp) / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [here]}}), encoding="utf-8")
        if rewire(Path(tmp), line, {"PreToolUse": "Write|Edit|Bash"}) != 0:
            problems.append("rewire took out a hook that runs where it lives (GithubMaster's own)")
    with tempfile.TemporaryDirectory() as tmp:
        out, repo = Path(tmp) / "out", Path(tmp) / "repo"
        out.mkdir(), repo.mkdir(), (repo / ".claude").symlink_to(out)
        for write in (lambda: merge(repo, deny=["Read(.env)"]), lambda: place(Path(__file__).parent / "kits", repo, "hookkit.py")):
            try:
                write()
                problems.append("a .claude link out of the repo was written through")
            except SystemExit:
                pass
        (repo / ".claude").unlink(), (repo / ".claude").mkdir(), (repo / ".claude" / "inside").mkdir(), (repo / "config").symlink_to(repo / ".claude" / "inside")
        merge(repo, deny=["Read(.env)"])          # must pass: a link that stays inside the repo
        quote = os.name != "nt"                          # Windows forbids " in a file name; $ and backticks stay
        odd = Path(tmp) / ('a$(x)`y`"z' if quote else "a$(x)`y`z") / "tool.py"
        odd.parent.mkdir(), odd.write_text("", encoding="utf-8")
        command = start_hook(repo, odd)
        if '\\$(x)' not in command or '\\`y\\`' not in command or (quote and '\\"z' not in command):
            problems.append(f"a $ , backtick or quote in a tool's path is not escaped in its hook: {command}")
        own = repo / "loadout" / "toolGHM.py"
        own.parent.mkdir(), own.write_text("", encoding="utf-8")
        command = start_hook(repo, own)
        if not command.startswith('python -B "$CLAUDE_PROJECT_DIR/loadout/toolGHM.py"'):
            problems.append(f"a tool inside the repo is not named under a live $CLAUDE_PROJECT_DIR (escaped, it never runs): {command}")
    with tempfile.TemporaryDirectory() as tmp:            # Windows, planted: PATH names the WSL launcher first
        git_exe, bash_exe = Path(tmp) / "Git" / "cmd" / "git.exe", Path(tmp) / "Git" / "bin" / "bash.exe"
        wsl = {"bash": r"C:\Windows\System32\bash.exe", "git": str(git_exe)}
        bash_exe.parent.mkdir(parents=True)
        bash_exe.write_text("", encoding="utf-8")
        if git_bash("win32", wsl.get) != str(bash_exe.resolve()):
            problems.append(f"git_bash on Windows did not pick Git's bash over the WSL one: {git_bash('win32', wsl.get)}")
        if git_bash("win32", {"bash": wsl["bash"]}.get) is not None:
            problems.append("git_bash on Windows with no git fell back to the WSL bash")
        if git_bash("linux", {"bash": "/bin/bash"}.get) != "/bin/bash":
            problems.append("git_bash off Windows did not take the bash PATH names")
    # a workspace whose hooks run through a switchboard: start_hook and rewire reach the slots, not settings.json alone
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        def boarded(name: str, slot: dict) -> Path:
            made = Path(tmp) / name
            (made / ".claude" / "hooks").mkdir(parents=True)
            run = lambda event: {"hooks": [{"type": "command", "command": f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run {event}'}]}  # noqa: E731
            (made / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
                "SessionStart": [run("SessionStart")], "PreToolUse": [{"matcher": "Bash|Edit|Write", **run("PreToolUse")}]}}), encoding="utf-8")
            (made / ".claude" / "switchboard.json").write_text(json.dumps({"version": 1, "slots": [
                {"mode": "on", "cap": 0, "timeout": 60, **slot}]}), encoding="utf-8")
            return made
        slots_of = lambda made: json.loads((made / ".claude" / "switchboard.json").read_text(encoding="utf-8"))["slots"]  # noqa: E731
        one = boarded("one", {"id": "SessionStart:doctor", "event": "SessionStart", "matcher": "",
                              "command": 'python -B "/old/place/doctorGHM.py" --start "$CLAUDE_PROJECT_DIR"'})
        (one / "tools").mkdir()
        (one / "tools" / "doctorGHM.py").write_text("", encoding="utf-8")
        start_hook(one, one / "tools" / "doctorGHM.py")
        if [s["command"] for s in slots_of(one)] != ['python -B "$CLAUDE_PROJECT_DIR/tools/doctorGHM.py" --start "$CLAUDE_PROJECT_DIR"']:
            problems.append(f"start_hook left a slot's stale path, or added a second slot: {[s['command'] for s in slots_of(one)]}")
        line = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x_guard.py"'
        two = boarded("two", {"id": "PreToolUse:x_guard", "event": "PreToolUse", "matcher": "Edit", "command": line})
        (two / ".claude" / "hooks" / "x_guard.py").write_text("", encoding="utf-8")
        if rewire(two, line, {"PreToolUse": "Edit|Bash"}) != 1 or slots_of(two):
            problems.append(f"rewire left a slot on the old matcher: {slots_of(two)}")
        if rewire(boarded("three", {"id": "PreToolUse:x_guard", "event": "PreToolUse", "matcher": "Edit|Bash", "command": line}),
                  line, {"PreToolUse": "Edit|Bash"}) != 0:
            problems.append("rewire took out a slot already on the matcher asked for")
    print("SETTINGS MERGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    if "--limits" in sys.argv:
        print(f"time limit given to {limits(Path(sys.argv[sys.argv.index('--limits') + 1]))} hooks")
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
