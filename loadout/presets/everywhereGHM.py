"""everywhereGHM: one preset in every folder a Claude session opens on this PC, not only in GithubMaster's own.
Max, 2026-12-07: "I want all sessions to start with sure-quality applied, not just githubmaster s sessions."
Max, 2026-12-10: "yes replace": frugal is the preset now (`on` with no name), and a folder on sure-quality is moved.
Max, 2026-12-12: "make it fully done": spark-long is the preset now (`on` with no name); frugal and sure-quality folders move.
Max, 2026-12-13: "save the winner as default": soup-champion is the preset now; frugal and sure-quality folders
move. A folder on spark-long (long projects, GithubMaster itself) keeps it: that is a choice, not an old default.
Max, 2026-12-18: "do, commit, push, save, and merge everything you recommend": bone-layers is the preset now, on a
held-out, code-graded three-session exam (workshop/research/2026-12-17_start-layers/RESULTS.md); soup-champion,
frugal and sure-quality folders move.
The same day, a second paired bench: bone-ledger (the ledger layer only) matched bone-layers on the three-session
exam (7, 9, 7 both) at less cost (GHM proof 0.53x bare against 0.61x), so it is the preset now; bone-layers folders move.
Max, 2026-12-18 ("yes", if it passes the default bar): keel is the preset now. Eight paired rounds of the three-session
exam: keel 9,9,9,9,8,9,8,9 at $0.023 against bone-ledger 9,7,7,9,6,9,9,9 at $0.029
(workshop/research/2026-12-18_keel/RESULTS.md); bone-ledger, bone-layers, soup-champion, frugal and sure-quality folders move.
Max, 2027-01-01: "every new session and most old sessions must have the new default preset applied at your will":
`on keel-harbor` puts that preset on a PC and moves its keel folders too; `on` with no name moves them back. keel stays
the default here until keel-harbor is proven by bench rows (checkupGHM's rule; workshop/research/2027-01-01_one-preset/).

    python <GithubMaster>/loadout/presets/everywhereGHM.py on [<preset>] [--without <piece>]...
        puts one SessionStart hook in the user's own settings (~/.claude/settings.json): every session, in any folder
    python <GithubMaster>/loadout/presets/everywhereGHM.py off       takes that hook out again
    python <GithubMaster>/loadout/presets/everywhereGHM.py status    says whether the hook is in, and what it runs
    python <GithubMaster>/loadout/presets/everywhereGHM.py --start <preset> [--without <piece>]... [<folder>]
        what the hook runs (also the cloud setup script, with a folder): applies the preset to a folder that has none
    python <GithubMaster>/loadout/presets/everywhereGHM.py --selftest

Why a hook that applies the preset, and not the preset's pieces in ~/.claude: every hook a piece installs runs
"$CLAUDE_PROJECT_DIR/.claude/hooks/<script>.py", and the scripts find their root from where they sit. In the user's
own settings those paths name each folder's .claude/hooks/, where nothing was installed, and a script copied to
~/.claude/hooks/ takes the home folder for its root. So the hook gives each folder the preset the tested way:
presetGHM's apply --local, which writes only what git ignores (.claude/settings.local.json, hook scripts, steps).

What --start does in a folder, in order, and says in one line to the owner when it does anything:
  home folder or a drive's top   nothing: an apply there writes ~/.claude/settings.json, the user's own file
  .claude/preset.txt names it    nothing, silent (every later session in that folder); once more when the core or the preset changed
  names another preset           nothing: that folder's choice stays; told
  not a git repo nor a folder of repos   nothing: a local apply hides its files from git, and there is no git; told
  else                           apply --local, leaving out each piece whose program is not on this PC (readyGHM)
                                 and each --without piece; told what was left out
A run already busy in the same folder (two sessions started at once) is left to finish: the second says nothing.
The preset's own hooks are read by Claude Code once they are written (settings reload); its SessionStart steps
show from the next session, so the steps are also handed to this session here.

Bench runs are not reached: GithubMaster's bench starts claude with --setting-sources project (or project,local),
deck's with "", and neither reads the user's own settings, where this hook lives.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
# A preset that replaces another (Max, 2026-12-10: "yes replace", frugal for sure-quality): a folder that records the
# old one is moved, not left alone. Its GithubMaster hooks and the old preset's settings come out of
# .claude/settings.local.json first (a copy is kept beside it), because a local apply never overwrites what is there.
REPLACES = {"keel-harbor": ("keel", "bone-ledger", "bone-layers", "soup-champion", "frugal", "sure-quality"),
            "keel": ("keel-harbor", "bone-ledger",     # keel-harbor: so that `on` with no name undoes it in every folder
                     "bone-layers", "soup-champion", "frugal", "sure-quality"),
            "bone-ledger": ("bone-layers", "soup-champion", "frugal", "sure-quality"),
            "bone-layers": ("soup-champion", "frugal", "sure-quality"),
            "soup-champion": ("frugal", "sure-quality"), "spark-long": ("frugal", "sure-quality"),
            "frugal": ("sure-quality",)}
# The default follows GithubMaster, not the day `on` ran: `on` with no name writes `--start default`, read here at every
# start. A hook written before (`--start frugal`, `--start sure-quality`) names an old default, so it moves to this one
# too; a preset chosen by name with `on <name>` is written with `--keep` and stays. Max, 2026-12-12: "every session".
DEFAULT = "keel"
TAG = "everywhereGHM.py"                  # how `off` and `status` know the hook: the script's own name in its command
# The one place a kind of folder leaves pieces out (undo: delete its entry). Max, 2026-12-07: in deck "don't ruin
# anything about deck only add stuff that increases decks quality"; Q11, 2026-12-09. A read of both hook sets found
# these clash with deck's own hooks (a second Stop block, a second handoff ask, a second compaction brief, a second
# shell-output cut) or repeat what deck already does (state cards, notes, its log). memory.base stays: memory.graph
# needs it.
SKIP = {
    "deck": {"marker": "deck/hookrun.py",
             "pieces": ["trim.pointer", "lift.changed", "lift.decider", "deep.check", "cache.handoff", "compact.base",
                        "compact.indra", "packet.state", "memory.fractal", "decide.log", "subagents.base",
                        "keel.os", "start.layers"]},     # a second Stop block and a second start brief beside deck's own
}

# Kept in GithubMaster's own data folder, not in the folder applied to: there git would see them.
DATA = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "everywhere"
STALE = 900                               # seconds: a lock older than this was left by a run that died


def user_settings(home: Path | None = None) -> Path:
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(base) / "settings.json" if base and home is None else (home or Path.home()) / ".claude" / "settings.json"


def command(preset: str, without: list[str]) -> str:
    name = "default" if preset == DEFAULT else preset + (" --keep" if preset in REPLACES.get(DEFAULT, ()) else "")
    return " ".join([f'"{sys.executable}"', "-S", "-B", f'"{HERE}"', "--start", name,
                     *[f"--without {piece}" for piece in without]])


def ours(group: dict) -> bool:
    return any(TAG in hook.get("command", "") for hook in group.get("hooks", []))


def keep(target: Path, before: bytes) -> Path:
    """A copy of the user's settings as they were, under a name no earlier copy has: created, never overwritten
    (two `on` in one second once wrote the second copy over the first, so the owner's own file was lost)."""
    stamp = time.strftime('%Y%m%d-%H%M%S')
    for n in range(1, 1000):
        backup = target.with_name(f"settings.before-everywhere.{stamp}{'' if n == 1 else f'-{n}'}.json")
        try:
            with open(backup, "xb") as out:
                out.write(before)
            return backup
        except FileExistsError:
            continue
    raise SystemExit(f"STOPPED: 999 backups of {target} in one second; nothing written")


def on(preset: str, without: list[str], target: Path | None = None) -> str:
    sys.path.insert(0, str(HERE.parent))
    import presetGHM
    presetGHM.preset_path(preset)                      # an unknown name stops here, before any file is written
    target = target or user_settings()
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    starts = settings.setdefault("hooks", {}).setdefault("SessionStart", [])
    starts[:] = [group for group in starts if not ours(group)]
    sys.path.insert(0, str(HERE.parents[1]))
    import settings_merge                              # the time limit every GithubMaster hook gets
    hook = {"type": "command", "command": command(preset, without)}
    starts.append({"hooks": [{**hook, "timeout": settings_merge.limit("SessionStart", hook)}]})
    text = json.dumps(settings, indent=2) + "\n"
    if target.is_file():
        before = target.read_bytes()
        try:                                                          # already on with this preset: nothing to keep
            same = json.loads(before.decode("utf-8-sig", errors="replace")) == settings   # line ends aside (CRLF)
        except ValueError:
            same = False
        if same:
            return f"ON already: every session on this PC gets {preset} in its folder at start ({target})"
        keep(target, before)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return f"ON: every session on this PC gets {preset} in its folder at start ({target})" + (
        f"; left out: {', '.join(without)}" if without else "")


def off(target: Path | None = None) -> str:
    target = target or user_settings()
    if not target.is_file():
        return f"OFF already: {target} does not exist"
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    starts = settings.get("hooks", {}).get("SessionStart", [])
    kept = [group for group in starts if not ours(group)]
    if len(kept) == len(starts):
        return f"OFF already: no {TAG} hook in {target}"
    settings["hooks"]["SessionStart"] = kept
    if not kept:
        del settings["hooks"]["SessionStart"]
    if not settings["hooks"]:
        del settings["hooks"]
    target.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return f"OFF: the {TAG} hook is out of {target}; folders that already got the preset keep it"


def status(target: Path | None = None) -> str:
    target = target or user_settings()
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    mine = [hook["command"] for group in settings.get("hooks", {}).get("SessionStart", []) if ours(group)
            for hook in group["hooks"]]
    return f"ON in {target}: {mine[0]}" if mine else f"OFF: no {TAG} hook in {target}"


def commits_preset(folder: Path) -> bool:
    """git tracks this folder's preset record and its settings.json wires hooks: a local apply cannot take those out, so
    another preset would run on top of them, and again at every start (brain, 2027-01-02: 87 committed hook groups + 23)."""
    import subprocess
    listed = subprocess.run(["git", "-C", str(folder), "ls-files", ".claude/preset.txt", ".claude/settings.json"],
                            capture_output=True, text=True).stdout.split()
    if len(listed) != 2:
        return False
    try:
        return bool(json.loads((folder / ".claude" / "settings.json").read_text(encoding="utf-8-sig")).get("hooks"))
    except (OSError, ValueError, AttributeError):
        return False


def is_repo(folder: Path) -> bool:
    import subprocess
    # A repo's own top, or a folder of repos that no checkout holds. A folder inside a checkout is neither: on
    # 2026-12-18 GithubMaster's .claude/worktrees/ (inside the checkout, its children worktrees) got a preset.
    top = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode == 0:
        return Path(top.stdout.strip()).resolve() == folder.resolve()
    return any((child / ".git").exists() for child in folder.iterdir() if child.is_dir())


class quiet:
    """Everything printed by this process and its child programs goes to a log file: a hook's stdout is its JSON."""

    def __init__(self, logfile: Path, mode: str = "a"):
        self.logfile, self.mode = logfile, mode

    def __enter__(self):
        sys.stdout.flush()
        self.saved, self.log = os.dup(1), open(self.logfile, self.mode, encoding="utf-8")
        os.dup2(self.log.fileno(), 1)
        return self

    def __exit__(self, *_):
        sys.stdout.flush()
        os.dup2(self.saved, 1)
        os.close(self.saved)
        self.log.close()


def take(lock: Path) -> bool:
    """One holder at a time; a lock older than STALE was left by a run that died."""
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except FileExistsError:
        if time.time() - lock.stat().st_mtime < STALE:
            return False
        lock.unlink(missing_ok=True)
        return take(lock)


def made_of(preset: str) -> str:
    """One word that changes when the core (loadout/core.seal: a rare, sealed change) or the preset's own file does. A folder that got
    the preset before such a change gets it again at its next start: until 2026-12-31 it kept the pieces of its first day for ever."""
    import presetGHM
    return hashlib.sha256(b"".join(page.read_bytes().replace(b"\r\n", b"\n") for page in (HERE.parents[1] / "core.seal", presetGHM.preset_path(preset))
                                   if page.is_file())).hexdigest()[:16]


def fitted(preset: str, folder: Path) -> str:
    """What `made` carries besides, where the preset fits plugins to the folder (plugins.lean --fit): it changes when a
    package.json starts to name expo, or config/plugins-kept.txt gets a line, and the folder gets the preset again."""
    import presetGHM
    if not any(piece.split()[0] == "plugins.lean" and "--fit" in piece for piece in presetGHM.presets()[preset]["pieces"]):
        return ""
    sys.path.insert(0, str(HERE.parents[1]))
    import settings_merge
    lean = settings_merge.piece(settings_merge.find_piece("plugins.lean") / "install.py")
    return "+" + hashlib.sha256(json.dumps(lean.fit(folder), sort_keys=True).encode()).hexdigest()[:8]


def skipped(folder: Path) -> list[str]:
    return [piece for kind in SKIP.values() if (folder / kind["marker"]).is_file() for piece in kind["pieces"]]


def head(text: str) -> str:
    """A script's first line that says something: GithubMaster's open with `<name>: what it is for`."""
    return next((line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#!")), "")


def loadout_scripts() -> dict[str, list[Path]]:
    """Every script a GithubMaster piece can copy into a folder's .claude/hooks/, by file name."""
    found: dict[str, list[Path]] = {}
    for path in HERE.parents[1].rglob("*.py"):
        found.setdefault(path.name, []).append(path)
    # the one file an installer copies under another name (doctorGHM.RENAMED): ship-guarded's session_guard.py was left
    # behind by a move to spark-long, judged by a name no loadout script has (2026-12-13)
    found["session_guard.py"] = [HERE.parents[1] / "guards" / "layout" / "guard.py"]
    return found


def installed(copy: Path, sources: list[Path]) -> bool:
    """Is the script at `copy` one GithubMaster put there? A name alone says nothing: an owner's own guard.py or
    install.py shares a name with a loadout script (2026-12-11: the owner's guard.py hook was stripped). It is ours
    when its text is a loadout script's (line ends aside), or opens with the same first line (an older version of
    it). A script that is no longer there is judged by its name: there is nothing else left to judge it by."""
    try:
        text = copy.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        return True
    first = head(text)
    for source in sources:
        try:
            theirs = source.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        except OSError:
            continue
        if theirs == text or (first and head(theirs) == first):
            return True
    return False


def strip_old(folder: Path, old: str) -> str:
    """Take a replaced preset's local wiring out of a folder: each hook group in .claude/settings.local.json that runs
    a script some GithubMaster piece installed (judged by its text: installed()) or a GithubMaster tool, and each of
    the old preset's settings and limits still at the value it set. The owner's own hooks (in .claude/hooks/ or not),
    values and permissions stay. The file as it was is kept once as settings.local.before-<preset>.json."""
    local = folder / ".claude" / "settings.local.json"
    if not local.is_file():
        return ""
    sys.path.insert(0, str(HERE.parent))
    import presetGHM
    data = json.loads(local.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        return "settings.local.json is not an object; left as it is"
    backup = local.with_name(f"settings.local.before-{old}.json")
    if not backup.exists():                             # a run that failed after this keeps the owner's first copy
        backup.write_bytes(local.read_bytes())
    scripts = loadout_scripts()
    copies: set = set()                                 # the hook scripts the taken-out groups ran, ours by their text
    def ours(group) -> bool:
        if not isinstance(group, dict):
            return False
        found = set()                                   # every hook of the group, not the first one only
        for hook in group.get("hooks", []) if isinstance(group.get("hooks"), list) else []:
            line = str(hook.get("command", "") if isinstance(hook, dict) else "").replace("\\", "/")
            rest = line.split(".claude/hooks/", 1)[1].split() if ".claude/hooks/" in line else []
            named = rest[0].strip('"\'') if rest else ""
            if named in scripts and installed(folder / ".claude" / "hooks" / named, scripts[named]):
                found.add(named)
            elif "githubmaster" in line.lower() or "GHM.py" in line:
                found.add("")
        copies.update(name for name in found if name)
        return bool(found)
    taken, hooks = 0, data.get("hooks")
    if isinstance(hooks, dict):
        for event in list(hooks):
            groups = hooks[event] if isinstance(hooks[event], list) else []
            kept = [group for group in groups if not ours(group)]
            taken += len(groups) - len(kept)
            if kept or not groups:
                hooks[event] = kept if groups else hooks[event]
            else:
                del hooks[event]
        if not hooks:
            del data["hooks"]
    try:
        was = presetGHM.presets()[old]
    except (KeyError, SystemExit):
        was = {}
    for key, value in was.get("settings", {}).items():
        if data.get(key) == value:
            data.pop(key)
    env = data.get("env")
    if isinstance(env, dict):
        for key, value in was.get("env", {}).items():
            if env.get(key) == value:
                env.pop(key)
        if not env:
            del data["env"]
    removed = drop_scripts(folder, data, copies | piece_scripts(folder, scripts))
    deny = data.get("permissions", {}).get("deny") if isinstance(data.get("permissions"), dict) else None
    if isinstance(deny, list):                          # the old preset's guard on a script that is gone guards nothing
        data["permissions"]["deny"] = [rule for rule in deny if not any(
            rule in (f"Edit(.claude/hooks/{name})", f"Write(.claude/hooks/{name})") for name in removed)]
    local.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return f"{taken} hook group(s) of {old} taken out" + (f", {len(removed)} of its scripts removed" if removed else "")


def piece_scripts(folder: Path, scripts: dict) -> set:
    """The scripts here that are GithubMaster's by their text and that git does not track: what an apply carried. A gate's
    steps, a library only the old hooks imported, a script only another old script ran: no hook group names them, so the
    groups alone miss them (2026-12-13: a sure-quality folder moved to spark-long kept seven, each a doctor fault: not
    run). A tracked one is the repo's own, never removed here."""
    hooks = folder / ".claude" / "hooks"
    if not hooks.is_dir():
        return set()
    listed = subprocess.run(["git", "-C", str(folder), "ls-files", "-z", ".claude/hooks"], capture_output=True, text=True)
    tracked = {Path(name).name for name in listed.stdout.split("\0") if name} if listed.returncode == 0 else None
    if tracked is None:
        return set()                                    # cannot tell what git tracks: remove nothing beyond the groups
    return {path.name for path in hooks.glob("*.py") if path.name in scripts and path.name not in tracked
            and installed(path, scripts[path.name])}


def drop_scripts(folder: Path, data: dict, candidates: set) -> set:
    """Remove each candidate nothing left runs, again and again until none goes: a script is run when a hook, a server, a
    check or a brief names it (permissions only guard it, they do not run it), or when a script still here names it.
    The new preset's apply copies back whatever it runs. A script the owner's own settings.json runs is never removed."""
    def runners(settings) -> str:
        return json.dumps({key: value for key, value in settings.items() if key != "permissions"}) if isinstance(settings, dict) else ""
    shared = folder / ".claude" / "settings.json"
    try:
        theirs = json.loads(shared.read_text(encoding="utf-8-sig")) if shared.is_file() else {}
    except ValueError:
        theirs = {"raw": shared.read_text(encoding="utf-8", errors="replace")}   # unreadable: everything in it counts as run
    outside = runners(data) + runners(theirs) + "".join(
        place.read_text(encoding="utf-8", errors="replace") for place in
        (folder / ".mcp.json", folder / "config" / "checks.txt", folder / ".claude" / "briefs.json",
         Path.home() / ".claude" / "settings.json") if place.is_file())          # a user-wide hook may run a copy here
    hooks, removed = folder / ".claude" / "hooks", set()
    while True:
        here = {path.name: path.read_text(encoding="utf-8", errors="replace") for path in hooks.glob("*.py")} if hooks.is_dir() else {}
        gone = {name for name in candidates - removed if name in here and not any(
            re.search(r"(?<![\w.])" + re.escape(name[:-3]) + r"(?![\w])", text)
            for text in [outside] + [other for key, other in here.items() if key != name])}
        if not gone:
            return removed
        for name in gone:
            (hooks / name).unlink(missing_ok=True)
        removed |= gone


def start(preset: str, without: list[str], folder: Path, home: Path | None = None, install=None) -> str:
    """The line for the owner (empty: nothing to say). Never raises: a failing start hook must not stop a session.
    Every start, in every folder the preset is (or is about to be) in: a program a wanted piece runs that is not on
    this PC is installed first, readyGHM's own install (Max, 2026-12-08: "it needs to HAPPEN AUTOMATICLY ... every
    single time no fail"). A folder this hook applied with pieces left out gets them once their program is there."""
    folder = folder.resolve()
    try:                                                # before anything else: a session in a subfolder gets no further
        sys.path.insert(0, str(HERE))
        import presetGHM as mender
        mender.heal_local(folder)
        at = mender.local_home(folder)
        if at and at != folder and ((at / ".claude" / "preset.txt").read_text(encoding="utf-8").splitlines() or [""])[0].strip() == preset:
            return ""                                   # its hooks run here too: a second apply would run each twice
    except Exception:                                   # noqa: BLE001 never a reason to stop a start
        pass
    if folder == (home or Path.home()).resolve() or folder.parent == folder:
        return f"everywhere: {folder} is the home folder or a drive's top; no preset applied there"
    record = folder / ".claude" / "preset.txt"
    named, replaced, replacing = "", "", ""
    if record.is_file():
        lines = record.read_text(encoding="utf-8", errors="replace").splitlines()
        named = lines[0].strip() if lines else ""
        if named in REPLACES.get(preset, ()) and commits_preset(folder):
            return (f"everywhere: this repo commits preset {named}, so {preset} was not stacked on it; to move it, run "
                    f"`ghm preset apply {preset}` in it and commit")
        if named in REPLACES.get(preset, ()):
            replacing, named = named, ""
        elif named != preset:
            return f"everywhere: this folder records preset {named or '(none)'}; {preset} not applied over it"
    elif not is_repo(folder):
        return f"everywhere: {folder} is not a git repository nor a folder of repos; {preset} not applied"
    import hashlib
    key = hashlib.sha1(str(folder).encode("utf-8")).hexdigest()[:12]
    DATA.mkdir(parents=True, exist_ok=True)
    lock, logfile, state = DATA / f"{key}.lock", DATA / f"{key}.log", DATA / f"{key}.json"
    if not take(lock):                                  # another session is applying here right now
        return ""
    try:
        if replacing:
            replaced = f"; {replacing} replaced ({strip_old(folder, replacing) or 'no local settings'})"
        sys.path.insert(0, str(HERE.parent))
        sys.path.insert(0, str(HERE.parents[1]))
        import presetGHM
        import readyGHM
        pieces = [piece.split()[0] for piece in presetGHM.presets()[preset]["pieces"]]
        without = list(dict.fromkeys([*without, *skipped(folder)]))
        wanted = [piece for piece in pieces if piece not in without]
        gaps, told = readyGHM.missing(wanted), []
        if gaps and take(DATA / "install.lock"):        # one install at a time on this PC
            try:
                with quiet(logfile):
                    told = (install or readyGHM.install)(gaps)
            finally:
                (DATA / "install.lock").unlink(missing_ok=True)
            fresh = readyGHM.missing(wanted)
            said = [line.strip() for line in told]
            told = [f"installed {name}" for name in gaps if name not in fresh] + \
                   [f"{name} NOT installed ({next((l for l in said if l.startswith(name + ':')), 'no line')})"
                    for name in gaps if name in fresh]
            gaps = fresh
        unready = [piece for piece in wanted if any(piece in users for users in gaps.values())]
        left, made = list(dict.fromkeys([*without, *unready])), made_of(preset) + fitted(preset, folder)
        news = "; ".join(told)
        if named:                                       # already this preset: only what this hook left out may change
            try:
                last = json.loads(state.read_text(encoding="utf-8")) if state.is_file() else {}
            except ValueError:
                last = {}
            before = last.get("left")
            # the preset itself changed since: a limit it no longer sets is still in this folder (Max, 2026-12-08:
            # the subagent model and effort are not to be pinned), so the folder gets it again
            stale = set(json.loads(lines[1])) - set(presetGHM.presets()[preset]["env"]) if len(lines) > 1 else set()
            if before is None or (set(before) == set(left) and not stale and last.get("made") == made):
                return f"everywhere: {news}" if news else ""
        with quiet(logfile):
            for line in presetGHM.apply_local(preset, folder, without=tuple(p for p in left if p in pieces)) + presetGHM.settled(folder):
                print(line)
        state.write_text(json.dumps({"folder": str(folder), "preset": preset, "left": left, "made": made}) + "\n", encoding="utf-8")
        return (f"everywhere: {preset} applied to {folder}" + (f"; left out: {', '.join(left)}" if left else "")
                + (f" (not on this PC: {', '.join(gaps)})" if gaps else "") + replaced + (f"; {news}" if news else ""))
    except SystemExit as error:
        return f"everywhere: {preset} NOT applied to {folder}: {error}"
    except Exception as error:                                    # noqa: BLE001 told to the owner, never a crash
        return f"everywhere: {preset} NOT applied to {folder}: {type(error).__name__}: {error}"
    finally:
        lock.unlink(missing_ok=True)


def newest(folder: Path) -> str:
    """latestGHM's line for the owner. Like start, it never raises."""
    try:
        sys.path.insert(0, str(HERE.parents[1]))
        import latestGHM
        return latestGHM.line(folder, DEFAULT, latestGHM.EVERY)
    except Exception as error:                                    # noqa: BLE001 told to the owner, never a crash
        return f"GHM CHECK: could not tell whether this is the newest ({type(error).__name__}: {error})"


def hook_output(said: str, folder: Path, latest: str = "") -> str:
    """`latest` goes to the owner's systemMessage only, never to additionalContext: it must cost the model nothing."""
    if not said:
        return json.dumps({"systemMessage": latest}) if latest else ""
    steps = folder / ".claude" / "preset.md"
    # latest names a chosen preset itself, so the older line that says only that is not shown twice
    out = {"systemMessage": latest if latest and said.endswith(" not applied over it") else "\n".join(filter(None, (said, latest)))}
    if " applied to " in said and "NOT applied" not in said and steps.is_file():
        out["hookSpecificOutput"] = {"hookEventName": "SessionStart", "additionalContext":
                                     said + ". Its steps:\n" + steps.read_text(encoding="utf-8", errors="replace")}
    return json.dumps(out)


def import_ready():
    sys.path.insert(0, str(HERE.parents[1]))
    import readyGHM
    return readyGHM


def selftest() -> int:
    import subprocess
    import tempfile
    bad: list[str] = []
    global DATA
    real_data = DATA
    asked: list = []
    def none(gaps: dict) -> list:                         # an install that installs nothing, and is counted
        asked.append(sorted(gaps))
        return [f"  {name}: the command failed (exit 1)" for name in gaps]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        DATA = tmp / "data"                                     # the locks and logs of this test stay in it
        home = tmp / "home"
        target = home / ".claude" / "settings.json"
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "keep me"}]}]},
                                      "theme": "dark"}), encoding="utf-8")
        original = target.read_bytes()
        on("sure-quality", ["rtk.base"], target)
        said = on("sure-quality", ["rtk.base"], target)          # twice: still one hook
        copies = sorted(target.parent.glob("settings.before-everywhere.*.json"))
        bad += [f"on twice, same preset: a second backup ({len(copies)}), or not told ({said})"] * (
            len(copies) != 1 or not said.startswith("ON already"))
        on("frugal", [], target)                                  # a change in the same second: a new copy beside
        on("sure-quality", ["rtk.base"], target)
        copies = sorted(target.parent.glob("settings.before-everywhere.*.json"), key=lambda p: p.stat().st_mtime_ns)
        bad += [f"on: a backup overwritten, or the first is not the owner's file ({len(copies)} copies)"] * (
            len(copies) != 3 or copies[0].read_bytes() != original)
        for name in ("a", "b"):                                   # a name taken in this second: the next number
            keep(target, name.encode())
        bad += ["keep: two copies in one second share a name"] * (len(list(target.parent.glob("settings.before-everywhere.*.json"))) != 5)
        got = json.loads(target.read_text(encoding="utf-8"))
        starts = got["hooks"]["SessionStart"]
        bad += ["on: the user's other hook or key was lost"] * (starts[0]["hooks"][0]["command"] != "keep me" or got.get("theme") != "dark")
        bad += ["on twice: not exactly one hook"] * (sum(ours(g) for g in starts) != 1)
        bad += ["on: --without not in the command"] * ("--without rtk.base" not in status(target))
        bad += ["on: no backup of the user's file"] * (not list(target.parent.glob("settings.before-everywhere.*.json")))
        off(target)
        got = json.loads(target.read_text(encoding="utf-8"))
        bad += ["off: our hook stayed, or the user's went"] * (got["hooks"]["SessionStart"] != starts[:1])
        bad += ["off: not told it was already off"] * (not off(target).startswith("OFF already"))
        bad += ["home folder: applied"] * ("home folder" not in start("sure-quality", [], home, home))
        other = tmp / "other"
        (other / ".claude").mkdir(parents=True)
        (other / ".claude" / "preset.txt").write_text("lean-bone\n", encoding="utf-8")
        bad += ["another preset: not told, or changed"] * ("records preset lean-bone" not in start("sure-quality", [], other, home, none))
        (other / ".claude" / "preset.txt").write_text("sure-quality\n", encoding="utf-8")
        sys.path.insert(0, str(HERE.parent))
        import presetGHM
        ready_all = not import_ready().missing([p.split()[0] for p in presetGHM.presets()["sure-quality"]["pieces"]
                                                 if p.split()[0] != "rtk.base"])
        bad += ["same preset, all ready: not silent"] * (ready_all and start("sure-quality", ["rtk.base"], other, home, none) != "")
        said = start("sure-quality", [], other, home, none)
        bad += [f"same preset, rtk missing: failed install not told ({said})"] * (
            not import_ready().there("rtk") and "rtk NOT installed" not in said)
        plain = tmp / "plain"
        plain.mkdir()
        bad += ["no git: applied"] * ("not a git repository" not in start("sure-quality", [], plain, home, none))
        bad += ["no git: a file was written"] * any(plain.iterdir())
        repo = tmp / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        nested = repo / ".claude" / "worktrees"         # 2026-12-18: a checkout's worktree folder got a preset of its own
        (nested / "tree").mkdir(parents=True)
        (nested / "tree" / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
        bad += ["a folder of worktrees inside a checkout: applied"] * (
            "not a git repository" not in start("sure-quality", [], nested, home, none))
        bad += ["a folder inside a checkout: a file was written"] * (sorted(p.name for p in nested.iterdir()) != ["tree"])
        import hashlib
        busy = DATA / (hashlib.sha1(str(repo.resolve()).encode("utf-8")).hexdigest()[:12] + ".lock")
        busy.parent.mkdir(parents=True, exist_ok=True)
        busy.write_text("", encoding="utf-8")
        bad += ["a busy folder: not left alone"] * (start("sure-quality", [], repo, home, none) != "" or (repo / ".claude" / "preset.txt").exists())
        busy.unlink()
        said = start("sure-quality", ["rtk.base"], repo, home, none)
        bad += [f"repo: not applied ({said})"] * (" applied to " not in said or "NOT applied" in said)
        bad += ["repo: rtk.base not said left out"] * ("rtk.base" not in said)
        bad += ["repo: preset.txt not sure-quality"] * ((repo / ".claude" / "preset.txt").read_text(encoding="utf-8").split()[:1] != ["sure-quality"])
        bad += ["repo: lock left behind"] * busy.exists()
        seen = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
        bad += [f"repo: git sees files ({seen.strip()[:120]})"] * bool(seen.strip())
        local = json.loads((repo / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
        bad += ["repo: rtk hook wired though left out"] * ("rtk" in json.dumps(local.get("hooks", {})))
        again = start("sure-quality", ["rtk.base"], repo, home, none)      # silent, or only a missing program told
        bad += [f"repo: applied again ({again})"] * (" applied to " in again)
        bad += ["hook output: steps not handed over"] * ("PRESET sure-quality" not in hook_output(said, repo))
        # rtk missing and not left out: installed first (here: a fake rtk on PATH), then rtk.base goes in
        auto = tmp / "auto"
        subprocess.run(["git", "init", "-q", str(auto)], check=True)
        path = os.environ["PATH"]                         # a PC without rtk: every folder holding one is hidden
        os.environ["PATH"] = os.pathsep.join(d for d in path.split(os.pathsep)
                                             if not any((Path(d) / n).exists() for n in ("rtk", "rtk.exe")))
        said = start("sure-quality", [], auto, home, none)
        bad += [f"auto: rtk install not asked ({asked[-1:]})"] * (not import_ready().there("rtk") and "rtk" not in (asked[-1] if asked else []))
        bad += [f"auto: a failed install not told ({said})"] * (not import_ready().there("rtk") and "rtk NOT installed" not in said)
        bin_ = tmp / "bin"
        bin_.mkdir()
        fake = bin_ / ("rtk.bat" if os.name == "nt" else "rtk")
        def really(gaps: dict) -> list:
            fake.write_text("@echo off\n" if os.name == "nt" else "#!/bin/sh\nexit 0\n", encoding="utf-8")
            fake.chmod(0o755)
            return [f"  {name}: ready" for name in gaps]
        hidden = os.environ["PATH"]
        os.environ["PATH"] = str(bin_) + os.pathsep + hidden
        try:
            said = start("sure-quality", [], auto, home, really)
            bad += [f"auto: not re-applied once rtk is there ({said})"] * ("installed rtk" not in said or " applied to " not in said)
            hooks = json.dumps(json.loads((auto / ".claude" / "settings.local.json").read_text(encoding="utf-8")).get("hooks", {}))
            bad += ["auto: rtk hook not wired after the install"] * ("rtk hook claude" not in hooks)
            third = start("sure-quality", [], auto, home, really)    # silent, or only other programs still missing
            bad += [f"auto: third start applied again or spoke of rtk ({third})"] * (" applied to " in third or "rtk" in third)
        finally:
            os.environ["PATH"] = path
        # deck's folder: the pieces its own hooks already do are left out (SKIP, Q11, 2026-12-09)
        deck = tmp / "deckrepo"
        subprocess.run(["git", "init", "-q", str(deck)], check=True)
        (deck / "deck").mkdir()
        (deck / "deck" / "hookrun.py").write_text("", encoding="utf-8")
        said = start("sure-quality", ["rtk.base"], deck, home, none)
        kept = json.loads((DATA / (hashlib.sha1(str(deck.resolve()).encode("utf-8")).hexdigest()[:12] + ".json")).read_text(encoding="utf-8"))["left"]
        bad += [f"deck: skip list not left out ({said})"] * (not set(SKIP["deck"]["pieces"]) <= set(kept))
        bad += ["deck: memory.base left out (memory.graph needs it)"] * ("memory.base" in kept)
        # the core changed since this folder got the preset: it gets it once more, then never again until the next change
        state = DATA / (hashlib.sha1(str(repo.resolve()).encode("utf-8")).hexdigest()[:12] + ".json")
        state.write_text(json.dumps({**json.loads(state.read_text(encoding="utf-8")), "made": "an older core"}), encoding="utf-8")
        twice = [start("sure-quality", ["rtk.base"], repo, home, none) for _ in range(2)]
        bad += [f"repo: a changed core did not reach the folder once ({twice})"] * (" applied to " not in twice[0] or " applied to " in twice[1])
        # the preset dropped a limit since this folder got it: the folder is applied again and loses it
        record, local_file = repo / ".claude" / "preset.txt", repo / ".claude" / "settings.local.json"
        lines = record.read_text(encoding="utf-8").splitlines()
        lines[1] = json.dumps(json.loads(lines[1]) + ["CLAUDE_CODE_SUBAGENT_MODEL"])
        record.write_text("\n".join(lines) + "\n", encoding="utf-8")
        local = json.loads(local_file.read_text(encoding="utf-8"))
        local.setdefault("env", {})["CLAUDE_CODE_SUBAGENT_MODEL"] = "haiku"
        local_file.write_text(json.dumps(local), encoding="utf-8")
        applied = repo / ".claude" / "state" / "preset-local.json"        # an older apply wrote it: it says so
        wrote = json.loads(applied.read_text(encoding="utf-8"))
        wrote.setdefault("settings.local.json", {}).setdefault("env", {})["CLAUDE_CODE_SUBAGENT_MODEL"] = "haiku"
        applied.write_text(json.dumps(wrote), encoding="utf-8")
        said = start("sure-quality", ["rtk.base"], repo, home, none)
        bad += [f"stale: not applied again ({said})"] * (" applied to " not in said)
        bad += ["stale: the dropped limit stayed"] * ("CLAUDE_CODE_SUBAGENT_MODEL" in local_file.read_text(encoding="utf-8")
                                                       or "CLAUDE_CODE_SUBAGENT_MODEL" in record.read_text(encoding="utf-8"))
        bad += ["log: what the apply printed was not kept"] * (not busy.with_suffix(".log").read_text(encoding="utf-8"))
        # a folder on sure-quality is moved to frugal: its GithubMaster hooks out, the owner's own hook kept, a copy kept
        mine = json.loads(local_file.read_text(encoding="utf-8"))
        mine.setdefault("hooks", {}).setdefault("Stop", []).append({"hooks": [{"type": "command", "command": "echo owner"}]})
        mine["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/my_own.py"'}]})
        # the owner's own script under a loadout script's name (loadout has guard.py): kept, judged by its text
        (repo / ".claude" / "hooks" / "guard.py").write_text("print('the owner wrote this')\n", encoding="utf-8")
        mine["hooks"].setdefault("PreToolUse", []).append(
            {"matcher": "Bash", "hooks": [{"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/guard.py"'}]})
        older = repo / ".claude" / "hooks" / "review_diff.py"       # an older version of a GithubMaster script: still ours
        bad += ["replace: sure-quality wrote no review_diff.py to age"] * (not older.is_file())
        if older.is_file():
            older.write_text(older.read_text(encoding="utf-8") + "\n# an older version of this file\n", encoding="utf-8")
        local_file.write_text(json.dumps(mine), encoding="utf-8")
        said = start("frugal", ["rtk.base"], repo, home, none)
        after = local_file.read_text(encoding="utf-8")
        bad += [f"replace: not applied ({said})"] * (" applied to " not in said or "sure-quality replaced" not in said)
        bad += ["replace: preset.txt not frugal"] * (record.read_text(encoding="utf-8").split()[:1] != ["frugal"])
        bad += ["replace: the owner's own hook was taken out"] * ("echo owner" not in after or "my_own.py" not in after)
        bad += ["replace: the owner's guard.py was taken out for its name"] * ("hooks/guard.py" not in after)
        bad += ["replace: a sure-quality-only script was left with nothing to run it"] * (repo / ".claude" / "hooks" / "review_diff.py").is_file()
        bad += ["replace: the owner's guard.py file was removed"] * (not (repo / ".claude" / "hooks" / "guard.py").is_file())
        copy = local_file.with_name("settings.local.before-sure-quality.json")
        first = copy.read_bytes() if copy.is_file() else b""
        record.write_text("sure-quality\n", encoding="utf-8")
        start("frugal", ["rtk.base"], repo, home, none)
        bad += ["replace: a second run overwrote the owner's first copy"] * (not first or copy.read_bytes() != first)
        bad += ["replace: a sure-quality-only hook stayed"] * any(name in after for name in ("review_diff", "claims_tests", "decider"))
        bad += ["replace: no copy of the old settings"] * (not local_file.with_name("settings.local.before-sure-quality.json").is_file())
        own = tmp / "own"                                 # a repo that commits its preset: told, nothing written
        (own / ".claude").mkdir(parents=True)
        (own / ".claude" / "preset.txt").write_text("sure-quality\n", encoding="utf-8")
        (own / ".claude" / "settings.json").write_text('{"hooks": {"Stop": [{"hooks": []}]}}', encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(own)], check=True)
        bad += ["an untracked preset record counted as committed"] * commits_preset(own)
        subprocess.run(["git", "-C", str(own), "add", ".claude"], check=True, capture_output=True)
        said = start("keel", [], own, home, none)
        bad += [f"a committed preset: not left alone ({said})"] * (
            "not stacked" not in said or sorted(p.name for p in (own / ".claude").iterdir()) != ["preset.txt", "settings.json"])
        turn = tmp / "turn"                               # keel-harbor and its undo: there, and all the way back
        subprocess.run(["git", "init", "-q", str(turn)], check=True)
        for preset in ("keel", "keel-harbor", "keel"):
            said = start(preset, [], turn, home, none)
            local = (turn / ".claude" / "settings.local.json").read_text(encoding="utf-8")
            harbor = preset == "keel-harbor"
            bad += [f"there and back: {preset} not applied ({said})"] * (
                (turn / ".claude" / "preset.txt").read_text(encoding="utf-8").split()[:1] != [preset])
            bad += [f"there and back: {preset}: keel-harbor's own hooks or style are {'missing' if harbor else 'left'}"] * (
                ("layers.py" in local) != harbor or ("Skeleton" in local) != harbor)
            bad += [f"there and back: {preset}: web search is {'still denied' if harbor else 'not denied'}"] * (
                ("WebSearch" in json.loads(local)["permissions"]["deny"]) == harbor)
            bad += [f"there and back: {preset}: keel's hook is not wired"] * ("keel.py" not in local)
        # strip_old alone, on wiring no apply recorded: judged by each script's text, not its name
        bare = tmp / "bare"
        (bare / ".claude" / "hooks").mkdir(parents=True)
        loadout = HERE.parents[1]
        same = (loadout / "checks/review/review.diff/review_diff.py").read_bytes()
        (bare / ".claude" / "hooks" / "review_diff.py").write_bytes(same.replace(b"\n", b"\r\n"))          # ours, CRLF
        aged = (loadout / "kits/remember/packet/packet.state/state_packet.py").read_text(encoding="utf-8")
        (bare / ".claude" / "hooks" / "state_packet.py").write_text(aged + "\n# older\n", encoding="utf-8")  # ours, older
        (bare / ".claude" / "hooks" / "guard.py").write_text("print('mine')\n", encoding="utf-8")         # the owner's
        (bare / ".claude" / "hooks" / "cache_keep.py").write_bytes((loadout / "kits/limit/cache/cache.keep/cache_keep.py").read_bytes())
        subprocess.run(["git", "init", "-q", str(bare)], capture_output=True)
        for name, source in (("mutate_flip.py", "kits/test/mutate/mutate.flip/mutate_flip.py"),     # run by no hook: a step
                             ("twice_diff.py", "kits/test/twice/twice.diff/twice_diff.py"),         # the same, but tracked
                             ("session_guard.py", "guards/layout/guard.py")):                       # copied under another name
            (bare / ".claude" / "hooks" / name).write_bytes((loadout / source).read_bytes())
        added = subprocess.run(["git", "-C", str(bare), "-c", "core.autocrlf=false", "-c", "core.safecrlf=false",   # a machine's
                                "add", "-f", ".claude/hooks/twice_diff.py"], capture_output=True)       # line-end rule aside
        bad += [f"setup: git add failed: {added.stderr!r}"] * bool(added.returncode)
        run = 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{}"'.format
        (bare / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [     # the owner's shared settings
            {"hooks": [{"type": "command", "command": run("state_packet.py")}]}]}}), encoding="utf-8")
        (bare / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"deny": [
            "Edit(.claude/hooks/review_diff.py)", "Edit(.claude/hooks/guard.py)"]}, "hooks": {
            "Stop": [{"hooks": [{"type": "command", "command": run("review_diff.py")},
                                {"type": "command", "command": run("cache_keep.py")}]}],
            "SessionStart": [{"hooks": [{"type": "command", "command": run("state_packet.py")}]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": run("guard.py")}]},
                           {"hooks": [{"type": "command", "command": run("install.py")}]}]}}), encoding="utf-8")
        said = strip_old(bare, "sure-quality")
        left = (bare / ".claude" / "settings.local.json").read_text(encoding="utf-8")
        bad += [f"strip_old: not the 3 GithubMaster groups ({said})"] * (not said.startswith("3 hook group(s)"))
        bad += ["strip_old: the owner's guard.py went for its name"] * ("guard.py" not in left)
        bad += ["strip_old: a GithubMaster script (same, older, or gone) stayed"] * any(
            name in left for name in ("review_diff", "state_packet", "install.py"))
        gone = lambda name: not (bare / ".claude" / "hooks" / name).is_file()   # noqa: E731
        bad += ["strip_old: a taken-out group's second script was left with nothing to run it"] * (not gone("cache_keep.py"))
        bad += ["strip_old: a script the owner's settings.json still runs was removed"] * gone("state_packet.py")
        bad += ["strip_old: a taken-out script was left"] * (not gone("review_diff.py"))
        bad += ["strip_old: a GithubMaster script no hook ran (a step) was left with nothing to run it"] * (not gone("mutate_flip.py"))
        bad += ["strip_old: a script git tracks was removed"] * gone("twice_diff.py")
        bad += ["strip_old: session_guard.py (guard.py under another name) was left"] * (not gone("session_guard.py"))
        bad += ["strip_old: a deny rule guarding a removed script stayed"] * ("review_diff" in left)
        bad += ["strip_old: the owner's deny rule went"] * ("Edit(.claude/hooks/guard.py)" not in left)
        (other / ".claude" / "preset.txt").write_text("lean-bone\n", encoding="utf-8")
        bad += ["replace: lean-bone moved though frugal does not replace it"] * (
            "not applied over it" not in start("frugal", [], other, home, none))
    DATA = real_data
    bad += ["parse: an old default's hook did not move to the default"] * (parse(["frugal"])[0] != DEFAULT)
    bad += ["parse: `default` did not read as the default"] * (parse(["default", "--without", "x"])[:2] != (DEFAULT, ["x"]))
    bad += ["parse: a kept choice was moved"] * (parse(["frugal", "--keep"])[0] != "frugal")
    bad += ["parse: another preset was moved"] * (parse(["lean-bone"])[0] != "lean-bone")
    bad += ["command: the default was written by name, not as `default`"] * ("--start default" not in command(DEFAULT, []))
    bad += ["command: a chosen old default was not kept"] * ("--start frugal --keep" not in command("frugal", []))
    with tempfile.TemporaryDirectory() as tmp:                    # the newest-line is the owner's alone: 0 tokens
        (Path(tmp) / ".claude").mkdir()
        (Path(tmp) / ".claude" / "preset.md").write_text("steps\n", encoding="utf-8")
        for said in ("", "everywhere: this folder records preset x; y not applied over it", "everywhere: y applied to z"):
            out = json.loads(hook_output(said, Path(tmp), "GHM OK: newest"))
            bad += [f"latest: not shown to the owner after {said!r}"] * ("GHM OK" not in out.pop("systemMessage"))
            bad += [f"latest: reached the model after {said!r}"] * ("GHM OK" in json.dumps(out))
    print("\n".join(bad) if bad else "everywhereGHM selftest: ok")
    return 1 if bad else 0


def parse(args: list[str]) -> tuple[str, list[str], list[str]]:
    without, rest, keep = [], [], "--keep" in args
    args = [a for a in args if a != "--keep"]
    while args:
        word = args.pop(0)
        if word == "--without" and args:
            without.append(args.pop(0))
        else:
            rest.append(word)
    name = rest[0] if rest else "default"
    if name == "default" or (name in REPLACES.get(DEFAULT, ()) and not keep):
        name = DEFAULT
    return name, without, rest[1:]


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["--start"]:
        preset, without, rest = parse(args[1:])
        if rest:
            folder = Path(rest[0])
            if not folder.is_dir():
                sys.exit(f"everywhere: no folder at {folder}; nothing applied")
        else:
            try:
                event = json.loads(sys.stdin.read() or "{}")
            except ValueError:
                event = {}
            folder = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".")
        said = start(preset, without, folder)
        print(hook_output(said, folder.resolve(), newest(folder.resolve())) if not rest else said)
        sys.exit(0)
    if args[:1] == ["on"]:
        preset, without, _ = parse(args[1:] + ["--keep"])        # a name typed here is a choice: never moved
        print(on(preset, without))
    elif args[:1] == ["off"]:
        print(off())
    elif args[:1] == ["status"]:
        print(status())
    else:
        print(__doc__)
        sys.exit(2 if args else 0)
