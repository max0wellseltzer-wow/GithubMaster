"""Add to a repo's shared files without removing anything, so pieces stack in any order.

Every guard and kit writes the files other pieces also write through these four functions.
Each only appends what is missing, so a second install adds nothing and no piece can drop
another's entries.

    merge(repo, hooks, deny, ask)  .claude/settings.json: hook groups, deny and ask rules. A `Bash(...)` rule is
                                   written for PowerShell and for `git -C <folder>` too. A group that runs the
                                   same script with other python flags is replaced where it stands, so
                                   a newer installer run on an old workspace updates the hook and never
                                   doubles it. That re-run is the whole migrate step. Each hook it
                                   writes is given three times Claude Code's time limit (LIMIT), and
                                   one on a single tool call TOOL (LIMITS, LONGER)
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
    keeping(repo)                  around the installers of a stack or preset: the hook copies kept-local.txt names stay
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

import contextlib
import stat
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
ASLEEP = '[ -z "$%s" ] || '                         # before a hook that acts only when a setting is on: the shell ends it, no python starts
PYTHON_FLAGS = re.compile(r"^(?:\[ -z \"\$\w+\" \] \|\| )?(?:sh \"\$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun\" )?python(\s+-[A-Za-z]+)*\s+")
WARM_HOOK = 'sh "$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun" '    # loadout/hookd: the hook runs in a warm server
SCRIPT_FOLDER = re.compile(r'"?[^"\s]*[\\/]([\w.+-]+\.py)"?')      # "<any folder>/x.py" -> x.py
# A hook's `timeout`, in seconds. Claude Code gives a command hook 600, and 30 on UserPromptSubmit
# (code.claude.com/docs/en/hooks, read 2026-11-17). Every hook an installer writes gets three times that;
# a timeout already written on a hook is kept. Running an installer again stamps a workspace made before this.
# A hook on one tool call gets TOOL (2026-12-31): those hooks were measured at 15-122 ms, and a hook stuck on a git
# index.lock or the network held its tool call for up to the whole 1800 s. The old stamp, LIMIT on such a hook, is
# read as no choice and given TOOL (merge, limits); any other number written there is kept.
TOOL = 120
LIMIT, LIMITS = 1800, {"UserPromptSubmit": 90, "PreToolUse": TOOL, "PostToolUse": TOOL, "PostToolUseFailure": TOOL}
# One hook is allowed longer: cache.handoff's idle timer waits 50 minutes before it may speak, so it gets an hour
# (Max, 2026-11-24: "THe rule gets a exception for that hook."). Keyed by a part of the hook's command.
LONGER = {'idle_handoff.py" --wait': 3600,
          # run.long's long: message runs a whole leanp job inside the hook (route job: minutes), so it too gets an hour
          'long_mode.py"': 3600,
          # per-tool hooks that do slow work on purpose keep Claude Code's own 600: the judge's model call (150 s a
          # call), lift.reach's targeted pytest (120 s) and tests.autotest's run (GHM_TESTS_SECONDS)
          'judge_check.py': 600, 'lift_reach.py': 600, 'tests_hook.py': 600}


def restamp(event: str, hook: dict) -> bool:
    """Whether a timeout already on the hook is the old blanket stamp (LIMIT) where its event now gets less: such a
    number was never chosen for the hook, so it is replaced. Any other number someone wrote stays."""
    return hook.get("timeout") == LIMIT and limit(event, hook) < LIMIT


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
    """Write the settings whole (swap_in). Refused when the `.claude` folder it is in is a link (own_file), and when
    what would be written is more than this module's own reader takes (MAX_TEXT): an installer never writes a file
    the next installer refuses to read.
    Where the workspace runs a switchboard (.claude/switchboard.json), every plain hook written is moved into it
    as a slot first, so an installer run after `ghm context adopt` still stacks (kits/limit/switchboard)."""
    if target.parent.name == ".claude":
        own_file(target.parent.parent, target)
    board = target.with_name("switchboard.json")
    if target.name == "settings.json":
        unlist(target, settings)
    slots = None
    if target.name == "settings.json" and board.is_file():    # a switchboard workspace: new hooks become its slots
        slots = json.loads(board.read_text(encoding="utf-8-sig"))
        restamp_slots(slots)                                  # a slot on the old stamp: absorb keeps slots it has
        board_code = switchboard()                            # a start hook cache.startpack lists is not slotted twice
        settings = board_code.absorb(settings, slots, board_code.packed(target.parent.parent))
    text = jsontext(target, settings)
    if on_disk(text) > MAX_TEXT:                         # counted as the reader counts: bytes of the file
        raise SystemExit(f"REFUSED: {target} would hold more than {MAX_TEXT:,} bytes, which is more than is read back. "
                         f"{ends('It was left as it is.')}")
    if slots is not None:
        swap_in(board, json.dumps(slots, indent=2) + "\n")
    swap_in(target, text)


def unlist(target: Path, settings: dict) -> None:
    """Take out of `settings` each SessionStart hook the workspace's start list already runs (.claude/startpack.txt,
    read by kits/hookkit.hooks_in_force: the one reader of where hooks are listed). An installer sees its start hook
    missing from settings.json, adds it, and the hook then ran twice at every start: once from the list and once as
    a new hook or slot (found 2026-12-18 with doctor.base's start_hook on GithubMaster)."""
    starts = settings.get("hooks", {}).get("SessionStart") if isinstance(settings.get("hooks"), dict) else None
    if not starts or not target.with_name("startpack.txt").is_file():
        return
    source = lambda matcher: "" if matcher in (None, "*") else matcher  # noqa: E731
    listed = {(source(row["matcher"]), row["command"]) for row in piece(LOADOUT / "kits" / "hookkit.py").hooks_in_force(
        target.parent.parent, "SessionStart") if row["source"] == "startpack.txt"}
    kept = []
    for group in starts:
        left = [hook for hook in group.get("hooks", []) if (source(group.get("matcher")), hook.get("command")) not in listed]
        if left:
            kept.append({**group, "hooks": left})
    if kept:
        settings["hooks"]["SessionStart"] = kept
    else:
        del settings["hooks"]["SessionStart"]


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
    sound(Path(repo))                   # and when its settings are damaged, before the piece writes its first file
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
    shells, and each git rule also as `git -C <folder> ...`. `Write(<path>)` beside its `Edit(<path>)` is left out:
    Claude Code matches no Write rule, only the Edit one, for every tool that edits, and says so in a line per rule at
    every start. Any other rule is returned as it is."""
    out = []
    for rule in rules:
        if rule.startswith("Write(") and "Edit" + rule[5:] in rules:
            continue
        typed = rule[5:-1] if rule.startswith("Bash(") else ""
        spelled = [typed] + ([typed.replace("git ", "git -C * ", 1)] if typed.startswith("git ") else [])
        out += [f"{shell}({form})" for form in spelled for shell in ("Bash", "PowerShell")] if typed else [rule]
    return out


def protect(paths: list) -> list:
    """One path or glob per entry -> its Edit and Write deny rules (the pair every protected file needs)."""
    return [f"{tool}({path})" for path in paths for tool in ("Edit", "Write")]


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
                if restamp(event, hook):
                    hook["timeout"] = limit(event, hook)
            same = [i for i, old in enumerate(have) if script(old) == script(group)]
            if same and runs_where_it_lives(have[same[0]]) and not runs_where_it_lives(group):
                continue                                      # it already runs where it lives: no copy beside it
            if same and all(old.get("command", "") == WARM_HOOK + new.get("command", "") for old, new in
                            zip(have[same[0]].get("hooks", []), group.get("hooks", []))):
                continue                                      # it already runs warm (hookd): kept as wired
            if same:
                for new, old in zip(group.get("hooks", []), have[same[0]].get("hooks", [])):
                    if "timeout" in old and not restamp(event, old):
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
    """Give every hook already in the settings the time limit, and a per-tool hook still on the old stamp its own
    (restamp). For a workspace wired by hand, whose hooks no installer writes (`python settings_merge.py --limits
    <repo>`). Returns how many hooks got one."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    bare = [(event, hook) for event, groups in settings.get("hooks", {}).items() for group in groups
            for hook in group.get("hooks", []) if "timeout" not in hook or restamp(event, hook)]
    for event, hook in bare:
        hook["timeout"] = limit(event, hook)
    board = target.with_name("switchboard.json")     # its slots are hooks too: save() restamps them and re-wires the
    slotted = restamp_slots(json.loads(board.read_text(encoding="utf-8-sig"))) if board.is_file() else 0   # outer one
    if bare or slotted:
        save(target, settings)
    return len(bare) + slotted


def restamp_slots(board: dict) -> int:
    """Give each switchboard slot still on the old stamp its event's limit (restamp), in place; how many. The switchboard
    runs a slot with its own timeout and gives its outer hook the longest slot's plus 30 (switchboard.wire), so a
    per-tool slot left at LIMIT held its tool call for the whole 1800 s however the outer hooks were stamped."""
    slots = [s for s in board.get("slots", []) if isinstance(s, dict) and restamp(s.get("event", ""), s)]
    for slot in slots:
        slot["timeout"] = limit(slot["event"], slot)
    return len(slots)


LOADOUT = Path(__file__).resolve().parent


_PIECES: dict = {}


def _pieces(root: Path, fresh: bool = False) -> dict:
    """Every piece under root by name, from one walk of the tree. find_piece walked the tree once per name: the bench
    names 307 pieces at import, and each walk took ~35 ms, so `import benchGHM` cost 7-11 s, paid again by every
    process that imports it (2026-12-04). A real loadout/ is kept between calls, another checkout's too (the doctor of
    one examining another walked it 571 times, 60 s of 78, 2026-12-25); a selftest's temp root is not."""
    key = Path(root).resolve()
    if fresh or key not in _PIECES:
        found: dict = {}
        homes = []
        for folder, inside, files in os.walk(root):
            if "install.py" in files:
                homes.append(Path(folder))
            # a piece or a skill holds no other piece: stop there, or skills' exam folders alone are 4,000 to open
            inside[:] = [] if "install.py" in files or "SKILL.md" in files else [name for name in inside if name != "__pycache__"]
        for home in sorted(homes):
            found.setdefault(home.name, []).append(home)
        if key != LOADOUT and not (key / "settings_merge.py").is_file():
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
    card = root.parent / "lens.json"
    whole = f" (a small GithubMaster, made for {', '.join(json.loads(card.read_text(encoding='utf-8'))['for'])}: this piece was left out of it. " \
            f"The whole one: {json.loads(card.read_text(encoding='utf-8'))['source']})" if card.is_file() else ""
    raise LookupError(f"{name}: no piece of that name under {root}{whole}")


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
    before anything is written: a repo that is no folder (a mistyped path is not made), a file the piece lacks,
    settings that do not parse (sound: the hook could not be wired after the copy), `.claude` or `.claude/hooks`
    that is a link, or a folder where one of the copies goes (own_file, asked for every name before the first is
    copied). A copy already there is replaced, and so is a link at its name (swap_in): what the link points at is
    not touched. A name is a file's own name: one with a folder part or a root would be written somewhere ready()
    was not asked about. Returns the first copy."""
    repo, missing = Path(repo).resolve(), [name for name in names if not (Path(piece) / name).is_file()]
    apart = [name for name in names if Path(name).name != name or name in (".", "..")]
    if apart:          # `dest / name` with a rooted name is that name, and one with a folder part goes below or beside hooks
        raise SystemExit(f"REFUSED: {', '.join(apart)} is not a file's own name (no folder, no root). {ends()}")
    if not repo.is_dir() or missing:
        raise SystemExit(f"REFUSED: {repo} is not a folder. {ends()}" if not repo.is_dir() else
                         f"REFUSED: {piece} lacks {', '.join(missing)}. {ends()}")
    dest = repo / ".claude" / "hooks"
    ready(repo, *(f".claude/hooks/{name}" for name in names))
    for name in names:
        swap_in(dest / name, (Path(piece) / name).read_bytes())
    return dest / names[0]


def kept_local(hooks: Path) -> dict:
    """`.claude/hooks/kept-local.txt`'s lines, file name to the fingerprint of the GithubMaster copy its local edits were merged onto. A copy
    kept on purpose (brain's owner-only start reports, Max 2026-12-05) is no fault while GithubMaster's copy is still
    that one; once GithubMaster's changes it is told again, so the newer copy gets merged in, not silently missed."""
    place = hooks / "kept-local.txt"
    lines = place.read_text(encoding="utf-8", errors="replace").splitlines() if place.is_file() else []
    return {parts[0]: parts[1] for parts in (line.split(None, 2) for line in lines if line.strip() and not line.startswith("#"))
            if len(parts) >= 2}


@contextlib.contextmanager
def keeping(repo: Path):
    """Around the installers of a stack or a preset: a hook copy the owner keeps different (kept_local) is put back as it
    was, and said in one line. Installers copy their files in some ninety places of their own, so it is held here: until
    2026-12-31 `ghm apply` wrote GithubMaster's copy over it without a word, and the doctor called that alive."""
    hooks = Path(repo) / ".claude" / "hooks"
    mine = {hooks / name: (hooks / name).read_bytes() for name in kept_local(hooks) if (hooks / name).is_file()}
    try:
        yield
    finally:
        back = [path for path, held in mine.items() if not path.is_file() or path.read_bytes() != held]
        for path in back:
            swap_in(path, mine[path])
        if back:
            print(f"KEPT {', '.join(path.name for path in back)}: your own copy, named in .claude/hooks/kept-local.txt "
                  "(`ghm upstream <folder>` brings GithubMaster's changes into it)")


def model_skills(repo: Path) -> dict[str, str]:
    """{skill folder: its frontmatter} for each `.claude/skills/*/SKILL.md` the model is shown at start. Left out: a
    skill whose frontmatter says `disable-model-invocation: true`, and one the repo's settings.json `skillOverrides`
    marks `user-invocable-only`: the user can still call those, but their lines are never in the model's listing."""
    try:
        overrides = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")).get("skillOverrides") or {}
    except (OSError, ValueError, AttributeError):
        overrides = {}
    seen = {}
    for page in sorted((repo / ".claude" / "skills").glob("*/SKILL.md")):
        head = re.match(r"\A\ufeff?---\n(.*?)\n---", page.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"), re.S)
        lines = head.group(1).splitlines() if head else []
        name = next((ln.split(":", 1)[1].strip().strip("\"'") for ln in lines if ln.startswith("name:")), "") or page.parent.name
        if any(re.fullmatch(r"disable-model-invocation:\s*[\"']?true[\"']?\s*", ln) for ln in lines):
            continue
        if "user-invocable-only" in (overrides.get(name), overrides.get(page.parent.name)):
            continue
        seen[page.parent.name] = "\n".join(lines)
    return seen


def skill_bytes(head: str) -> int:
    """Bytes a skill's frontmatter puts in the model's listing: its `name:` and `description:` lines, and the
    indented lines that carry a value on (a folded `description: >-` holds its text there: counted since 2026-12-14,
    the key line alone before, so semgrep's 714 B description read as 28 B). A continuation line counts stripped,
    plus one byte for the space or newline that joins it."""
    total, on = 0, False
    for line in head.splitlines():
        if line[:1] in (" ", "\t") or (on and not line.strip()):
            total += len(line.strip().encode()) + 1 if on and line.strip() else 0
            continue
        on = line.startswith(("name:", "description:"))
        total += len(line.encode()) if on else 0
    return total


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


def kit(piece: Path, repo: Path, script: str, hooks: dict, args: str = "", unless: str = "") -> Path:
    """Install a kit built on kits/hookkit.py: copy its script and hookkit beside it, then wire `hooks`
    ({event: matcher or ""}) to run the script. Returns the copied script. `unless`: a variable the script does nothing
    without on these events; while it is empty the shell that runs every hook line ends there, and python never starts."""
    copied = place(piece, repo, script)
    place(LOADOUT / "kits", repo, "hookkit.py")
    line = (ASLEEP % unless if unless else "") + f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{script}"' + (f" {args}" if args else "")
    rewire(Path(repo).resolve(), line, hooks)
    merge(Path(repo).resolve(), {name: [{**({"matcher": match} if match else {}),
                                        "hooks": [{"type": "command", "command": line}]}]
                                 for name, match in hooks.items()})
    return copied


def our_git_hook(text: str) -> bool:
    """Is this whole hook one that git_hook wrote (as it writes it now, or in the four lines it wrote until 2026-12-28)? One
    with a line of somebody's own in it is not: nothing here may write over it or take it out."""
    return bool(re.fullmatch(r"#!/bin/sh\n# GithubMaster: runs the guard copied into the git folder\.[^\n]*\n"
                             r'(?:PY=[^\n]*\nexec [^\n]*|for PY in [^\n]*; done\nexit 0)\n?', text.replace("\r\n", "\n")))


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
    ours = '#!/bin/sh\n# GithubMaster: runs the guard copied into the git folder. `--no-verify` skips it, as it skips any git hook.\n'
    # tried before it is trusted: on Windows `python3` is often a stub that only opens the Store, and would stop every commit
    # four lines in all: `ghm uninstall` knows a hook of ours by them
    body = ours + f'for PY in python3 python py; do "$PY" -S -c "" 2>/dev/null && exec "$PY" -S -B "{(kept / runs).as_posix()}" "$@"; done\nexit 0\n'
    hook = hooks / name
    if hook.is_file() and not our_git_hook(hook.read_text(encoding="utf-8", errors="replace")):
        return f"left alone: {hook} is already a hook that is not this one; add the line yourself: {runs}"
    hooks.mkdir(parents=True, exist_ok=True)
    hook.write_text(body, encoding="utf-8", newline="\n")
    hook.chmod(0o755)                      # git skips a hook without the x bit on Linux and macOS
    return f"{name} written: {hook}"


def unhook_scripts(repo: Path, needle: str, matcher: str | None = None, script: bool = False) -> int:
    """Remove every hook whose command mentions `needle` (with `script`: every hook that RUNS the house's script of
    that file name, as runs() reads a line; a tool that takes a whole piece out names its scripts so): from each group that holds one, only those hooks go, and a
    group goes once no hook is left in it. For a piece retiring its OWN old hook when it is run on an older workspace;
    never for another piece's. A hook that does not mention the needle stays, even in the same group (attack round 10:
    a group holding this piece's hook and another person's lost both). An event goes when this call emptied it.
    Returns how many hooks were removed. A needle that is empty or only spaces is REFUSED (ValueError) before anything
    is read: "" is in every command, so it would remove every hook of every event (attack round 10).
    A piece whose hook kept its command and changed only its matcher names the old `matcher`: without it the
    hook it has now is removed too and added back at the end of the list, so a second install moves it.
    The needle must not be part of the line the piece wires NOW, nor of anything another hook could hold: every
    install would then remove those too and reset a limit someone tuned (route.nerve did, round 7; it now rewrites
    its own whole line where it stands). Name the old script, or the old line whole."""
    if not needle.strip():
        raise ValueError("unhook needs a needle: an empty one is in every command, and would remove every hook")
    target = Path(repo) / ".claude" / "settings.json"
    settings = sound(repo)
    removed = 0
    for event, groups in list(settings.get("hooks", {}).items()):
        kept_groups = []
        for group in groups:
            hooks = group.get("hooks", [])
            if matcher is not None and matched(group) != matched({"matcher": matcher}):     # a missing matcher is "", and so is "*" (as merge reads it)
                kept_groups.append(group)
                continue
            left = [hook for hook in hooks if not (runs(hook, needle) if script else needle in hook.get("command", ""))]
            removed += len(hooks) - len(left)
            if len(left) == len(hooks):
                kept_groups.append(group)                # nothing in it names the needle
            elif left:
                kept_groups.append({**group, "hooks": left})     # the hooks that do not name it stay in their group
        if kept_groups:
            settings["hooks"][event] = kept_groups
        elif groups:                                     # an event THIS call emptied goes; one that was already an empty
            del settings["hooks"][event]                 # list is someone's own key and stays (round 8: it went too)
    if removed:
        save(target, settings)
    return removed


def unpermit(repo: Path, kind: str, rules: list) -> int:
    """Take rules out of permissions.<kind> in the repo's settings.json (a piece that stopped writing them).
    Returns how many went; the file is not written when none did."""
    target = repo_folder(repo) / ".claude" / "settings.json"
    if not target.is_file():
        return 0
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    have = settings.get("permissions", {}).get(kind, [])
    kept = [rule for rule in have if rule not in rules]
    if len(kept) == len(have):
        return 0
    settings["permissions"][kind] = kept
    save(target, settings)
    return len(have) - len(kept)


def unhook(repo: Path, needle: str, matcher: str | None = None, script: bool = False) -> int:
    """Remove every hook group whose command mentions `needle`. For a piece retiring its OWN old hook
    when it is run on an older workspace; never for another piece's. Returns how many were removed.
    A piece whose hook kept its command and changed only its matcher names the old `matcher`: without it the
    hook it has now is removed too and added back at the end of the list, so a second install moves it."""
    if script:                                   # the hooks that RUN the house's script of that name (the neural-lace branch)
        return unhook_scripts(repo, needle, matcher, script=True)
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


def append_lines(path: Path, lines: list, header: str = "", repo: Path | None = None) -> list:
    """Append each line not already in the file. Returns the lines added. REFUSED as addable says (a link, a folder,
    a pipe, more than MAX_TEXT bytes; with `repo`, also a link among the folders on the way: without it only the
    file's own name is looked at, so every caller that has the repo gives it). A line holding a line feed or a carriage
    return is refused by oneline (ValueError), before anything is written. The file is written whole under a
    new name and renamed into place (swap_in), never appended to where it lies, and never longer than MAX_TEXT (REFUSED
    then: the next call could not read it back). That refusal is made at this function's one write, so it comes
    after nothing of its own; a function that writes more than one thing asks for room first (ROOM_CALL above) and
    never meets it. A `.gitignore` that is a second name
    (a hard link) of a file outside the repo is left as it was outside, and nobody reads half a list. What the file
    held is kept byte for byte, whatever its encoding; the lines added are UTF-8."""
    oneline([*lines, *([header] if header else [])])
    data = addable(path, repo)
    # Lines end at "\n" and nowhere else, as git reads a .gitignore (a "\r" before it is not part of the line). Python's
    # splitlines() also cuts at a form feed, U+2028 and six more: a file ending in a form feed got the new line joined
    # to its last one, and a line that only CONTAINED the wanted text after one of those counted as already there; git
    # then ignored neither (attack round 7).
    have = data.split(b"\n")
    if have[-1] == b"":
        have.pop()                                       # the file ends with a line end, or is empty
    have = [line[:-1] if line.endswith(b"\r") else line for line in have]
    held = set(have)                                     # asked once per line given: a list made the cost lines x lines
    missing = list(dict.fromkeys(line for line in lines if line.encode("utf-8") not in held))     # once each: a line given
                                                         # twice in one call was written twice (round 8)
    if missing:
        block = ([header] if header and header.encode("utf-8") not in held else []) + missing
        lead = "\n" if data and (not data.endswith(b"\n") or have[-1]) else ""      # a blank line before the block, and never
                                                                                    # a line joined to a last one left open
        whole = data + (lead + "\n".join(block) + "\n").encode("utf-8")
        if len(whole) > MAX_TEXT:        # what addable refuses to read is not written: a list of exactly MAX_TEXT bytes took
            raise SystemExit(f"REFUSED: {path} would hold more than {MAX_TEXT:,} bytes with these lines, which is more "   # one more
                             f"than is read back. {ends('Nothing was added to it.')}")       # line, and every call after it was refused (attack round 14)
        swap_in(Path(path), whole)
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
    return append_lines(Path(repo) / ".gitignore", lines, "# added by " + by if by else "", repo)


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
    # A cloud session's own variables can hold an em dash; an ASCII Python raises before it starts any child with one.
    env = {key: value for key, value in env.items() if value.isascii()}
    for key in [key for key in env if key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) or key in (
            "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL")]:
        del env[key]
    env.update(GIT_CONFIG_GLOBAL=str(folder / "gitconfig"), GIT_CONFIG_NOSYSTEM="1", LC_ALL="C", LANG="C", PYTHONUTF8="0")
    env.pop("PYTHONIOENCODING", None)
    return env


def repo_arg(args: list, doc: str | None, flags: tuple | None = None) -> Path:
    """The repo an install.py was given: its first argument. Refused before anything is written: no argument, a
    flag (`--help` is not a folder to make) or a path that is no folder; with `flags` (the options the piece has),
    a later argument that starts with `-` and is none of them too, and a repo whose settings are damaged (sound: half
    of the installers copied their files in first and only then met them, 2026-12-24). The piece's own usage lines (the indented
    `python ...` lines of its docstring) are printed instead."""
    odd = [arg for arg in args[1:] if arg.startswith("-") and arg not in flags] if flags is not None else []
    if args and not args[0].startswith("-") and Path(args[0]).is_dir() and not odd:
        sound(Path(args[0]))            # damaged settings are refused here, before the piece copies its first file
        return Path(args[0])
    why = f"{odd[0]} is not an option of this piece" if odd else f"{args[0]} is not a folder" if args else "no repo was given"
    raise SystemExit(f"REFUSED: {why}. Nothing was written." + usage_lines(doc))


def unmade_repo(script: Path, usage: bool = True) -> list:
    """For an install.py's selftest: what went wrong when it was run with no repo, with a flag and with a path that
    is no folder, each from an empty folder, and with a repo whose settings do not parse. A refused run exits 1, prints
    its usage (or what is damaged) and leaves nothing behind.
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
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as hurt:       # a repo whose settings do not parse
        (Path(hurt) / ".claude").mkdir()
        (Path(hurt) / ".claude" / "settings.json").write_text('{"hooks": {', encoding="utf-8")
        done = warmrun.shared().run([sys.executable, "-B", str(script), hurt], cwd=hurt, capture=True)
        left = sorted(path.relative_to(hurt).as_posix() for path in Path(hurt).rglob("*") if path.is_file())
        bad += [f"damaged settings were not refused (exit {done.returncode})"] * (usage and (done.returncode != 1 or "does not parse" not in done.stderr))
        bad += [f"a repo with damaged settings was half installed: {', '.join(left)}"] * (done.returncode != 0 and left != [".claude/settings.json"])     # one that needs no settings may finish
    return bad


# ---- carried from the neural-lace branch (PR 188): names master did not have; NAME_lace is the branch's own
# ---- version of a name both had, used only by the code below


# python's own flags in front of the script: the letters that take nothing, and -X and -W with their value (glued or
# the next word). Not -c and not -m: they say WHAT runs, and `python -m guard` is no spelling of `python guard`
# (attack round 19: every letter was taken for a flag, and a flag with a value for none, so `python -X utf8 -B x.py`
# stayed beside the kit's line and the hook ran twice).
PYTHON_FLAGS_lace = re.compile(r"^python(?:\s+-(?:[bBdEiIOPqRsSuvx]+|[XW]\s*[^\s-]\S*))*\s+")


# "<any folder>/x.py" -> x.py. Tried once for each run of characters that are no quote and no space, from the run's
# start (the lookbehind): without it the same run was tried again from each of its characters, and a hook command
# of 40,000 characters with no .py in it, which a settings file a clone carries can hold, kept every installer
# for 27 s (attack round 8). The matches are the same: a match that starts inside a run also starts at its start.
SCRIPT_FOLDER_lace = re.compile(r"""["']?(?<![^"'\s])[^"'\s]*[\\/]([\w.+-]+\.py)["']?""")


SCRIPT_AT = re.compile(r"""["']?(?<![^"'\s])([^"'\s]*)[\\/][\w.+-]+\.py["']?""")        # the same word, for the folder it names (housed)


# What a hand leaves in a line it edits (tidy): quotes around text the shell reads the same without them (1, 2:
# letters, digits and . / : @ % + = , - and, in double quotes, the project's variable; wherever in the word the
# quotes stand), any other quoted string (3: kept as it is: a blank, or a sign the shell acts on outside quotes,
# `"a;b"`, `">out"`, `"*"`, `"$X"`, `'$HOME'`), a run of blanks (one space). Each alternative begins with another
# character or fails at once, so one pass. Until round 19 groups 1 and 2 took any text with no blank, and
# `python x.py "a;b"` was one spelling with `python x.py a;b`, which the shell runs as two commands.
# The project's variable in SINGLE quotes is the hook written wrong (bash hands python the name of the variable):
# read as the same hook, so that an install's line takes its place and does not run beside a broken one.
HAND_BLANKS = re.compile(r""""((?:[\w./:@%+=,-]|\$CLAUDE_PROJECT_DIR\b|\$\{CLAUDE_PROJECT_DIR\})*)"|'((?:[\w./:@%+=,-]|\$CLAUDE_PROJECT_DIR\b|\$\{CLAUDE_PROJECT_DIR\})*)'|("[^"]*"|'[^']*')|[ \t]+""")


LINE_ENDS = " \t\r\n"            # blanks and line ends: at either end of a hook's line they are no part of the command


# Both are asked "is this one in it" at every write, so both are kept by key, in the order they came: as lists they
# cost a walk of everything written so far for every write, and shown() a walk of every repo for every path it named.
# An installer has one repo and a handful of files; this module's own selftest has hundreds of each, and four fifths
# of its minute and a half went here (measured 2026-12-05: it took twice as long again in a deeper temp folder).
WRITTEN: dict = {}      # what this process has written or made through this module, in order: ends() names it


ROOTS: dict = {}        # the repos this process was asked to write in, each with its turn: a path is named relative to the one it is in


def wrote(*paths: Path) -> None:
    """Record a file this process has written or changed (or a folder it has made), once each, so that a REFUSED
    message that comes after can name it (attack round 11: a place() that copied a file, then a merge() that refused,
    said "Nothing was written.")."""
    for path in paths:                    # one file is one entry, by whichever of its names it was written (a repo given once
        WRITTEN.setdefault(os.path.realpath(path), Path(os.path.abspath(path)))     # through a link and once by its real path


def made(folder: Path) -> None:
    """mkdir -p, with each folder it makes recorded by wrote(): a folder left behind is a change a refusal must name."""
    folder = Path(folder)
    missing = [at for at in (folder, *folder.parents) if not at.exists()]
    folder.mkdir(parents=True, exist_ok=True)
    wrote(*reversed(missing))


def forget() -> None:
    """Start the record again. An installer run is one process, so nothing calls this in one; a selftest that runs
    several installs in one process calls it before each, so each case starts from nothing written."""
    WRITTEN.clear()
    ROOTS.clear()


def shown(path: Path) -> str:
    """`path` as a REFUSED message names it: relative to the repo it lies in when this process was given that repo,
    else the whole path."""
    path = Path(path)
    roots = [at for at in (path, *path.parents) if at in ROOTS]      # the repos it lies in; the one given last names it
    if roots:
        return path.relative_to(max(roots, key=ROOTS.get)).as_posix() or "."
    return path.as_posix()


def ends(said: str = "Nothing was written.") -> str:
    """The sentence that ends every REFUSED message (attack round 11). `said` (the default is "Nothing was written.")
    while this process has written or made nothing through this module, and otherwise what was written before the
    refusal: the first four paths, relative to their repo where they have one, then "and N more", and what to do:
    fix the cause and run again. It does not say to remove them: a file named here can be one a person had before
    (their settings.json, with a hook added). "Nothing was written." is never printed after a file was written."""
    if not WRITTEN:
        return said
    more = f" and {len(WRITTEN) - 4} more" if len(WRITTEN) > 4 else ""
    named = ", ".join(shown(path) for path in list(WRITTEN.values())[:4])
    return (f"Already written before this refusal: {named}{more}. The install is half done: fix the cause and run it "
            "again (it writes each file whole, so a second run finishes it).")


def stopped(kind, err, trace, then=sys.excepthook) -> None:
    """Python's own end of a program that stops on an error nobody caught, and then, when this process had written a
    file through this module, the same sentence a refusal ends with. An installer that failed half way on something
    it did not foresee (a full disk, a line that is no text) ended in a traceback that said nothing of the files it
    had already written (attack round 12). Nothing is added while nothing was written."""
    then(kind, err, trace)
    if WRITTEN:
        print("The install stopped on this error. " + ends(), file=sys.stderr)


def own_file(repo: Path, path: Path) -> Path:
    """`path`, a place inside `repo`, once it could be written as a file of the repo's own. A clone can carry any
    name as a link, a folder or a pipe. REFUSED, before anything is written, when a folder between the two is a
    link (an installer that followed it would write in someone else's folder: their own ~/.claude, for one) or is
    no folder at all, and when `path`, or the temporary name swap_in writes beside it, is a folder, a pipe or a
    device. A link at the file's own name passes: swap_in replaces it and never writes through it. A path with
    `..` in it is refused whole (round 7: allow_new(repo, ["../outside/x.py"]) added a line to a README outside)."""
    at = Path(repo)
    root = Path(os.path.abspath(repo))
    ROOTS.setdefault(root, len(ROOTS))                         # the repo a path is named relative to (shown)
    if ".." in Path(path).relative_to(repo).parts:      # relative_to compares names only: repo/../outside/x "is inside"
        raise SystemExit(f"REFUSED: {path} climbs out of the repo with `..`, and an installer writes only inside it. "
                         f"{ends()}")
    for part in Path(path).relative_to(repo).parts[:-1]:
        at = at / part
        if at.is_symlink():
            raise SystemExit(f"REFUSED: {at} is a link, and an installer writes only in the repo's own folders. "
                             f"{ends()}")
        if at.exists() and not at.is_dir():
            raise SystemExit(f"REFUSED: {at} is a file where an installer needs a folder. {ends()}")
    for name in (Path(path), Path(path).with_name(Path(path).name + ".tmp")):
        if not name.is_symlink() and name.exists() and not name.is_file():
            raise SystemExit(f"REFUSED: {name} is a folder (or a pipe or a device) where an installer writes a file. "
                             f"{ends()}")
    return Path(path)


MAX_TEXT = 16 * 1024 * 1024       # bytes of a file lines are added to: a list a person keeps is kilobytes


# A list has a size it is read at (MAX_TEXT) and room that is asked for BEFORE a first write, so no size is found out
# after one. Attack round 15: the refusal "these lines would make the list longer than is read back" was made inside
# append_lines, at the write; check() had by then written two lists and the settings, and a second run was refused at
# the same place for ever. Three amounts, each asked where nothing is written yet:
ROOM = MAX_TEXT // 16             # free in every list an installer names to ready(), before its first write


ROOM_CALL = MAX_TEXT // 32        # free in every list one function adds to (check, allow_new), before that function's first write


                                  # (a README's line is a courtesy: it asks for nothing, and is left out where it does not fit)
MAX_ADD = MAX_TEXT // 64          # bytes one call may add to a list: its lines, their line ends, and the blank line


def ready(repo: Path, *paths: str, lines: tuple = (), room: int | None = None) -> dict:
    """Ask this BEFORE THE FIRST WRITE of an installer that writes more than one thing: the settings as they stand
    (sound), once every path it will write, given from the repo's root, could be written as a file of the repo's own
    (own_file), and once every file it will add lines to (`lines`: .gitignore, a list under config/) could have them
    added (addable: stricter, because the lines join what the file already holds) and has `room` bytes free (ROOM
    when not given: an installer's ask; a function that asks for itself gives ROOM_CALL). An installer that found the
    third of its files blocked after copying two left half an install (attack round 5 of the neural lace: a folder at
    .claude/settings.json, at .gitignore, at a hook's name; round 6: a .gitignore that is a link; round 15: a list
    with no room for the lines)."""
    repo = Path(repo)
    settings = sound(repo)
    for path in paths:
        own_file(repo, repo / path)
    for path in lines:
        addable(repo / path, repo, ROOM if room is None else room)
    return settings


def addable(path: Path, repo: Path | None = None, room: int = 0) -> bytes:
    """What a file that lines are added to holds now, as bytes (b"" when it is not there yet). REFUSED when it is a
    link (what a link points at is not the repo's file to add to), a folder, a pipe or a device, when the temporary
    name beside it is one of those, when it holds more than MAX_TEXT bytes or has fewer than `room` bytes free below
    that, and, where `repo` is given, when a folder between the two is a link or no folder (own_file). Never refused
    for WHAT the bytes are: a list saved in another encoding still gets its line (attack round 6: a .gitignore that
    was not UTF-8 ended an install in a traceback after its hook files were copied)."""
    path = Path(path)
    if repo is not None:
        own_file(Path(repo), path)
    if path.is_symlink():
        raise SystemExit(f"REFUSED: {path} is a link, and lines are added only to a file of the repo's own. "
                         f"{ends('Nothing was added to it.')}")
    for name in (path, path.with_name(path.name + ".tmp")):
        if not name.is_symlink() and name.exists() and not name.is_file():
            raise SystemExit(f"REFUSED: {name} is a folder (or a pipe or a device) where lines are added to a file. "
                             f"{ends('Nothing was added to it.')}")
    if not path.exists():
        return b""
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_TEXT + 1)
    except OSError as error:
        raise SystemExit(f"REFUSED: {path} cannot be read ({(str(error) or type(error).__name__)[:80]}). "
                         f"{ends('Nothing was added to it.')}")
    if len(data) > MAX_TEXT:
        raise SystemExit(f"REFUSED: {path} holds more than {MAX_TEXT:,} bytes, and no list lines are added to is that "
                         f"long. {ends('Nothing was added to it.')}")
    if len(data) > MAX_TEXT - room:
        raise SystemExit(f"REFUSED: {path} holds {len(data):,} bytes, and lines are added only to a list of "
                         f"{MAX_TEXT - room:,} at most (room is asked for before the first write, so no list is found "
                         f"full after one). {ends('Nothing was added to it.')}")
    return data


def swap_in(target: Path, data: str | bytes) -> None:
    """Write `data` whole beside `target` under a name made new, then rename it over `target`: a session starting
    meanwhile never reads half a file, and a link a clone carries at `target` or at the temporary name is
    replaced, never written through (what it points at is not touched)."""
    made(target.parent)
    whole = target.with_name(target.name + ".tmp")
    if whole.is_symlink() or whole.exists():
        whole.unlink()
    handle_os = os.open(whole, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o666)
    with (os.fdopen(handle_os, "wb") if isinstance(data, bytes) else os.fdopen(handle_os, "w", encoding="utf-8")) as handle:
        handle.write(data)
    os.replace(whole, target)
    wrote(target)


def on_disk(text: str, line_end: str = os.linesep) -> int:
    """The bytes `text` is once swap_in has written it: text is written the system's way, so on Windows every line
    end is two bytes. A bound on what is written is counted in what the reader then counts: bytes of the file
    (Windows CI, 2026-12-04: a bound counted in characters let 4,208 bytes be written at a bound of 4,096)."""
    return len(text.encode("utf-8")) + text.count("\n") * (len(line_end.encode("utf-8")) - 1)


def written(value, most: int, line_end: str = os.linesep) -> int:
    """on_disk() of the text an installer writes for `value` (indented, and its last line end), counted piece by
    piece as the encoder makes it and no further than the first piece past `most`. The text itself is never held:
    measured by writing it out, a settings file of 16 MB that was 5 million empty lists 60 levels deep became 480 MB
    of indent, and an install used 6 s and 1.7 GB of memory to say REFUSED, on a PC that has 3.9 GB (attack round
    18). The same encoder with the same indent makes the pieces, so below `most` the number is on_disk's own."""
    extra, total = len(line_end.encode("utf-8")) - 1, 1 + len(line_end.encode("utf-8")) - 1
    for piece in json.JSONEncoder(indent=2).iterencode(value):
        total += len(piece) + piece.count("\n") * extra          # ensure_ascii: a character is a byte
        if total > most:
            break
    return total


MAX_DEPTH = 64          # levels of nesting taken from a settings file: Claude Code's own settings go about six deep


def deeper(value, most: int = MAX_DEPTH) -> bool:
    """True when value is nested more than `most` levels. Walked with a list, not by calling itself: text nested a
    thousand deep parses, and then writing it back fails half way through an install."""
    todo = [(value, 1)]
    while todo:
        item, level = todo.pop()
        if level > most:
            return True
        if isinstance(item, (dict, list)):
            todo += [(inner, level + 1) for inner in (item.values() if isinstance(item, dict) else item)]
    return False


def shape(settings: dict) -> str:
    """"" when every part of the settings this module edits has the shape it is edited as, else the first part that
    does not. Settings can parse and still be no settings (`{"hooks": []}`): merge then failed with a traceback
    AFTER place had copied the hook files in, which left half an install (attack round 5 of the neural lace)."""
    if deeper(settings):
        return f"it is nested more than {MAX_DEPTH} levels deep"
    for key in ("hooks", "permissions", "env", "enabledPlugins"):
        if not isinstance(settings.get(key, {}), dict):
            return f"`{key}` is not an object"
    for kind in ("deny", "ask"):
        if not isinstance(settings.get("permissions", {}).get(kind, []), list):
            return f"`permissions.{kind}` is not a list"
    for event, groups in settings.get("hooks", {}).items():
        if not isinstance(groups, list):
            return f"`hooks.{event[:40]}` is not a list"
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks", []), list):
                return f"a group of `hooks.{event[:40]}` is not an object holding a list of hooks"
            if not all(isinstance(hook, dict) and isinstance(hook.get("command", ""), str) for hook in group.get("hooks", [])):
                return f"a hook of `hooks.{event[:40]}` is not an object whose command is text"
    return ""


def sound(repo: Path) -> dict:
    """The workspace's settings as they stand, {} when it has none. REFUSED when the file does not parse, is not
    an object, or holds a part this module edits in another shape than it is edited as (shape): place and merge
    ask this before they write, so a damaged settings file is never written over and never leaves half an
    install. REFUSED when it is a link: what a link points at is not the repo's to read into its own settings.
    Read as utf-8-sig, so a file PowerShell saved with a mark still parses."""
    return _sound(own_file(Path(repo), Path(repo) / ".claude" / "settings.json"), shape)


def strict_json(text: str):
    """json.loads, refused (ValueError) for what json.dumps could not write back as JSON: the infinity constants and the
    not-a-number one that json.loads takes beyond JSON, and a number too large for a float (1e999 is infinity). Such a
    file parsed, was written back as text that no strict reader takes, deny rules and all (attack round 10)."""
    def constant(word: str):
        raise ValueError(f"it holds {word}, which is not JSON")

    def number(digits: str) -> float:
        value = float(digits)
        if value in (float("inf"), float("-inf")):
            raise ValueError(f"it holds {digits[:20]}, a number too large for JSON")
        return value
    return json.loads(text, parse_constant=constant, parse_float=number)


def jsontext(target: Path, value) -> str:
    """The text an installer writes for `value` (json.dumps, indented), REFUSED when it would be no JSON: an infinite
    number, or the not-a-number one (allow_nan=False). Nothing is written for it, so a refused write leaves the file as
    it was (attack round 10)."""
    try:
        return json.dumps(value, indent=2, allow_nan=False) + "\n"
    except ValueError:
        raise SystemExit(f"REFUSED: {target} would hold a value JSON cannot write (an infinite number, or the not-a-number "
                         f"one). {ends()}")


def _sound(target: Path, wrong) -> dict:
    if target.is_symlink():
        raise SystemExit(f"REFUSED: {target} is a link, and settings are read only from a file of the repo's own. "
                         f"{ends()}")
    if target.exists() and not target.is_file():
        raise SystemExit(f"REFUSED: {target} is a folder (or a pipe or a device) where settings are a file. "
                         f"{ends()}")
    try:
        raw = bounded(target) if target.is_file() else b"{}"
        settings = strict_json(raw.decode("utf-8-sig"))
    except (OSError, ValueError, RecursionError) as error:
        raise SystemExit(f"REFUSED: {target} does not parse ({(str(error) or type(error).__name__)[:80]}). Mend or "
                         f"remove it, then run this again. {ends()}")
    if not isinstance(settings, dict):
        raise SystemExit(f"REFUSED: {target} does not hold a JSON object. Mend or remove it, then run this again. "
                         f"{ends()}")
    if wrong(settings):
        raise SystemExit(f"REFUSED: in {target}, {wrong(settings)}. Mend or remove it, then run this again. "
                         f"{ends()}")
    # What is read must fit when it is written back, with room for what an install adds (a sixteenth of the bound,
    # 1 MiB; an install adds kilobytes). A file that has grown into that last sixteenth is refused HERE, by every
    # later install, with this reason and before anything is written: that is the bound doing its work, said truly.
    # save() writes with an indent, and a file written tight can grow many times over so: one of 15.9 MB was merged,
    # written back above the bound, and every later install then refused to read it (attack round 8). Asked here,
    # before the first write. A file under MAX_TEXT // 128 bytes cannot grow that far (an item of two bytes becomes
    # at most its line: MAX_DEPTH levels of indent, 130 bytes), so it is not written out to be measured.
    if len(raw) > MAX_TEXT // 128 and written(settings, MAX_TEXT - MAX_TEXT // 16) > MAX_TEXT - MAX_TEXT // 16:
        raise SystemExit(f"REFUSED: {target} would hold more than {MAX_TEXT - MAX_TEXT // 16:,} bytes written out as an "
                         f"installer writes it, which leaves no room to add to it. {ends()}")
    return settings


def bounded(path: Path, most: int | None = None) -> bytes:
    """The bytes of a settings file, MAX_TEXT of them at most; ValueError when it holds more. Read with no bound, an
    80 MB settings.json a clone carried took 12.7 s and 3.4 GB of memory to merge, on a PC that has 3.9 GB, and was
    written back as 280 MB (attack round 7). Claude Code's own settings are a few KB."""
    most = MAX_TEXT if most is None else most
    with open(path, "rb") as handle:
        data = handle.read(most + 1)
    if len(data) > most:
        raise ValueError(f"it holds more than {most:,} bytes, and no settings file is that long")
    return data


def matched(group: dict) -> str:
    """The group's matcher as Claude Code reads it: none, "" and "*" all mean every tool, so all three are "".
    A line already wired under "*" was wired again in a group with no matcher and ran twice on every prompt
    (attack round 12)."""
    held = group.get("matcher") or ""
    return "" if held == "*" else held


def tidy(command: str) -> str:
    """A hook's line as the readers below compare it. These are the forms read as ONE spelling of a line, and the
    list is whole:
    - blanks: none at either end, one space where a hand left several between two words (kept inside quotes);
    - line ends at either end, and one `;` at the end: after a line feed or a `;` the shell runs the same command;
      with CR LF bash hands the last word a CR and the hook is broken, which is the same hook written wrong, and
      an install's line takes its place;
    - quotes of either kind around a word OR A PART of it, where the shell reads the text the same without them
      (HAND_BLANKS: no blank and no sign the shell acts on): `"$CLAUDE_PROJECT_DIR"/x.py`,
      `$CLAUDE_PROJECT_DIR/"x.py"` and `"$CLAUDE_PROJECT_DIR/x.py"` are one word to the shell, in a project
      folder whose name holds no blank; `"a;b"`, `">out"`, `"*"` and `'$HOME'` keep their quotes;
    - python's own flags that take nothing, and -X and -W with their value; never -c or -m, which say what runs;
    - the folder the script is in, where it is one of the house's (script, same_script_file, housed).
    A line that starts with another word is another line: `python3 ...`, `py -3 ...` or `A=1 python ...` is a
    change of what runs, made by a person, which an install does not undo, so the kit's own line is added beside
    it. So is a line with any other character at its end (a no-break space is part of the last word to the shell).
    (Attack round 17 listed the blanks: a line a hand had touched, and an install doubled it. Round 18 the quotes
    around the variable alone, the usual shell habit, and the line ends: "quotes around the script" had been
    read as "around the whole word".)"""
    line = command.strip(LINE_ENDS)
    if line.endswith(";") and not line.endswith((";;", "\\;")):
        line = line[:-1].rstrip(LINE_ENDS)
    line = HAND_BLANKS.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(2) if m.group(2) is not None else m.group(3) or " ", line)
    return PYTHON_FLAGS_lace.sub("python ", line)


def script_lace(group: dict) -> tuple:
    """What a hook group runs, without python's own flags or the folder the script is in: `python -B x.py --stop`,
    `python -S -B x.py --stop` and `python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py" --stop` are the same hook.
    No two hook files share a name (checkupGHM), so the name is the hook. A missing matcher, "" and "*" are the same
    (matched)."""
    return (matched(group),
            tuple(SCRIPT_FOLDER_lace.sub(r"\1", tidy(hook.get("command", "")))
                  for hook in group.get("hooks", [])))


def same_script_file(held: dict, hook: dict) -> bool:
    """Whether two hook lines run the same file, spelled two ways: python's flags, quotes, and the checkout's folder
    written out or not (`python -B ".claude/hooks/x.py"` and `python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py"`).
    A script of the same name in another folder (tools/x.py) is not the same file."""
    def plain(item: dict) -> str:
        return tidy(item.get("command", "")).replace("${CLAUDE_PROJECT_DIR}/", "").replace("$CLAUDE_PROJECT_DIR/", "")      # tidy took the quotes that say nothing
    return plain(held) == plain(hook)


def housed(hook: dict) -> bool:
    """Whether every script the hook's line names is in a folder the house runs its hooks from: `.claude/hooks`
    (where an install copies a script; the checkout written out in any way, or not at all), a `loadout` tree (where
    GithubMaster runs its own pieces in place, and where an old line names them at another PC's path), or no folder
    at all (the oldest lines). A script in any other folder (tools/x.py, scripts/x.py) is a person's own, whatever its
    name, and so is one whose path climbs: a `..` after `loadout` leads out of it, so the text of such a path names
    one folder and the path is in another, and no path with a `..` is read as the house's."""
    for folder in SCRIPT_AT.findall(tidy(hook.get("command", ""))):
        parts = [part for part in re.split(r"[\\/]", folder) if part]
        if ".." in parts or ("loadout" not in parts and parts[-2:] != [".claude", "hooks"]):
            return False
    return True


def respells(old: dict, group: dict) -> bool:
    """True when the group `old` runs the same scripts as `group`, hook for hook, of the same types, under the same
    matcher (script, and the type of each hook), and each pair of lines is one hook spelled two ways: the same file
    (same_script_file), or the same script name in two of the house's own folders (housed). Such a group is not added
    beside `old`: an install respells it (refreshed). A hook of another type is another hook: a prompt hook is never
    replaced by a command hook, which would delete a hook a person wrote (attack round 11). And a script of the same
    name in a folder of a person's own is another hook: read by its name alone, a person's `python tools/a.py` that
    stood alone in its group was rewritten into the kit's line and lost, and a person's
    `python -B "$CLAUDE_PROJECT_DIR/scripts/a.py"` counted as the kit's hook already wired, so the kit's was never
    added and the install said it was done (attack round 16; three rounds before it had listed the rule as the
    house's own). ONE question for a hook alone in its group and for one beside others (merge asks it of each)."""
    def types(item: dict) -> list:
        return [hook.get("type", "command") for hook in item.get("hooks", [])]
    return script_lace(old) == script_lace(group) and types(old) == types(group) and all(
        same_script_file(held, hook) or (housed(held) and housed(hook)) for held, hook in zip(old.get("hooks", []), group.get("hooks", [])))


def runs(hook: dict, name: str) -> bool:
    """Whether the hook's line runs the house's script `name` (a file name, `guard.py`): a word of the line that is
    that file, in one of the house's folders (housed). Not a line that only holds those letters: asked by `in`, an
    unapply of a piece that ships `guard.py` removed a person's `python tools/guard.py` and `python my_guard.py`."""
    for word in re.findall(r"""[^"'\s]+""", tidy(hook.get("command", ""))):
        if re.split(r"[\\/]", word)[-1] == name and housed({"command": "python " + word}):
            return True
    return False


def refreshed(old: dict, group: dict, wired: list) -> dict:
    """The group `old` after an install of `group`, which respells it (respells). Every field `old` holds stays as
    it is: the group's own (a description, say) and each hook's (its time limit, async, statusMessage, a filter
    `if`). An install adds only the keys it sets that `old` lacks. The one change is a hook's command, where the
    install has a spelling of its own now (python flags, the folder, a kit's own line), and only for a hook that
    no group holds yet (`wired` false): the deliberate update the code makes, which keeps every other field
    (attack round 11)."""
    out = dict(old)
    for key, value in group.items():
        if key not in ("hooks", "matcher"):
            out.setdefault(key, value)
    hooks = []
    for held, new, done in zip(old.get("hooks", []), group.get("hooks", []), wired):
        hook = dict(held)
        if not done:
            hook["command"] = new.get("command", "")
        if "timeout" in new:
            hook.setdefault("timeout", new["timeout"])
        hooks.append(hook)
    out["hooks"] = hooks
    return out


def kept(old: dict, group: dict, hook: dict) -> bool:
    """Whether the group `old` already holds `hook` as the group `group` would add it: the same command, letter for
    letter, of the same type (a missing type is "command", as Claude Code reads it: attack round 10, an old
    {"type": "prompt", "command": X} hid a new command hook), under the same matcher (matched). A group that holds it beside
    other hooks is not added again, or the hook runs twice on every event. An OLD spelling of the line (other flags,
    another folder) beside other hooks is not this: merge respells that one hook where it stands."""
    return matched(old) == matched(group) and \
        any(had.get("command") == hook.get("command") and had.get("type", "command") == hook.get("type", "command")
            for had in old.get("hooks", []))


PIECE_NAME = re.compile(r"[\w.+-]{1,120}")


def oneline(lines: list) -> None:
    """ValueError when a line holds a line feed or a carriage return. One line is one line: a line that holds one is
    never found among a file's lines again, so every install would add it again (attack round 10: two copies). Also
    when a line is not text that UTF-8 can write: check() had written three files when the write of such a line failed
    (attack round 12). Also when the lines of one call hold more than MAX_ADD bytes, each counted with its line end:
    the room a function asks for before its first write is enough only for a call of a known size (attack round 15).
    Asked before the first write of every function that adds lines."""
    size = 1                              # the blank line that leads a block
    for line in lines:
        if "\n" in line or "\r" in line:
            raise ValueError(f"a line cannot hold a line feed or a carriage return, so it cannot be found again: {line[:60]!r}")
        if "\x00" in line:                # no program that reads these lists takes one: a shell ends its text there
            raise ValueError(f"a line cannot hold a NUL: {line[:60]!r}")
        try:
            line.encode("utf-8")
        except UnicodeEncodeError:       # a lone surrogate: a file name given on a command line that is not UTF-8 arrives as one
            raise ValueError(f"a line must be text that can be written as UTF-8: {line[:60]!r}") from None
        size += len(line.encode("utf-8")) + 1
    if size > MAX_ADD:
        raise ValueError(f"the lines of one call hold {size:,} bytes, and one call adds {MAX_ADD:,} at most")




def names_in_readmes(repo: Path, paths: list, by: str = "") -> int:
    """name_in_readme for each of `paths`, in their order; returns how many lines were added. Each README is read
    once and written once for all the names it gains (in blocks of MAX_ADD bytes at most): read and written again for
    every name, 4,000 names of one folder took 6.5 s and twice as many four times that (attack round 16)."""
    wanted: dict = {}
    for path in paths:
        folder = path.endswith(("/", "/*"))
        rel = Path(path[:-1] if path.endswith("*") else path)
        name = rel.name
        if name and not name.startswith(".") and "*" not in name:
            wanted.setdefault(Path(repo) / rel.parent / "README.md", []).append((name, folder))
    added = 0
    for readme, names in wanted.items():
        if not readme.is_file():
            continue
        try:                                  # a README that is a link, or lies behind one, or is no file of the repo's
            held = bytearray(addable(readme, repo))               # own, or has no room for the line (attack round 15: one
        except (SystemExit, ValueError):                          # ten bytes under the bound stopped check() after three
            continue                                              # files were written): the line is a courtesy, and it
        lines, size, blocks = [], 1, []                           # never stops an install half way
        for name, folder in names:
            if name.encode("utf-8", "replace") in held:           # in the README already, or in a line this call adds to it
                continue
            line = f"- `{name}{'/' if folder else ''}`: added by {by or 'a piece'}; that piece's docstring in GithubMaster says what it is."
            cost = len(line.encode("utf-8", "replace")) + 1
            if size + cost > MAX_ADD and lines:
                blocks.append(lines)
                lines, size = [], 1
            lines.append(line)
            size += cost
            held += b"\n" + line.encode("utf-8", "replace")
        for block in [*blocks, lines] if lines else blocks:
            try:
                added += len(append_lines(readme, block, repo=repo))
            except (SystemExit, ValueError):
                break
    return added


def mcp_sound(repo: Path) -> dict:
    """The repo's .mcp.json as it stands, {} when it has none; REFUSED as mcp_server says. An installer that names
    a server after it has written something else asks this before its first write (beside ready)."""
    return _sound(own_file(Path(repo), Path(repo) / ".mcp.json"),
                  lambda held: "" if isinstance(held.get("mcpServers", {}), dict) and not deeper(held)
                  else "`mcpServers` is not an object, or the file is nested too deep")


def wrong_kinds(install, fresh) -> list:
    """For an installer's selftest: what went wrong when each place the installer writes held the wrong KIND of thing.
    `fresh()` gives a new empty repo each call, `install(repo)` installs into it. One clean install finds the places
    (every file that is new or changed afterwards). Then, one fresh repo each: at that place a folder holding a file,
    a pipe (where the system has pipes), a link to a file outside the repo, a second name (hard link) of a file
    outside, and bytes that are no text; a folder at the temporary name beside it; and, where each folder on the way
    is needed, a file and a link to a folder outside. Each run must install, or refuse (SystemExit starting REFUSED)
    with the repo exactly as it was, and either way with everything OUTSIDE the repo exactly as it was. A traceback, a
    refusal after something was written, or a byte changed outside is a fault. The places come from the installer's
    own run, so a file it learns to write later is covered without a new case. A kind this system will not make (a
    link without the right to make one) is NOT TRIED, and a line on stderr says so. Round 7 added: a link to nowhere;
    a link, a link to nowhere, a second name and a pipe at the temporary name; and the repo is compared with where its
    links point and with its folders, so a link turned to point elsewhere or an empty folder a refused install left
    behind is a change too."""
    import tempfile

    def tree(repo: Path) -> dict:
        """Every name under repo (not .git): a file's bytes, where a link points, or that it is a folder or something else."""
        def held(path: Path) -> bytes:
            if path.is_symlink():
                return b"<link to> " + os.fsencode(os.readlink(path))
            return path.read_bytes() if path.is_file() else b"<folder>" if path.is_dir() else b"<not a file>"
        return {path.relative_to(repo).as_posix(): held(path) for path in sorted(repo.rglob("*")) if ".git" not in path.relative_to(repo).parts[:1]}
    repo = fresh()
    before = tree(repo)
    install(repo)
    places = sorted(name for name, data in tree(repo).items() if before.get(name) != data and data != b"<folder>")
    folders = sorted({Path(name).parents[n].as_posix() for name in places for n in range(len(Path(name).parents) - 1)})
    cases = [(name, kind) for kind in ("a folder", "a link", "a link to nowhere", "a second name", "bytes that are no text") for name in places]
    cases += [(name + ".tmp", kind) for kind in ("a folder", "a link", "a link to nowhere", "a second name") for name in places]
    cases += [(name + ".tmp", "a pipe") for name in places] if hasattr(os, "mkfifo") else []
    cases += [(name, kind) for kind in ("a file", "a link to a folder") for name in folders]
    cases += [(name, "a pipe") for name in places] if hasattr(os, "mkfifo") else []
    bad = [] if places else ["a clean install wrote nothing: there was nothing to try"]
    untried = set()
    for name, kind in cases:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as outside:
            out = Path(outside)
            (out / "theirs.txt").write_bytes(b"precious")
            (out / "folder").mkdir()
            repo = fresh()
            at = repo / name
            at.parent.mkdir(parents=True, exist_ok=True)
            try:
                if kind == "a folder":
                    at.mkdir()
                    (at / "kept.txt").write_text("precious", encoding="utf-8")
                elif kind == "a file":
                    at.write_text("precious", encoding="utf-8")
                elif kind == "a link":
                    at.symlink_to(out / "theirs.txt")
                elif kind == "a link to nowhere":
                    at.symlink_to(out / "nothing-here.txt")
                elif kind == "a second name":
                    os.link(out / "theirs.txt", at)
                elif kind == "a link to a folder":
                    at.symlink_to(out / "folder", target_is_directory=True)
                elif kind == "bytes that are no text":
                    at.write_bytes(b"\xff\xfe\x80 precious\n")
                else:
                    os.mkfifo(at)
            except (OSError, NotImplementedError):
                untried.add(kind)
                continue
            was, theirs = tree(repo), tree(out)
            try:
                install(repo)
                heard = ""
            except SystemExit as stop:
                heard = str(stop) or "it stopped and said nothing"
            except Exception as error:                     # noqa: BLE001 - any traceback at all is the fault this looks for
                heard = f"{type(error).__name__}: {error}"
            if tree(out) != theirs:
                bad.append(f"{kind} at {name}: the install changed {sorted(n for n in set(theirs) | set(tree(out)) if theirs.get(n) != tree(out).get(n))[:3]} OUTSIDE the repo")
            if heard and (not heard.startswith("REFUSED") or tree(repo) != was):
                changed = sorted(n for n in set(was) | set(tree(repo)) if was.get(n) != tree(repo).get(n))
                bad.append(f"{kind} at {name}: {heard[:110]!r}" + (f", and it had already written {changed[:4]}" if changed else ""))
    for kind in sorted(untried):
        print(f"wrong_kinds: NOT TRIED here: {kind} (this system would not make one)", file=sys.stderr)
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
        if forms(["Edit(a/b)", "Write(a/b)", "Write(c)", "Write"]) != ["Edit(a/b)", "Write(c)", "Write"]:
            problems.append("a Write(path) rule that its Edit twin covers was written: Claude Code warns of it at every start")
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
        tool = lambda name, **more: {"matcher": "Read", "hooks": [{"type": "command", "command": f"python -B {name}.py", **more}]}  # noqa: E731
        got = {g["hooks"][0]["command"]: g["hooks"][0].get("timeout") for g in merge(repo, {"PostToolUse": [
            tool("fast"), tool("stamped", timeout=LIMIT), tool("tuned", timeout=45), tool("judge_check")]})["hooks"]["PostToolUse"]}
        if list(got.values()) != [TOOL, TOOL, 45, 600]:
            problems.append(f"per-tool limits: a new hook not TOOL, the old stamp kept, a tuned one changed or a slow one cut: {got}")
        if [g["hooks"][0].get("timeout") for g in merge(repo, {"PostToolUse": [tool("stamped"), tool("tuned")]})["hooks"]["PostToolUse"]][1:3] != [TOOL, 45]:
            problems.append("a re-install gave a per-tool hook the old stamp back, or dropped a tuned limit")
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
        passed = hostile(Path(tmp) / "machine", {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.name", "GIT_CONFIG_VALUE_0": "x",
                                                 "GIT_CONFIG_PARAMETERS": "'core.hooksPath'='.githooks'"})   # git -c ... commit: 5 selftests red (2026-12-31)
        if passed.keys() & {"GIT_CONFIG_KEY_0", "GIT_CONFIG_PARAMETERS"}:
            problems.append("hostile() kept a git key the caller's environment passed")
        if "NOTE" in hostile(Path(tmp) / "machine", {"NOTE": "a \u2014 b"}):
            problems.append("hostile() kept a variable its ASCII locale cannot hand to a child process")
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
        out.mkdir(), repo.mkdir()
        try:
            (repo / ".claude").symlink_to(out)
        except OSError:
            print("settings_merge selftest: NOT RUN here: a .claude link out of the repo, a link inside it (this account cannot make links: Windows without Developer Mode)")
            (repo / ".claude").mkdir()
        else:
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
        # the start list already runs the tool: settings.json then names only cache_startpack.py --hook (2026-12-18)
        target = repo / ".claude" / "settings.json"
        held = target.read_text(encoding="utf-8")
        target.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_startpack.py" --hook'}]}]}}), encoding="utf-8")
        (repo / ".claude" / "startpack.txt").write_text(f"# list\nfirst {command}\n", encoding="utf-8")
        start_hook(repo, own)
        if "toolGHM.py" in target.read_text(encoding="utf-8"):
            problems.append("a start hook the start list already runs was added to settings.json: it runs twice")
        (repo / ".claude" / "startpack.txt").write_text("# list\n", encoding="utf-8")
        start_hook(repo, own)
        if "toolGHM.py" not in target.read_text(encoding="utf-8"):
            problems.append("a start hook the start list does not run was not added")
        (repo / ".claude" / "startpack.txt").unlink()
        target.write_text(held, encoding="utf-8")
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
        four = boarded("four", {"id": "PreToolUse:x_guard", "event": "PreToolUse", "matcher": "Edit", "command": line, "timeout": LIMIT})
        merge(four, {"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": line}]}]})
        limits(four)                                   # a slot on the old stamp: merge and limits both reach it
        outer = [h.get("timeout") for g in json.loads((four / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
                 for h in g["hooks"] if "switchboard.py" in h.get("command", "")]
        if [s["timeout"] for s in slots_of(four)] != [TOOL] or outer != [TOOL + 30]:
            problems.append(f"a switchboard slot kept the old stamp, or its outer hook was not re-wired: {slots_of(four)}, {outer}")
    print("SETTINGS MERGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    if "--limits" in sys.argv:
        print(f"time limit given to {limits(Path(sys.argv[sys.argv.index('--limits') + 1]))} hooks")
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
