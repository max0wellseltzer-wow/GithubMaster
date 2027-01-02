"""Whole workflow presets: one command gives a workspace a complete way of working, or changes nothing.

    python <GithubMaster>/loadout/presets/presetGHM.py list
    python <GithubMaster>/loadout/presets/presetGHM.py show  <preset>
    python <GithubMaster>/loadout/presets/presetGHM.py apply <preset> <repo> [--install-tools]
    python <GithubMaster>/loadout/presets/presetGHM.py apply <preset> <repo> --local    # nothing git would see changes
    python <GithubMaster>/loadout/presets/presetGHM.py restore <repo>      a fresh clone gets its recorded preset's limits back
    python <GithubMaster>/loadout/presets/presetGHM.py --selftest

A stack is a list of pieces you may add to. A preset is not: it is one file (<preset>.json beside this
one) that fixes the pieces, the limits (environment variables for Claude Code) and the steps a session
follows, chosen together and measured together. `apply` first finds every piece the preset names; if
one is missing or two folders carry the name, it stops and nothing is changed. Then it runs each piece's
installer in order, writes the steps to .claude/preset.md (fractal.base shows them at session start,
at most 1,200 bytes: fractal.py prints that much), and sets the limits under `env` in .claude/settings.local.json, removing the limits
the previous preset set. A workspace has one preset at a time: .claude/preset.txt names it.
Before the first piece, the programs the pieces run are looked for (loadout/readyGHM.py): one that is missing
is shown in a banner, and --install-tools installs it first. The workspace gets readyGHM's SessionStart hook,
which shows that banner at every session start until all is ready.

What else a preset needs from outside the repo, beyond readyGHM's programs, is named under `outside` with
how to do it: a plugin switched on in Max's own settings (`plugin:`), or a step no file can hold (`hand:`,
such as typing a user-only skill). `show` and `apply` check each plugin on this PC and print `ok`, or
`MISSING` with the how, and print every `hand:` step as BY HAND.

Applying a second preset replaces the steps and the limits. It does not remove the first one's pieces
(no piece has an uninstaller); the doctor still sees them.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True     # it loads other tools, and must leave no cache among the code, even when run without -B

HERE = Path(__file__).resolve().parent
G = HERE.parent                                             # loadout/
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402   find_piece: a piece by its name, at any depth


# The memory pieces sure-quality holds on top of lean-long's (Max, 2026-11-30); order matters: memory.graph needs
# memory.base's script, and memory.tiers installs memory.indra.
MEMORY_SET = ["memory.base", "memory.graph", "memory.tiers", "memory.clock", "memory.decay", "memory.changelog",
              "decide.log", "compact.probe", "memory.fractal"]
# The checking pieces on top of those (Max, 2026-11-30, quality 40 kind A): a reply's claims are checked at Stop.
CHECK_SET = ["claims.tests", "claims.files", "review.diff",
             # Max, 2026-11-30, "build the list that is worth building": the pieces that already did a quality idea
             "lift.changed", "lift.decider", "tests.lastfail", "memory.errors", "compact.rejected", "memory.recipes",
             "guide.whyline", "tests.near", "deep.check",
             # 2026-12-02: lean-talk, the one preset holding it, went to the archive; a prompt asking how still
             # gets numbered steps, and what only the person can do goes under YOUR TURN
             "caveman.steps",
             # 2026-12-03, Max: "make sure literally all our work is saved"; asked where: "Yes use the whole githubmaster"
             "unsaved.push",
             # 2026-12-05: the conductor reads the savers' footprints and says once per reply what they saved (a
             # line to the owner, none to the model); it is last in sure-quality's pieces
             "budget.conductor"]

def preset_path(name: str) -> Path:
    """`lean-long` -> loadout/presets/use/lean-long.json. Presets sit in use/ (ways of working) and experiments/<family>/
    (bench arms); a name is the file's stem, unique across both, so the folder never has to be typed."""
    hits = sorted(HERE.rglob(f"{name}.json"))
    if len(hits) != 1:
        raise SystemExit(f"preset {name}: {'no file' if not hits else 'more than one file'} under {HERE}")
    return hits[0]


def presets() -> dict:
    found = sorted(HERE.rglob("*.json"), key=lambda path: path.stem)
    stems = [path.stem for path in found]
    if len(stems) != len(set(stems)):
        raise SystemExit(f"two presets share a name under {HERE}: {sorted({s for s in stems if stems.count(s) > 1})}")
    return {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in found}


def preset_named(name: str) -> dict:
    """One preset, or a refusal that names the ones it is close to (`ghm preset show keeel` was a KeyError's traceback)."""
    import difflib
    found = presets()
    if name in found:
        return found[name]
    near = difflib.get_close_matches(name.lower(), found, n=3, cutoff=0.6)
    raise SystemExit(f"REFUSED: there is no preset named {name!r}." + (f" Did you mean {' or '.join(near)}?" if near else "") + " All: ghm preset list")


def outside(preset: dict, repo: Path | None = None, home: Path | None = None) -> list[str]:
    """Check on this PC what the preset needs from outside the repo, programs aside (readyGHM checks those):
    `plugin:<name@marketplace>` switched on (the repo's own switch wins over Max's settings), `hand:` told."""
    switches = {}
    for settings in [(home or Path.home()) / ".claude" / "settings.json"] + (
            [repo / ".claude" / "settings.json", repo / ".claude" / "settings.local.json"] if repo else []):
        if settings.is_file():
            switches.update(json.loads(settings.read_text(encoding="utf-8-sig")).get("enabledPlugins", {}))
    said = []
    for need in preset.get("outside", []):
        kind, what = need["needs"].split(":", 1)
        if kind == "hand":                                  # no file can hold it: Max does it each time
            said.append(f"outside    BY HAND  {what}: {need['how']}")
            continue
        here = switches.get(what) is True
        said.append(f"outside    {'ok' if here else 'MISSING'}  {need['needs']}" + ("" if here else f": {need['how']}"))
    return said


def apply(name: str, repo: Path, root: Path = G, without: tuple[str, ...] = ()) -> list[str]:
    """`without` leaves named pieces out: the bench's leave-one-out arms (`<preset>~<piece>`) measure what each
    piece of a preset buys, so a piece that buys nothing can be cut. A name it does not hold is refused."""
    preset, repo = dict(presets()[name]), Path(repo).resolve()
    names = [piece.split()[0] for piece in preset["pieces"]]   # a piece may carry its installer's options, as in a stack
    if set(without) - set(names):
        raise SystemExit(f"{name} has no piece {', '.join(sorted(set(without) - set(names)))}")
    preset["pieces"] = [piece for piece in preset["pieces"] if piece.split()[0] not in without]
    named = {piece.split()[0].rsplit("/", 1)[-1] for piece in preset["pieces"]} | {w.rsplit("/", 1)[-1] for w in without}
    preset["pieces"] += [floor for floor in settings_merge.FLOOR if floor.rsplit("/", 1)[-1] not in named
                         and (root / floor / "install.py").is_file()]   # last, as in a stack; a test's small root may lack them
    if not repo.is_dir():
        raise SystemExit(f"{repo} is not a folder")
    found, missing = [], []
    for piece in preset["pieces"]:
        try:
            found.append((settings_merge.find_piece(piece.split()[0], root), piece.split()[1:]))
        except LookupError as why:
            missing.append(str(why))
    if missing:
        raise SystemExit("nothing was changed:\n  " + "\n  ".join(missing))
    said, held = [], kept_copies(repo)
    import warmrun      # each in a child forked from one warm interpreter: ~60 ms less a piece (warmrun.py)
    # the preset's env is in each installer's shell: limits() writes it to settings.local.json only after them, and an
    # installer that reads one (cache.handoff's GHM_HANDOFF_WAKE) saw it missing on a first apply
    shell = {**os.environ, **{key: str(value) for key, value in preset.get("env", {}).items() if key not in os.environ}}
    try:    # kept-local copies: kept_copies() and keep_kept() around it, put back on a STOPPED apply too
        with warmrun.Runner(settings_merge.unsigned(shell)) as run:
            for folder, options in found:
                # each installer is run as its own program, as applyGHM.py runs it: some have no install() to call
                if run([sys.executable, "-B", str(folder / "install.py"), str(repo), *options]):
                    raise SystemExit(f"STOPPED at {folder.relative_to(root).as_posix()}: fix what it says and apply again; nothing is installed twice.")
                said.append(f"installed  {folder.relative_to(root).as_posix()}")
    except BaseException:
        for line in keep_kept(repo, held):      # an earlier installer's copy over one is not left: the ruling in it is kept
            print(line)
        raise
    said += keep_kept(repo, held)
    said += drop(preset.get("dropped", []), repo, root)
    sys.path.insert(0, str(G))
    import readyGHM as ready
    ready.apply.settings_merge.start_hook(repo, ready.G / "readyGHM.py")
    return said + limits(name, repo, preset) + outside(preset, repo)


def drop(pieces: list, repo: Path, root: Path) -> list[str]:
    """Take out what this preset once installed and no longer holds (its `dropped` list): applying only adds, so a folder
    brought up to date kept the old hook. A piece the folder's own config/stack.txt names stays."""
    listed, said = repo / "config" / "stack.txt", []
    own = listed.read_text(encoding="utf-8", errors="replace") if listed.is_file() else ""
    for piece in pieces:
        for script in settings_merge.find_piece(piece, root).glob("*.py") if piece not in own else ():
            if script.name == "install.py" or not settings_merge.unhook(repo, script.name, script=True):
                continue
            copy = repo / ".claude" / "hooks" / script.name
            if copy.is_file() and copy.read_bytes() == script.read_bytes():       # changed by hand: the file is its owner's
                copy.unlink()
            said.append(f"taken out  {piece}: this preset no longer holds it")
    return said


def limits(name: str, repo: Path, preset: dict | None = None) -> list[str]:
    """Write a preset's limits, settings and steps into the workspace: .claude/settings.local.json, preset.md and
    the record preset.txt. No installer is run."""
    preset, said = preset or presets()[name], []
    claude = repo / ".claude"
    claude.mkdir(exist_ok=True)
    record, local = claude / "preset.txt", claude / "settings.local.json"
    before = record.read_text(encoding="utf-8").splitlines() if record.is_file() else []
    ours = json.loads(before[1]) if len(before) > 1 else []
    settings = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
    env = {key: value for key, value in settings.get("env", {}).items() if key not in ours}
    kept = [key for key in preset["env"] if key in env]      # a limit Max set by hand is his: it is not overwritten
    env.update({key: value for key, value in preset["env"].items() if key not in kept})
    settings["env"] = env
    wanted, owned = preset.get("settings", {}), json.loads(before[2]) if len(before) > 2 else []
    for key in owned:                                       # the previous preset's settings go with it
        settings.pop(key, None)
    held = [key for key in wanted if key in settings]       # a setting Max set by hand is his
    settings.update({key: value for key, value in wanted.items() if key not in held})
    local.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    if (repo / ".git").exists():        # this clone's own file: git must not offer it for a commit
        sys.path.insert(0, str(G))
        import settings_merge
        settings_merge.ignore(repo, [".claude/settings.local.json"], "a preset: its limits are this clone's own, put back by readyGHM")
    (claude / "preset.md").write_text("\n".join(preset["workflow"]) + "\n", encoding="utf-8")
    record.write_text(name + "\n" + json.dumps([key for key in preset["env"] if key not in kept]) + "\n"
                      + json.dumps([key for key in wanted if key not in held]) + "\n", encoding="utf-8")
    said += [f"limit      {key}={value}" for key, value in preset["env"].items() if key not in kept]
    said += [f"setting    {key}={json.dumps(value)}" for key, value in wanted.items() if key not in held]
    said += [f"kept yours {key} (the preset wanted {json.dumps(wanted[key])})" for key in held]
    said += [f"kept yours {key}={env[key]} (the preset wanted {preset['env'][key]})" for key in kept]
    said.append(f"preset     {name}" + (f" (was {before[0]})" if before and before[0] != name else ""))
    return said


def settled(repo: Path) -> list[str]:
    """After a --local apply, by command or at a start: the start hooks run from this setup's small GithubMaster (lensGHM)."""
    sys.path.insert(0, str(G))
    import lensGHM
    return [line for line in [lensGHM.settle(repo)] if line]


def uncommitted(repo: Path) -> str | None:
    """`git status --porcelain` of the folder; None where it is no git repo or git cannot say."""
    import subprocess
    try:
        done = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all"],   # files, not
                              capture_output=True, text=True, timeout=30)    # folders: save_hint names each one written
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def save_hint(name: str, repo: Path, dirty: str | None = "", before: dict | None = None) -> list[str]:
    """The line that ends `apply` in a git repo whose files are not all committed: how to commit them. Left
    uncommitted, a preset's own files (29 files, 5,739 lines for spark-long) make the next session's start hook
    say the folder may hold another session's work, and breath.ladder ask for a save point on every prompt
    (measured 2026-12-18, workshop/research/2026-12-18_caveman-vs-raw: every reply of 10 sessions carried it).
    The paths are named, never `git add -A` (2026-12-31): that stages whatever else is in the folder, a person's
    work and a stray secret with it. `before` is snapshot() from before the apply: a file not committed then and not
    changed since is not the apply's, so it is not named; one the apply changed again (most often settings.json,
    whose status line reads the same before and after) is named, and said to hold earlier changes too."""
    before = before or {}
    paths, earlier = [], []
    for line in (dirty or "").splitlines():
        if not line.strip():
            continue
        path = path_of(line)
        if path in before:
            if before[path] == digest(Path(repo) / path):
                continue
            earlier.append(shown(path))
        paths.append(shown(path))
    if not paths:
        return []
    other = (f" ({', '.join(earlier)} already held changes from before the apply: look before you commit them)" if earlier else "") + (
        " (changes from before the apply that it left as they were are not named)" if len(before) > len(earlier) else "")
    return [f"next       commit what was installed, or the next session reads it as another session's unsaved work{other}: "
            f"`git add -- {' '.join(paths)} && git commit -m \"ghm preset {name}\"`"]


def path_of(line: str) -> str:
    """The path of one `git status --porcelain` line, as it is on disk: a rename's new name; git's quoted form
    (a path with a quote, a backslash or a byte past ASCII) decoded."""
    path = line[3:].split(" -> ")[-1]
    if len(path) > 1 and path.startswith('"') and path.endswith('"'):
        import codecs
        path = codecs.escape_decode(path[1:-1].encode("utf-8"))[0].decode("utf-8", errors="replace")
    return path


def digest(path: Path) -> str | None:
    """A hash of the file's bytes; None where it is no file (gone, or a folder)."""
    import hashlib
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    except OSError:
        return None


def snapshot(repo: Path, dirty: str | None) -> dict:
    """{path: digest} of each file `git status --porcelain` listed: what was not committed before an apply."""
    return {path_of(line): digest(Path(repo) / path_of(line)) for line in (dirty or "").splitlines() if line.strip()}


def shown(path: str) -> str:
    """A path as one shell word: as it is where it holds only plain characters, else in single quotes (a ' inside
    written as '\\''), where neither bash nor sh expands $ or a backquote."""
    return path if re.fullmatch(r"[\w./@%+=:,-]+", path) else "'" + path.replace("'", "'\\''") + "'"


def kept_copies(repo: Path) -> dict:
    """The hook copies .claude/hooks/kept-local.txt names, as they are now: {name: bytes}. Each holds a ruling the
    workspace keeps on purpose (doctorGHM.kept_local); a piece's installer copies its file over it whole."""
    from doctorGHM import kept_local
    hooks = Path(repo) / ".claude" / "hooks"
    return {name: (hooks / name).read_bytes() for name in kept_local(hooks) if (hooks / name).is_file()}


def keep_kept(repo: Path, held: dict) -> list[str]:
    """Put back each kept-local copy an apply wrote over, and say so. `ghm upstream` merges GithubMaster's copy into
    it three ways, with its checks; an apply has none of them, so it leaves the file as the workspace had it
    (brain's graph_fresh.py lost an owner-only ruling to a whole-file copy, 2026-12-31)."""
    hooks, said = Path(repo) / ".claude" / "hooks", []
    for name, data in held.items():
        if not (hooks / name).is_file() or (hooks / name).read_bytes() != data:
            settings_merge.swap_in(hooks / name, data)     # whole, and never through a link at the copy's place
            said.append(f"kept       .claude/hooks/{name}: kept-local.txt keeps it, so the preset's copy was not written over it. "
                        f"`ghm upstream {Path(repo).as_posix()} --write` merges GithubMaster's copy in, ruling kept")
    return said


def restore(repo: Path) -> str:
    """Put a recorded preset's limits back in a clone that has none. settings.local.json is not in git, so a fresh
    clone (another PC, a cloud session) had the preset's hooks from settings.json and none of its limits: a
    cloud session in GithubMaster ran so on 2026-11-24. readyGHM's SessionStart hook calls this; Claude Code
    takes up the file in the same session (seen live that day: the output style changed mid-session). A clone
    that has a settings.local.json is left alone, whatever is in it: it is its owner's."""
    record = Path(repo) / ".claude" / "preset.txt"
    if (Path(repo) / ".claude" / "settings.local.json").exists() or not record.is_file():
        return ""
    name = (record.read_text(encoding="utf-8").splitlines() or [""])[0]
    if name not in presets():
        return ""
    limits(name, Path(repo).resolve())
    return f"preset {name}: its limits were put back in .claude/settings.local.json (the file is not in git, and this clone had none)"


RECORD = ".claude/state/preset-local.json"     # what the last local apply wanted, so the next can take back its own


def combined(sources: dict) -> dict:
    """A local apply's settings.json and settings.local.json as one: env and permissions joined, hooks listed."""
    out = {"env": {}, "permissions": {}, "hooks": {}, "other": {}}
    for settings in sources.values():
        for key, value in settings.items():
            if key == "env":
                out["env"].update(value)
            elif key == "permissions":
                for part, items in value.items():
                    out["permissions"].setdefault(part, []).extend(items)
            elif key == "hooks":
                for event, groups in value.items():
                    out["hooks"].setdefault(event, []).extend(groups)
            elif key != "$schema":
                out["other"].setdefault(key, value)
    return out


def forget(mine: dict, before: dict, now: dict, trimmed) -> list[str]:
    """Three-way, so a re-apply follows the preset without overriding the owner: a value the last apply wrote and
    the preset has since dropped goes, and one it changed is changed, but only while the file still holds what
    that apply wrote; a value the owner set by hand stays. Found 2026-11-24: lean-long dropped
    CAVEMAN_DEFAULT_MODE, and every re-apply kept it, because what was already there always won."""
    said = []
    plugins = "enabledPlugins"                            # one switch at a time, as env: the owner's own switch never holds ours back
    rest = [{key: value for key, value in side["other"].items() if key != plugins} for side in (before, now)]
    for table, old_kv, new_kv in (("env", before["env"], now["env"]), (None, *rest),
                                  (plugins, before["other"].get(plugins) or {}, now["other"].get(plugins) or {})):
        have = mine.get(table, {}) if table else mine
        for key, old in old_kv.items():
            if key not in have or have[key] != old or new_kv.get(key) == old:
                continue
            if key in new_kv:
                have[key] = new_kv[key]
                said.append(f"updated    {table + '.' if table else ''}{key}: the preset changed it, it was not changed here")
            else:
                del have[key]
                said.append(f"removed    {table + '.' if table else ''}{key}: the preset dropped it, it was not changed here")
    for part, items in before["permissions"].items():
        gone = [item for item in items if item not in now["permissions"].get(part, [])]
        have = mine.get("permissions", {}).get(part, [])
        for item in gone:
            if item in have:
                have.remove(item)
                said.append(f"removed    permissions.{part} {item}: the preset dropped it")
    for event, groups in before["hooks"].items():
        have = mine.get("hooks", {}).get(event, [])
        for group in groups:
            if group not in now["hooks"].get(event, []) and trimmed(event, group) in have:
                have.remove(trimmed(event, group))
                said.append(f"removed    a {event} hook the preset dropped")
        if "hooks" in mine and event in mine["hooks"] and not have:
            del mine["hooks"][event]
    return said


def this_shell_only(mine: dict, windows: bool | None = None) -> list[str]:
    """settings.local.json is this machine's alone, so its shell rules need only this machine's shell. Off Windows
    the PowerShell twin of every rule goes: no PowerShell runs there, and auto mode repeats every deny rule to the
    session, so 119 rules were sent where 60 do the same (cloud /home/user, 2026-12-19). Committed settings.json
    keeps both forms: the PC reads it too."""
    windows = (os.name == "nt") if windows is None else windows
    if windows:
        return []
    gone = 0
    for part, items in mine.get("permissions", {}).items():
        if isinstance(items, list):
            kept = [item for item in items if not (isinstance(item, str) and item.startswith("PowerShell("))]
            gone += len(items) - len(kept)
            items[:] = kept
    return [f"trimmed    {gone} PowerShell rules from settings.local.json (no PowerShell on this machine)"] if gone else []


def retired_rules(mine: dict, wrote: list | None, root: Path = G) -> list[str]:
    """Take out of settings.local.json the deny rules deny.base once wrote and has retired (its RETIRED, in every
    form). On settings.json its own install takes them out (settings_merge.unpermit); a local apply only merges, so
    `git restore .*` and `git checkout -- .*`, which refuse one file's restore (`git restore .github/x.yml`), stayed
    in every local file written before 2026-12-24, and auto mode repeats each deny rule to the session. Only a rule
    the last apply's record says it wrote (`wrote`) is taken: the same rule an owner added by hand is theirs."""
    try:
        old = settings_merge.forms(settings_merge.piece(settings_merge.find_piece("deny.base", root) / "install.py").RETIRED)
    except (LookupError, OSError, AttributeError, SystemExit):     # a test's small root has no deny.base
        return []
    have = mine.get("permissions", {}).get("deny")
    if not isinstance(have, list):
        return []
    kept = [rule for rule in have if rule not in old or rule not in (wrote or ())]
    gone, have[:] = len(have) - len(kept), kept
    return [f"retired    {gone} deny rules deny.base no longer writes, from settings.local.json"] if gone else []


def merge_wanted(mine: dict, wanted: dict, trimmed) -> None:
    """Merge what the staged preset wants (its settings.json, then its settings.local.json) into `mine`, in place:
    hooks not run already (trimmed), permissions not there yet, env and other keys only where `mine` has none."""
    for source in ("settings.json", "settings.local.json"):
        for key, value in wanted[source].items():
            if key == "hooks":
                for event, groups in value.items():
                    have = mine.setdefault(key, {}).setdefault(event, [])
                    for group in groups:
                        group = trimmed(event, group)
                        if group["hooks"] and group not in have:
                            have.append(group)
                mine[key] = {event: groups for event, groups in mine[key].items() if groups}
            elif key == "permissions":                   # lists by kind: add what is not there yet
                for part, items in value.items():
                    have = mine.setdefault(key, {}).setdefault(part, [])
                    have.extend(item for item in items if item not in have)
            elif key == "env":
                mine["env"] = {**value, **mine.get("env", {})}
            elif key == "enabledPlugins":
                mine[key] = {**value, **mine.get(key, {})}
            elif key != "$schema":
                mine.setdefault(key, value)


def remove_left_hooks(name: str, repo: Path, stage: Path, root: Path, without: tuple[str, ...]) -> list[str]:
    # Carrying only adds. A hook file one piece ships and a later piece of the preset takes out (graphify.nomcp takes
    # graph_serve.py) is not in the stage, but an earlier apply's copy stayed in the repo with nothing running it
    # (doctor "not run", 2026-11-28). It goes when it is still GithubMaster's copy byte for byte and git does not track it.
    # A `+` variant (graphify.base+map) ships its base's scripts too (graph_serve.py is graphify.base's): both folders.
    said = []
    names = dict.fromkeys(n for p in presets()[name]["pieces"] if p.split()[0] not in without
                          for n in (p.split()[0], p.split()[0].split("+")[0]))
    for piece in names:
        for source in sorted(settings_merge.find_piece(piece, root).glob("*.py")):
            old = repo / ".claude" / "hooks" / source.name
            if source.name == "install.py" or (stage / ".claude" / "hooks" / source.name).exists() or not old.is_file():
                continue
            if old.read_bytes() == source.read_bytes() and subprocess.run(
                    ["git", "-C", str(repo), "ls-files", "--error-unmatch", old.relative_to(repo).as_posix()],
                    capture_output=True).returncode:
                old.unlink()
                said.append(f"removed    .claude/hooks/{source.name}: a piece of {name} takes it out, an earlier apply left it")
    return said


VARIABLE = '"$CLAUDE_PROJECT_DIR/.claude/hooks/'      # how every installer names a copied hook script


def local_paths(settings: dict, repo: Path, fixed: bool) -> dict:
    """The hook scripts of a local apply by their full path (`fixed`), or back to $CLAUDE_PROJECT_DIR.
    Claude Code reads the main folder's settings.local.json for a session started in a subfolder or a worktree too,
    but $CLAUDE_PROJECT_DIR is then THAT folder, where no hook file is. `python <no such file>` ends with 2, which
    Claude Code reads as "refused": no message got through at all (seen 2026-12-24, 2.1.358). The file is this
    clone's own and never in git, so it may name this clone. Every caller reads and compares the variable's form."""
    here = '"' + Path(repo).resolve().as_posix() + "/.claude/hooks/"
    old, new = (VARIABLE, here) if fixed else (here, VARIABLE)
    for groups in (settings.get("hooks") or {}).values():
        for group in groups if isinstance(groups, list) else []:
            for hook in (group.get("hooks") or []) if isinstance(group, dict) else []:
                if isinstance(hook, dict) and isinstance(hook.get("command"), str):
                    hook["command"] = hook["command"].replace(old, new)
    return settings


HOOK_FILE = re.compile(r'"([^"]*)/\.claude/hooks/([\w.+-]+\.py)"')


def local_home(folder: Path) -> Path | None:
    """The folder whose local apply Claude Code reads for a session in `folder`: itself, one above it in the same
    clone, or a worktree's main folder. None where no local apply was made."""
    folder = Path(folder).resolve()
    said = subprocess.run(["git", "-C", str(folder), "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.splitlines()
    top, common = (Path(said[0]).resolve(), Path(said[1]).resolve()) if len(said) == 2 else (folder, None)
    inside = [at for at in (folder, *folder.parents) if at == top or top in at.parents]
    main = [common.parent] if common and common.name == ".git" else []
    return next((at for at in [*main, *inside] if (at / RECORD).is_file() and (at / ".claude" / "settings.local.json").is_file()), None)


def heal_local(folder: Path) -> str:
    """An earlier apply's hooks, named so that they run from every folder of this clone: today's form for a file written
    before local_paths, and the new place for a clone that was moved. Only hooks a local apply wrote (RECORD) are
    touched, and only where the script is there. In a worktree the main folder's hooks run too, so the same ones
    in the worktree's own file go: both would run. Returns the folders it mended, or ''."""
    folder, repo, said = Path(folder).resolve(), local_home(folder), []
    if not repo:
        return ""
    local = repo / ".claude" / "settings.local.json"
    try:
        mine, ours = json.loads(local.read_text(encoding="utf-8-sig")), (repo / RECORD).read_text(encoding="utf-8")
        hooks = [hook for groups in (mine.get("hooks") or {}).values() for group in groups for hook in group.get("hooks") or []]
    except (ValueError, AttributeError, TypeError):
        return ""
    for hook in hooks:
        found = HOOK_FILE.search(hook.get("command") or "") if isinstance(hook, dict) else None
        if not found or found[1] == repo.as_posix() or found[2] not in ours or not (repo / ".claude" / "hooks" / found[2]).is_file():
            continue
        if found[1] == "$CLAUDE_PROJECT_DIR" or not Path(found[1]).is_dir():
            hook["command"] = hook["command"].replace(found[0], f'"{repo.as_posix()}/.claude/hooks/{found[2]}"')
            said = [str(repo)]
    if said:
        settings_merge.swap_in(local, json.dumps(mine, indent=2) + "\n")
    own = next((at for at in (folder, *folder.parents) if at != repo and repo not in at.parents and (at / RECORD).is_file()
                and (at / ".claude" / "settings.local.json").is_file()), None)
    if own:                                             # a worktree with an apply of its own, from before
        from doctorGHM import hook_keys, prune
        theirs = own / ".claude" / "settings.local.json"
        try:
            kept, gone = prune(json.loads(theirs.read_text(encoding="utf-8-sig")), hook_keys(mine))
        except (ValueError, AttributeError, TypeError):
            return "; ".join(said)
        if gone:
            settings_merge.swap_in(theirs, json.dumps(kept, indent=2) + "\n")
            said.append(str(own))
    return "; ".join(said)


def trust_own(folder: Path) -> bool:
    """Git refuses a repository whose folder another user owns ("dubious ownership"), even one this setup just made. In
    a thread of a claude.ai project the start folder is user `claude`'s and the setup runs as root: on 2026-12-26 the
    preset stopped there after `git init`, so no GHM hook could load in any such thread. This one path is added to
    git's safe.directory, and only when its .git is this user's own and hides every path, as the init below leaves it:
    a repository somebody else made is never trusted. True when it was added."""
    git, asks = folder / ".git", ["git", "-C", str(folder), "rev-parse", "--git-common-dir"]
    try:
        ours = git.is_dir() and git.stat().st_uid == os.getuid() and "*" in (git / "info" / "exclude").read_text(encoding="utf-8").split("\n")
    except (OSError, AttributeError):                    # no .git to read, or Windows, where git names no uid
        return False
    said = subprocess.run(asks, capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})
    if not ours or "dubious ownership" not in said.stderr:
        return False
    return not subprocess.run(["git", "config", "--global", "--add", "safe.directory", folder.as_posix()], capture_output=True).returncode


def apply_local(name: str, repo: Path, root: Path = G, without: tuple[str, ...] = ()) -> list[str]:
    """The preset for a repo whose own files must not change (GithubMaster itself, whose settings are protected; a
    cloud session's fresh clone). It is applied to an empty stage; then only what git never sees is carried over:
    hooks, deny rules, limits and settings into .claude/settings.local.json (what is already there wins), hook
    scripts, skills and the steps into .claude/, each carried path named in the clone's own exclude file. Every
    other file a piece writes (.mcp.json, .gitignore, config/...) is left out and said. Safe to run again."""
    import shutil
    import tempfile
    repo = Path(repo).resolve()
    common = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    if common.returncode and repo.is_dir() and any((child / ".git").exists() for child in repo.iterdir() if child.is_dir()):
        # A folder that holds repos is the session's folder when a session has several (a cloud session with two
        # repos starts in their parent): hooks load from there, not from the repos. Git is started in it with every
        # path excluded, so it can carry the preset and git sees nothing (proven live 2026-11-24: in such a folder
        # the hooks fired, SessionStart and Stop; git status empty in the folder and in each repo).
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / ".git" / "info").mkdir(exist_ok=True)    # an init.templateDir without info/ leaves none (2026-12-04)
        with open(repo / ".git" / "info" / "exclude", "a", encoding="utf-8") as exclude:
            exclude.write("*\n")
        trust_own(repo)
        common = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    if common.returncode:
        raise SystemExit(f"{repo} is not a git repository, nor a folder of repos: nothing was changed")
    # An exclude line is read from the top of the repo. A folder inside a repo (a package of a monorepo) is not that
    # top: `/.claude/x` named nothing there and git showed every carried file as new (review, 2026-12-04).
    where = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-prefix"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace").stdout.strip()
    if "\n" in where or "\r" in where:   # git reads its exclude file a line at a time: `/a<break>b/x` would ignore folder a
        raise SystemExit(f"REFUSED: {repo} sits in a folder with a line break in its name, which no exclude line can "
                         "name: nothing was carried")
    where = "".join("\\" + c if c in "\\*?[!#" else c for c in where)   # the folder's name is a name, not a pattern
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        stage = Path(tmp) / "stage"
        subprocess.run(["git", "init", "-q", "--template=", str(stage)], check=True)
        outer = os.environ.get("GHM_APPLY_FOR")
        os.environ["GHM_APPLY_FOR"] = str(repo)           # for a piece that fits itself to the folder (plugins.lean --fit)
        try:
            said = [line for line in apply(name, stage, root, without) if not line.startswith("outside")]
        finally:
            os.environ.pop("GHM_APPLY_FOR") if outer is None else os.environ.update(GHM_APPLY_FOR=outer)
        local = repo / ".claude" / "settings.local.json"
        import lensGHM
        mine = local_paths(lensGHM.back(json.loads(local.read_text(encoding="utf-8-sig"))) if local.is_file() else {}, repo, fixed=False)
        from doctorGHM import already_run, hook_keys, prune         # one key for a hook: event, matcher, script by name
        # the repo's own hooks already run: settings.json's, and the ones a switchboard slot or the start list runs.
        # settings.json alone names only the runners there, and a local apply wired every hook behind them a
        # second time (2026-12-18)
        committed = already_run(repo)
        def trimmed(event: str, group: dict) -> dict:        # a script settings.json already runs is not wired again:
            return {**group, "hooks": [h for h in group.get("hooks", [])   # by another path both copies run (22-mine.md)
                                       if not hook_keys({"hooks": {event: [{**group, "hooks": [h]}]}}) & committed]}
        record = repo / RECORD
        wanted = {source: json.loads((stage / ".claude" / source).read_text(encoding="utf-8"))
                  for source in ("settings.json", "settings.local.json")}
        try:
            before = json.loads(record.read_text(encoding="utf-8")) if record.is_file() else None
        except ValueError:
            before = None
        if before is not None:                               # what the last apply wrote and this one does not want
            said += forget(mine, combined(before), combined(wanted), trimmed)
        merge_wanted(mine, wanted, trimmed)
        mine, _ = prune(mine, committed)                     # and a twin an older apply left here: it runs twice too
        said += retired_rules(mine, combined(before)["permissions"].get("deny", []) if before is not None else [], root)
        said += this_shell_only(mine)
        record.parent.mkdir(parents=True, exist_ok=True)
        record.write_text(json.dumps(wanted, indent=1) + "\n", encoding="utf-8")
        carried = [".claude/settings.local.json", RECORD]
        # A file git tracks here is never written: --local promises nothing git would see changes. Copying over a tracked
        # .claude/hooks/hookkit.py or .claude/bin/leanp.py in GithubMaster itself showed up as modified while the line
        # below said "no tracked file touched" (lab/think-become-loop.md, 2026-12-04).
        tracked = set(subprocess.run(["git", "-C", str(repo), "ls-files", "-z", ".claude"], capture_output=True,
                                     text=True, encoding="utf-8").stdout.split("\0")) - {""}
        # A script only the stage's .mcp.json runs (graph_serve.py) is not carried: that file is left out below, so the copy
        # would run for nothing, a doctor fault in every folder a cloud setup applies to (/home/user, 2026-12-13). Unless
        # this folder's own .mcp.json, or a hook carried here, runs it.
        read = lambda path: path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""   # noqa: E731
        kept = settings_merge.kept_local(repo / ".claude" / "hooks")
        serves, theirs = read(stage / ".mcp.json"), read(repo / ".mcp.json") + json.dumps(mine)
        held = kept_copies(repo)
        for item in sorted(p for p in (stage / ".claude").rglob("*") if p.is_file() and not p.name.startswith("settings")):
            rel_name = item.relative_to(stage).as_posix()
            target = repo / item.relative_to(stage)
            if rel_name.startswith(".claude/hooks/") and item.name in serves and item.name not in theirs:
                said.append(f"left out   {rel_name} (only .mcp.json runs it, and a local apply does not write that)")
                continue
            if rel_name in tracked:
                if not target.is_file():                  # deleted here, not committed yet: writing it back is a change too
                    said.append(f"kept       {rel_name}: git tracks it here and it is deleted in this folder; it is not written back")
                elif target.read_bytes() != item.read_bytes():
                    said.append(f"kept       {rel_name}: git tracks it here, so a local apply leaves it (the preset's copy differs)")
                continue
            if rel_name.startswith(".claude/hooks/") and item.name in held and held[item.name] != item.read_bytes():
                said.append(f"kept       {rel_name}: kept-local.txt keeps it, so the preset's copy was not written over it. "
                            f"`ghm upstream {repo.as_posix()} --write` merges GithubMaster's copy in, ruling kept")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if rel_name.startswith(".claude/hooks/") and item.name in kept and target.is_file():
                said.append(f"kept       {rel_name}: your own copy, named in .claude/hooks/kept-local.txt")
            else:
                shutil.copyfile(item, target)
            carried.append(rel_name)
        said += remove_left_hooks(name, repo, stage, root, without)   # carrying only adds: what a later piece took out goes
        # and what an earlier preset carried that this one does not run (obsidian_inbox.py after frugal, 2026-12-13)
        from doctorGHM import unserved
        local.parent.mkdir(exist_ok=True)
        local_paths(mine, repo, fixed=True)
        local.write_text(json.dumps(mine, indent=2) + "\n", encoding="utf-8")   # written below too: unserved reads it
        said += [f"removed    .claude/hooks/{gone}: an earlier preset carried it, and nothing here runs it" for gone in unserved(repo)]
        left = sorted({p.relative_to(stage).parts[0] + ("/" if p.is_dir() else "") for p in stage.iterdir()
                       if p.name not in (".claude", ".git")})
        text = json.dumps(mine, indent=2) + "\n"
        if stage.as_posix() in text or str(stage) in text:
            raise SystemExit("STOPPED: a piece wrote the stage's own path into its settings; nothing was carried over")
        local.parent.mkdir(exist_ok=True)
        local.write_text(text, encoding="utf-8")
    exclude = Path(common.stdout.strip() if Path(common.stdout.strip()).is_absolute() else repo / common.stdout.strip()) / "info" / "exclude"
    wanted = [f"/{where}{path}" for path in [*carried, "graphify-out/", "scratch/"]]   # and where the pieces write as they run
    settings_merge.append_lines(exclude, wanted)   # appended: an earlier `/a\x85b/` line is not read back cut and rewritten
    return said + [f"local      {len(carried)} files carried, all ignored by this clone (.git/info/exclude); no tracked file touched"] \
        + [f"left out   {path} (a local apply writes nothing git would see)" for path in left] + outside(presets()[name], repo)


def local_paths_selftest() -> list[str]:
    """A local apply's hooks run from a subfolder and a worktree; an older file is mended, the owner's own hook is not."""
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = (Path(tmp) / "a repo").resolve()
        (repo / "src").mkdir(parents=True)
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t.invalid", *a], capture_output=True, text=True)   # noqa: E731
        git("init", "-q")
        git("commit", "-q", "--allow-empty", "--no-verify", "-m", "x")
        hooks = repo / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        for name in ("k.py", "mine.py"):
            (hooks / name).write_text("print(1)\n", encoding="utf-8")
        run = lambda name, at="$CLAUDE_PROJECT_DIR": {"hooks": [{"type": "command", "command": f'python -S -B "{at}/.claude/hooks/{name}" --x'}]}   # noqa: E731
        local, record = repo / ".claude" / "settings.local.json", repo / RECORD
        record.parent.mkdir(parents=True)
        record.write_text(json.dumps({"settings.json": {"hooks": {"Stop": [run("k.py")]}}, "settings.local.json": {}}), encoding="utf-8")
        both = local_paths(local_paths({"hooks": {"Stop": [run("k.py")]}}, repo, True), repo, False)
        if both != {"hooks": {"Stop": [run("k.py")]}}:
            bad.append(f"local_paths there and back changed the hook: {both}")
        for at, where in (("$CLAUDE_PROJECT_DIR", repo / "src"), ("/gone/place", repo)):
            local.write_text(json.dumps({"hooks": {"Stop": [run("k.py", at), run("mine.py", at)]}}), encoding="utf-8")
            said, text = heal_local(where), local.read_text(encoding="utf-8")
            if said != str(repo) or f"{repo.as_posix()}/.claude/hooks/k.py" not in text or f"{at}/.claude/hooks/mine.py" not in text:
                bad.append(f"heal_local from {where.name} with {at}: said {said!r}, left {text}")
            if heal_local(where):
                bad.append("heal_local changed a mended file again")
        git("worktree", "add", "-q", str(Path(tmp) / "wt"), "-b", "w")
        local.write_text(json.dumps({"hooks": {"Stop": [run("k.py")]}}), encoding="utf-8")
        tree = Path(tmp).resolve() / "wt"
        if heal_local(tree) != str(repo) or local_home(tree) != repo:
            bad.append("heal_local did not find a worktree's main folder")
        (tree / RECORD).parent.mkdir(parents=True)
        (tree / RECORD).write_text(record.read_text(encoding="utf-8"), encoding="utf-8")
        (tree / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": {"Stop": [run("k.py"), run("mine.py")]}}), encoding="utf-8")
        said, text = heal_local(tree), (tree / ".claude" / "settings.local.json").read_text(encoding="utf-8")
        if said != str(tree) or "k.py" in text or "mine.py" not in text:
            bad.append(f"a worktree kept its own copy of a hook the main folder runs there: {said!r} {text}")
    return bad


def selftest() -> int:
    shells = {"permissions": {"deny": ["Bash(rm -rf*)", "PowerShell(rm -rf*)", "Read(.env)"], "ask": ["PowerShell(git push*)"]}}
    assert this_shell_only(dict(shells), windows=True) == [] and len(shells["permissions"]["deny"]) == 3, "Windows lost PowerShell rules"
    told = this_shell_only(shells, windows=False)
    assert shells["permissions"] == {"deny": ["Bash(rm -rf*)", "Read(.env)"], "ask": []} and told, "PowerShell rules not trimmed off Windows"
    wide = {"permissions": {"deny": ["Bash(git restore .*)", "PowerShell(git -C * checkout -- .*)", "Bash(git restore .)", "x"]}}
    told = retired_rules(wide, ["Bash(git restore .*)", "PowerShell(git -C * checkout -- .*)", "Bash(git restore .)"])
    assert wide["permissions"]["deny"] == ["Bash(git restore .)", "x"] and told, f"retired deny rules kept: {wide}"
    hand = {"permissions": {"deny": ["Bash(git restore .*)", "x"]}}
    assert not retired_rules(hand, []) and hand["permissions"]["deny"] == ["Bash(git restore .*)", "x"], f"a hand rule was retired: {hand}"
    import tempfile
    bad, tmp = local_paths_selftest(), Path(tempfile.mkdtemp())
    root, repo = tmp / "loadout", tmp / "repo"
    repo.mkdir()
    for kind, family, piece in [("kits", "a", "a.base"), ("guards", "b", "b.base"), ("kits", "twin", "c.base"), ("guards", "twin", "c.base")]:
        folder = root / kind / family / piece
        folder.mkdir(parents=True)
        (folder / "install.py").write_text(
            f"import sys\nfrom pathlib import Path\n(Path(sys.argv[1]) / 'got-{kind}-{piece}').write_text('x')\n", encoding="utf-8")
    (root / "kits" / "k" / "k.base").mkdir(parents=True)       # a piece that copies its hook over the workspace's
    (root / "kits" / "k" / "k.base" / "install.py").write_text(
        "import sys\nfrom pathlib import Path\nh = Path(sys.argv[1]) / '.claude' / 'hooks'\nh.mkdir(parents=True, exist_ok=True)\n"
        "(h / 'k.py').write_text('theirs\\n')\n", encoding="utf-8")
    real = presets()
    globals()["presets"] = lambda: {"one": {"pieces": ["a.base", "b.base+opt"], "env": {"X": "1", "Y": "2"}, "workflow": ["ONE"],
                                            "settings": {"promptCacheTtl": "1h", "model": "theirs"}},
                                    "two": {"pieces": ["a.base"], "env": {"Y": "9", "Z": "3"}, "workflow": ["TWO"]},
                                    "gap": {"pieces": ["a.base", "nope.base"], "env": {"Q": "1"}, "workflow": ["GAP"]},
                                    "dup": {"pieces": ["c.base"], "env": {}, "workflow": ["DUP"]},
                                    "keep": {"pieces": ["k.base"], "env": {}, "workflow": ["KEEP"]},
                                    "keepfail": {"pieces": ["k.base", "f.base"], "env": {}, "workflow": ["KEEPFAIL"]}}
    (root / "kits" / "f" / "f.base").mkdir(parents=True)       # a piece whose installer fails after k.base wrote its copy
    (root / "kits" / "f" / "f.base" / "install.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
    ws = tmp / "kept-stopped"
    (ws / ".claude" / "hooks").mkdir(parents=True)
    (ws / ".claude" / "hooks" / "k.py").write_text("mine\n", encoding="utf-8")
    (ws / ".claude" / "hooks" / "kept-local.txt").write_text("k.py 0123456789ab owner-only line\n", encoding="utf-8")
    try:
        apply("keepfail", ws, root)
        bad.append("an apply whose installer failed was not STOPPED")
    except SystemExit:
        pass
    got = (ws / ".claude" / "hooks" / "k.py").read_text(encoding="utf-8")
    bad += [f"a STOPPED apply left a kept-local copy written over: k.py is {got!r}"] * (got != "mine\n")
    for ruled in (True, False):                                   # kept-local.txt names it: put back and told; else written
        ws = tmp / f"kept-{ruled}"
        (ws / ".claude" / "hooks").mkdir(parents=True)
        (ws / ".claude" / "hooks" / "k.py").write_text("mine\n", encoding="utf-8")
        if ruled:
            (ws / ".claude" / "hooks" / "kept-local.txt").write_text("k.py 0123456789ab owner-only line\n", encoding="utf-8")
        said = apply("keep", ws, root)
        got = (ws / ".claude" / "hooks" / "k.py").read_text(encoding="utf-8")
        bad += [f"apply and kept-local.txt (named: {ruled}): k.py is {got!r}, told {[l for l in said if 'k.py' in l]}"] * (
            got != ("mine\n" if ruled else "theirs\n") or any("k.py" in line and "kept-local" in line for line in said) != ruled)
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.local.json").write_text('{"permissions": {"deny": ["x"]}, "env": {"X": "mine"}, "model": "mine"}', encoding="utf-8")
    apply("one", repo, root)
    bad += ["a folder that is no git repo was told to commit"] * bool(save_hint("one", repo, None))
    bad += ["a preset's files left uncommitted, and the person is not told how to commit them"] * (
        'git commit -m "ghm preset one"' not in "".join(save_hint("one", repo, "?? .claude/\n")))
    bad += ["a repo with nothing to commit was told to commit"] * bool(save_hint("one", repo, ""))
    (repo / "mine.txt").write_text("mine\n", encoding="utf-8")
    (repo / "set.json").write_text("{}\n", encoding="utf-8")
    was = snapshot(repo, " M mine.txt\n M set.json\n")
    (repo / "set.json").write_text('{"x": 1}\n', encoding="utf-8")         # the apply wrote a file already changed
    hint = "".join(save_hint("one", repo, '?? .claude/a.py\n M mine.txt\n M set.json\n?? b c.md\n?? "q\\"$x"\nR  x.py -> y.py\n', was))
    bad += [f"the commit hint stages everything, or names the wrong files: {hint}"] * (
        "-A" in hint or "--all" in hint or """git add -- .claude/a.py set.json 'b c.md' 'q"$x' y.py &&""" not in hint
        or "not named" not in hint or "set.json already held" not in hint)
    bad += ["work that was uncommitted before the apply was named as the apply's"] * bool(save_hint("one", repo, " M mine.txt\n", was))
    bad += [f"a path with a quote is not one single-quoted word: {shown(chr(39) + 'a b')}"] * (shown("'a b") != "''\\''a b'")
    local = lambda: json.loads((repo / ".claude" / "settings.local.json").read_text(encoding="utf-8"))  # noqa: E731
    bad += ["a preset's setting was not set, or one Max set was overwritten"] * (
        local().get("promptCacheTtl") != "1h" or local().get("model") != "mine")
    bad += ["a piece's installer did not run"] * (not (repo / "got-kits-a.base").is_file() or not (repo / "got-guards-b.base").is_file())
    bad += ["a limit Max set by hand was overwritten"] * (local()["env"].get("X") != "mine")
    bad += ["the preset's limit was not set"] * (local()["env"].get("Y") != "2")
    bad += ["another key of the local settings was lost"] * (local().get("permissions") != {"deny": ["x"]})
    apply("two", repo, root)
    bad += ["the second preset did not replace the first one's limit"] * (local()["env"] != {"X": "mine", "Y": "9", "Z": "3"})
    bad += ["the first preset's setting outlived it, or Max's went with it"] * (
        "promptCacheTtl" in local() or local().get("model") != "mine")
    bad += ["the steps are not the second preset's"] * ((repo / ".claude" / "preset.md").read_text(encoding="utf-8").strip() != "TWO")
    for broken in ("gap", "dup"):
        try:
            apply(broken, repo, root)
            bad.append(f"preset `{broken}` was applied with a piece it cannot place")
        except SystemExit:
            pass
    bad += ["a refused preset still changed the workspace"] * ((repo / ".claude" / "preset.txt").read_text(encoding="utf-8").split()[0] != "two"
                                                             or "Q" in local()["env"])
    LF = ["-c", "core.autocrlf=false", "-c", "core.safecrlf=false"]     # a fixture add answers to no machine's line-ending choice
    kept = tmp / "kept"                                   # a repo whose own files must not change
    kept.mkdir()
    subprocess.run(["git", "init", "-q", "--template=", str(kept)], check=True)
    (kept / "tracked.txt").write_text("x", encoding="utf-8")
    (kept / ".claude").mkdir()                            # a .claude file the repo itself tracks, which the stage also writes
    (kept / ".claude" / "preset.md").write_text("MINE\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(kept), *LF, "add", "tracked.txt", ".claude/preset.md"], check=True)
    apply_local("one", kept, root)
    said = apply_local("one", kept, root)
    seen = subprocess.run(["git", "-C", str(kept), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    bad += ["a local apply left something git sees: " + seen] * (seen != "A  .claude/preset.md\nA  tracked.txt")
    bad += ["a local apply overwrote a file git tracks"] * ((kept / ".claude" / "preset.md").read_text(encoding="utf-8") != "MINE\n")
    bad += ["a local apply did not say it kept a tracked file"] * (not any(str(line).startswith("kept       .claude/preset.md") for line in said or []))
    bad += ["a local apply wrote the repo's own settings.json"] * (kept / ".claude" / "settings.json").exists()
    carried = json.loads((kept / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
    bad += ["a local apply did not carry the limits and the hooks"] * (carried.get("env", {}).get("Y") != "2" or not carried.get("hooks"))
    bad += ["a local apply run twice wired a hook twice"] * any(
        len(groups) != len({json.dumps(group, sort_keys=True) for group in groups}) for groups in carried.get("hooks", {}).values())
    bad += ["a piece's own file was carried into the repo"] * (kept / "got-kits-a.base").exists()
    # the preset changes: X changed, Y and model dropped; model was set by hand here, so it stays (three-way, 2026-12-04)
    carried["model"] = "set by hand"
    (kept / ".claude" / "settings.local.json").write_text(json.dumps(carried), encoding="utf-8")
    first = globals()["presets"]
    globals()["presets"] = lambda: {"one": {**first()["one"], "env": {"X": "9"}, "settings": {"promptCacheTtl": "1h"}}}
    apply_local("one", kept, root)
    again = json.loads((kept / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
    bad += ["a re-apply kept a limit its preset dropped"] * ("Y" in again.get("env", {}))
    bad += ["a re-apply did not follow a limit its preset changed"] * (again.get("env", {}).get("X") != "9")
    bad += ["a re-apply removed a value set by hand"] * (again.get("model") != "set by hand")
    globals()["presets"] = first
    apply_local("one", kept, root)
    # a piece the preset once installed is taken out of a folder that still runs it, unless the folder's own stack names it
    for own, stays in ("", False), ("budget.tide+hold\n", True):
        folder = tmp / f"dropped-{stays}"
        (folder / "config").mkdir(parents=True)
        (folder / "config" / "stack.txt").write_text(own, encoding="utf-8")
        settings_merge.kit(settings_merge.find_piece("budget.tide+hold", G.parent), folder, "tide_hold.py", {"UserPromptSubmit": ""}, "--hook")
        told = drop(["budget.tide+hold"], folder, G.parent)
        runs = "tide_hold" in (folder / ".claude" / "settings.json").read_text(encoding="utf-8")
        bad += [f"a dropped piece, named by the folder's stack: {stays}; still runs: {runs}; said {told}"] * (runs != stays or bool(told) == stays)
    # a hook file a piece ships but the stage lacks (a later piece took it out): an earlier apply's untouched copy goes,
    # one edited by hand stays (graph_serve.py, 2026-11-28)
    (root / "kits" / "a" / "a.base" / "left.py").write_text("# a.base ships it\n", encoding="utf-8")
    (root / "kits" / "a" / "a.base" / "edited.py").write_text("# a.base ships it\n", encoding="utf-8")
    (kept / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
    (kept / ".claude" / "hooks" / "left.py").write_text("# a.base ships it\n", encoding="utf-8")
    (kept / ".claude" / "hooks" / "edited.py").write_text("# changed by hand\n", encoding="utf-8")
    apply_local("one", kept, root)
    bad += ["a local apply kept a hook file its preset takes out"] * (kept / ".claude" / "hooks" / "left.py").exists()
    bad += ["a local apply removed a hook file that was edited by hand"] * (not (kept / ".claude" / "hooks" / "edited.py").exists())
    (kept / ".claude" / "hooks" / "edited.py").unlink(missing_ok=True)      # not carried, so git would see it below
    # a script only .mcp.json runs is not carried by a local apply, which writes no .mcp.json (graph_serve.py, 2026-12-13)
    serve = root / "kits" / "a" / "a.base" / "install.py"
    plain = serve.read_text(encoding="utf-8")
    serve.write_text(plain + "(Path(sys.argv[1]) / '.claude' / 'hooks').mkdir(parents=True, exist_ok=True)\n"
                     "(Path(sys.argv[1]) / '.claude' / 'hooks' / 'serve.py').write_text('x')\n"
                     "(Path(sys.argv[1]) / '.mcp.json').write_text('{\"mcpServers\": {\"g\": {\"args\": [\"serve.py\"]}}}')\n", encoding="utf-8")
    told = apply_local("one", kept, root)
    bad += ["a local apply carried a script only the .mcp.json it leaves out runs"] * (kept / ".claude" / "hooks" / "serve.py").exists()
    bad += ["a script left out for its .mcp.json was not said"] * (not any("serve.py" in line and "left out" in line for line in told))
    (kept / ".mcp.json").write_text('{"mcpServers": {"g": {"args": [".claude/hooks/serve.py"]}}}', encoding="utf-8")
    apply_local("one", kept, root)
    bad += ["a script the folder's own .mcp.json runs was not carried"] * (not (kept / ".claude" / "hooks" / "serve.py").exists())
    for path in (kept / ".mcp.json", kept / ".claude" / "hooks" / "serve.py"):
        path.unlink(missing_ok=True)
    # a hook copy the owner keeps different (kept-local.txt) stays, applied --local or not
    serve.write_text(plain + "(Path(sys.argv[1]) / '.claude' / 'hooks').mkdir(parents=True, exist_ok=True)\n"
                     "(Path(sys.argv[1]) / '.claude' / 'hooks' / 'own.py').write_text('x')\n", encoding="utf-8")
    for name, applied in (("own-local", apply_local), ("own-whole", apply)):
        hooks = tmp / name / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "--template=", str(tmp / name)], check=True)
        (hooks / "own.py").write_text("mine", encoding="utf-8")
        (hooks / "kept-local.txt").write_text("own.py 000000000000 mine\n", encoding="utf-8")
        applied("one", tmp / name, root)
        bad += [f"{applied.__name__} wrote over a hook copy kept-local.txt names"] * ((hooks / "own.py").read_text(encoding="utf-8") != "mine")
    serve.write_text(plain, encoding="utf-8")
    own = tmp / "own"                                     # a repo that tracks a file the preset also carries
    (own / ".claude").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--template=", str(own)], check=True)
    (own / ".claude" / "preset.md").write_text("THE REPO'S OWN\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(own), *LF, "add", ".claude/preset.md"], check=True)
    told = apply_local("one", own, root)
    seen = subprocess.run(["git", "-C", str(own), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    bad += [f"a local apply wrote over a file git tracks: {seen!r}"] * (
        seen != "A  .claude/preset.md" or (own / ".claude" / "preset.md").read_text(encoding="utf-8") != "THE REPO'S OWN\n")
    bad += ["a tracked file that was kept was not said"] * (not any(line.startswith("kept") and "preset.md" in line for line in told))
    bad += ["a tracked file was named in the clone's exclude file"] * (
        "/.claude/preset.md" in (own / ".git" / "info" / "exclude").read_text(encoding="utf-8").splitlines())
    bad += ["beside a tracked file, the untracked ones were not carried"] * (not (own / ".claude" / "preset.txt").is_file())
    (own / ".claude" / "preset.md").unlink()             # tracked, deleted in the folder: not written back, and no crash
    told = apply_local("one", own, root)
    bad += ["a tracked file deleted in the folder was written back, or not said"] * (
        (own / ".claude" / "preset.md").exists() or not any(line.startswith("kept") and "deleted" in line for line in told))
    # The card's three (2026-12-04_wfqtkYSX): GithubMaster tracks .claude/bin/leanp.py, .claude/preset.txt and
    # .claude/hooks/hookkit.py, and the stage writes all three. Two applies leave each byte for byte, and git sees nothing.
    card = tmp / "card"
    names = (".claude/bin/leanp.py", ".claude/preset.txt", ".claude/hooks/hookkit.py")
    for rel in names:
        (card / rel).parent.mkdir(parents=True, exist_ok=True)
        (card / rel).write_text(f"MINE {rel}\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "--template=", str(card)], check=True)
    subprocess.run(["git", "-C", str(card), *LF, "add", *names], check=True)
    serve.write_text(plain + "".join(f"(Path(sys.argv[1]) / {rel!r}).parent.mkdir(parents=True, exist_ok=True)\n"
                                     f"(Path(sys.argv[1]) / {rel!r}).write_text('PRESET')\n" for rel in names[::2]), encoding="utf-8")
    apply_local("one", card, root)
    told = apply_local("one", card, root)
    serve.write_text(plain, encoding="utf-8")
    seen = subprocess.run(["git", "-C", str(card), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    bad += [f"a local apply changed a tracked leanp.py, preset.txt or hookkit.py: {seen!r}"] * (
        seen != "\n".join(f"A  {rel}" for rel in sorted(names)) or any((card / rel).read_text(encoding="utf-8") != f"MINE {rel}\n" for rel in names))
    bad += [f"a kept tracked file was not said: {rel}" for rel in names if not any(line.startswith("kept") and rel in line for line in told)]
    inner = own / "packages" / "app [1]#x"                      # a folder inside a repo: its carried files must be ignored too
    inner.mkdir(parents=True)
    apply_local("one", inner, root)
    seen = subprocess.run(["git", "-C", str(own), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
    bad += [f"a local apply in a folder inside a repo left files git sees: {seen!r}"] * ("packages/" in seen)
    if sys.platform != "win32":     # a break in a folder's name: \x85 git reads whole, \n it cuts (Windows forbids \n)
        nel = own / "packages" / "pkg\x85x"
        try:
            nel.mkdir()
        except UnicodeEncodeError:                            # an ASCII locale cannot name it: nothing to test there
            nel = None
        if nel:
            apply_local("one", nel, root)
            apply_local("one", nel, root)                     # read back and written again: the old rewrite cut it here
            rows = (own / ".git" / "info" / "exclude").read_text(encoding="utf-8").split("\n")
            bad += [f"an exclude line with \\x85 was cut into another path: {[r for r in rows if r.startswith('/packages/pkg')]}"] * (
                any(r.startswith("/packages/pkg") and "\x85" not in r for r in rows))
        cut = own / "packages" / "a\nb"
        cut.mkdir()
        before = (own / ".git" / "info" / "exclude").read_bytes()
        try:
            apply_local("one", cut, root)
            bad += ["a folder with \\n in its name was applied: its exclude line would ignore another folder"]
        except SystemExit as stop:
            bad += [f"a folder with \\n in its name was not refused: {stop}"] * ("REFUSED" not in str(stop))
        bad += ["a refused apply still changed the exclude file"] * ((own / ".git" / "info" / "exclude").read_bytes() != before)
        bad += ["a refused apply still carried files"] * (cut / ".claude").exists()
    shared = tmp / "shared"                              # a repo whose committed settings.json already runs readyGHM
    (shared / ".claude").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--template=", str(shared)], check=True)
    (shared / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command",
        "command": 'python -B "$CLAUDE_PROJECT_DIR/loadout/readyGHM.py" --start "$CLAUDE_PROJECT_DIR"'}]}]}}), encoding="utf-8")
    apply_local("one", shared, root)
    wired = json.dumps(json.loads((shared / ".claude" / "settings.local.json").read_text(encoding="utf-8")).get("hooks", {}))
    bad += ["a local apply wired again, by another path, a script the repo's settings.json already runs"] * ("readyGHM.py" in wired)
    ready = 'python -B "$CLAUDE_PROJECT_DIR/loadout/readyGHM.py" --start "$CLAUDE_PROJECT_DIR"'
    run = lambda line: [{"hooks": [{"type": "command", "command": line}]}]  # noqa: E731
    for name, lists in (("a switchboard slot", {"switchboard.json": json.dumps({"slots": [{"event": "SessionStart", "command": ready}]})}),
                        ("the start list", {"startpack.txt": f"# list\nfirst {ready}\n"})):
        behind = tmp / ("behind-" + name.split()[-1])     # the repo's settings.json names only the runner of readyGHM
        (behind / ".claude").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "--template=", str(behind)], check=True)
        (behind / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": run(
            'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run SessionStart') + run(
            'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_startpack.py" --hook')}}), encoding="utf-8")
        for file, text in lists.items():
            (behind / ".claude" / file).write_text(text, encoding="utf-8")
        apply_local("one", behind, root)
        wired = json.dumps(json.loads((behind / ".claude" / "settings.local.json").read_text(encoding="utf-8")).get("hooks", {}))
        bad += [f"a local apply wired again a script {name} of the repo already runs"] * ("readyGHM.py" in wired)
    boarded = tmp / "boarded"                            # the same, but run through a switchboard slot (doctor "twice", 2026-12-18)
    (boarded / ".claude").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--template=", str(boarded)], check=True)
    (boarded / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command",
        "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run SessionStart'}]}]}}), encoding="utf-8")
    (boarded / ".claude" / "switchboard.json").write_text(json.dumps({"version": 1, "slots": [{"event": "SessionStart",
        "command": 'python -B "$CLAUDE_PROJECT_DIR/loadout/readyGHM.py" --start "$CLAUDE_PROJECT_DIR"'}]}), encoding="utf-8")
    apply_local("one", boarded, root)
    wired = json.dumps(json.loads((boarded / ".claude" / "settings.local.json").read_text(encoding="utf-8")).get("hooks", {}))
    bad += ["a local apply wired again a script the repo's switchboard already runs"] * ("readyGHM.py" in wired)
    stale = tmp / "stale"                                 # an older apply's settings.local.json already holds the twin
    shutil.copytree(shared, stale)
    (stale / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command",
        "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/readyGHM.py" --start'}]}]}, "env": {"MINE": "1"}}), encoding="utf-8")
    apply_local("one", stale, root)
    left = json.loads((stale / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
    bad += ["a local apply kept a twin an older apply had left in settings.local.json"] * ("readyGHM.py" in json.dumps(left.get("hooks", {})))
    bad += ["a local apply that took a twin out lost the file's own env"] * (left.get("env", {}).get("MINE") != "1")
    try:
        apply_local("one", tmp / "home-not-a-repo-yet", root)
        bad.append("a local apply accepted a folder that is no git repository")
    except SystemExit:
        pass
    apply_local("one", tmp, root)                         # a folder holding repos: a multi-repo session's folder
    outer = subprocess.run(["git", "-C", str(tmp), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    inner = subprocess.run(["git", "-C", str(kept), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    bad += [f"a folder of repos did not take the preset with git seeing nothing: {outer!r} {inner!r}"] * (
        outer != "" or inner != "A  .claude/preset.md\nA  tracked.txt" or not json.loads((tmp / ".claude" / "settings.local.json").read_text(
            encoding="utf-8")).get("hooks"))
    if hasattr(os, "getuid") and os.getuid() == 0:         # only root can hand a folder to another user, as the cloud host does
        held, os.environ["GIT_CONFIG_GLOBAL"] = os.environ.get("GIT_CONFIG_GLOBAL"), str(tmp / "gitconfig")
        apart = Path(tempfile.mkdtemp())                   # tmp is a repo itself by now
        try:
            theirs, foreign = apart / "theirs", apart / "foreign"
            for folder in (theirs / "one", foreign):
                subprocess.run(["git", "init", "-q", "--template=", str(folder)], check=True)
            for folder in (theirs, foreign):
                os.chown(folder, 12345, 12345)
            apply_local("one", theirs, root)
            bad += ["a start folder another user owns did not take the preset"] * (not (theirs / ".claude" / "settings.local.json").is_file())
            bad += ["a repository this setup did not make was trusted"] * trust_own(foreign)
        except SystemExit as error:
            bad.append(f"a start folder another user owns refused the preset: {error}")
        finally:
            shutil.rmtree(apart, ignore_errors=True)
            os.environ.pop("GIT_CONFIG_GLOBAL")
            os.environ.update({"GIT_CONFIG_GLOBAL": held} if held is not None else {})
    home = tmp / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "settings.json").write_text('{"enabledPlugins": {"on@m": true, "off@m": true}}', encoding="utf-8")
    (repo / ".claude" / "settings.json").write_text('{"enabledPlugins": {"off@m": false}}', encoding="utf-8")
    checked = outside({"outside": [{"needs": "plugin:on@m", "how": "-"}, {"needs": "plugin:off@m", "how": "turn it on"},
                                   {"needs": "hand:type a skill", "how": "/x"}]}, repo, home)
    bad += ["`outside` judged a plugin or a step by hand wrongly: " + "; ".join(checked)] * (
        [line.split()[1] for line in checked] != ["ok", "MISSING", "BY"] or not checked[1].endswith("turn it on"))
    for name, preset in real.items():
        size = len("\n".join(preset["workflow"]).encode())
        bad += [f"{name}: its steps are {size} bytes, over the 1,200 shown at start"] * (size > 1200)
        bad += [f"{name}: the file's name and its `name` differ"] * (preset.get("name") != name)
        bad += [f"{name}: `{key}` is missing" for key in ("for", "pieces", "env", "workflow", "leaves_out") if key not in preset]
        bad += [f"{name}: an `outside` entry is not plugin:/hand: with a how" for need in preset.get("outside", [])
                if need.get("needs", "").split(":")[0] not in ("plugin", "hand") or not need.get("how")]
        for piece in preset.get("pieces", []):              # a piece cut from loadout must not leave a preset unappliable
            try:
                settings_merge.find_piece(piece.split()[0])
            except LookupError as why:
                bad.append(f"{name}: {why}")
    # lean-short is lean-long with a 5-minute cache (ticket 17). A change to lean-long must reach it, or it stops being that.
    if "lean-short" in real and "lean-long" in real:
        def twin(preset: dict) -> dict:
            copy = json.loads(json.dumps(preset))
            for key in ("name", "for", "leaves_out"):
                copy.pop(key, None)
            copy.get("settings", {}).pop("promptCacheTtl", None)
            copy.get("judged", {}).pop("promptCacheTtl", None)
            copy["workflow"] = copy["workflow"][1:]
            return copy
        bad += ["lean-short differs from lean-long in more than its cache: copy lean-long's change into it"] * (
            twin(real["lean-short"]) != twin(real["lean-long"]) or real["lean-short"]["settings"].get("promptCacheTtl") != "5m")
    # Claude Code 2.1.332 refuses a whole settings file whose skillListingBudgetFraction is 0 (it must be above 0):
    # every other setting in it is then off too. lean-long, lean-short and lean-talk held 0 from 2026-11-25 until
    # 2026-11-29, so their Concise style, 1h cache and the rest never applied in a workspace they were applied to.
    bad += [f"{name}: skillListingBudgetFraction must be above 0 (0 makes Claude Code drop the whole settings file)"
            for name, p in real.items()
            if isinstance(p.get("settings", {}).get("skillListingBudgetFraction"), (int, float))
            and not p["settings"]["skillListingBudgetFraction"] > 0]
    # lean-talk is lean-long plus the caveman plugin (ticket 22). It fell behind once (2026-11-28: no graphify.nomcp,
    # so the cloud setup, which applies lean-talk, left graph_serve.py with nothing running it). A change to lean-long must reach it.
    if "lean-talk" in real and "lean-long" in real:
        talk, long_ = real["lean-talk"], real["lean-long"]
        # 2026-11-29: GithubMaster's own caveman plugin replaced the third-party one, so lean-long's
        # `--off caveman@caveman` stays (that plugin must stay off) and its steps hook, which caveman.steps was, is inside it.
        cave = "plugins.on --on caveman@githubmaster"
        bad += ["lean-talk's pieces are not lean-long's plus plugins.on caveman@githubmaster: copy lean-long's change into it"] * (
            talk["pieces"] != long_["pieces"] + [cave])
        bad += ["lean-talk's env is not lean-long's: copy lean-long's change into it"] * (talk["env"] != long_["env"])
        bad += ["lean-talk's settings or steps differ from lean-long's"] * (
            talk.get("settings") != long_.get("settings") or talk["workflow"][1:] != long_["workflow"][1:])
    # sure-quality (the default from 2026-11-29) is lean-long plus three quality steps: the same pieces, env and
    # settings. A change to lean-long must reach it too, or the default falls behind as lean-talk once did.
    if "sure-quality" in real and "lean-long" in real:
        sure, long_ = real["sure-quality"], real["lean-long"]
        # 2026-11-30 (Max: all memory pieces in the default): sure-quality is lean-long's pieces, then MEMORY_SET, then CHECK_SET.
        bad += ["sure-quality's pieces are not lean-long's plus the memory and check sets: copy lean-long's change into it"] * (
            sure["pieces"] != long_["pieces"] + MEMORY_SET + CHECK_SET)
        bad += ["sure-quality's env is not lean-long's: copy lean-long's change into it"] * (sure["env"] != long_["env"])
        bad += ["sure-quality's settings differ from lean-long's"] * (sure.get("settings") != long_.get("settings"))
    # The five session types (Deep Work report, 2026-11-20) differ only in steps and limits: one list of pieces, one
    # set of setting keys, so switching type leaves nothing behind (no piece has an uninstaller).
    kinds = [real[name] for name in ("plan", "deep", "batch", "review", "away") if name in real]
    bad += ["the session-type presets (plan, deep, batch, review, away) do not share one list of pieces and setting keys"] * (
        any(k["pieces"] != kinds[0]["pieces"] or set(k.get("settings", {})) != set(kinds[0].get("settings", {})) for k in kinds))
    for item in bad:
        print("  " + item)
    print("PRESETS FAILED" if bad else f"PRESETS OK ({len(real)} presets)")
    return 1 if bad else 0


if __name__ == "__main__":
    settings_merge.own_repo()          # started from a hook: the folder given is the repo, not the one git lent the hook
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] in (["show"], ["apply"]) and args[1:] and args[1] not in presets():
        raise SystemExit(f"REFUSED: there is no preset named {args[1]!r}. The presets: {', '.join(presets())}")
    if args[:1] == ["list"]:
        for name, preset in presets().items():
            print(f"{name:14} {len(preset['pieces']):2} pieces  {preset['for']}")
    elif args[:1] == ["show"] and len(args) == 2:
        preset = preset_named(args[1])
        print(f"{args[1]}: {preset['for']}\npieces: " + " + ".join(preset["pieces"]) + "\nlimits: "
              + ", ".join(f"{k}={v}" for k, v in preset["env"].items()) + f"\nleaves out: {preset['leaves_out']}\n\n" + "\n".join(preset["workflow"])
              + "".join(f"\njudged     {key}: {why}" for key, why in preset.get("judged", {}).items())
              + "".join("\n" + line for line in outside(preset)))
    elif args[:1] == ["apply"] and len(args) == 4 and args[3] == "--local":
        sys.stdout.reconfigure(encoding="utf-8")
        preset_named(args[1])
        print("\n".join(apply_local(args[1], Path(args[2])) + settled(Path(args[2]))))
    elif args[:1] == ["apply"] and len(args) in (3, 4) and args[3:] in ([], ["--install-tools"]):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.path.insert(0, str(G))
        import readyGHM as ready
        gaps = ready.missing([piece.split()[0] for piece in preset_named(args[1])["pieces"]])
        if gaps and args[3:]:
            print("\n".join(ready.install(gaps)))
            gaps = ready.missing([piece.split()[0] for piece in presets()[args[1]]["pieces"]])
        ready.shout(gaps, Path(args[2]).resolve().as_posix())
        was = snapshot(Path(args[2]).resolve(), uncommitted(Path(args[2]).resolve()))
        print("\n".join(apply(args[1], Path(args[2])) + save_hint(args[1], Path(args[2]).resolve(), uncommitted(Path(args[2]).resolve()), was)))
    elif args[:1] == ["restore"] and len(args) == 2:
        print(restore(Path(args[1])) or "nothing to put back")
    else:
        print(__doc__)
        # Words it does not know are a refusal, not the guide: a setup script that ran `apply ... --local` on a
        # copy without --local read exit 0 and every cloud session started without the preset (2026-11-24).
        sys.exit(2 if args else 0)
