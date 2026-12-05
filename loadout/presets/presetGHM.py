"""Whole workflow presets: one command gives a workspace a complete way of working, or changes nothing.

    python <GithubMaster>/loadout/presets/presetGHM.py list
    python <GithubMaster>/loadout/presets/presetGHM.py show  <preset>
    python <GithubMaster>/loadout/presets/presetGHM.py apply <preset> <repo> [--install-tools]
    python <GithubMaster>/loadout/presets/presetGHM.py apply <preset> <repo> --local    # nothing git would see changes
    python <GithubMaster>/loadout/presets/presetGHM.py restore <repo>      a fresh clone gets its recorded preset's limits back
    python <GithubMaster>/loadout/presets/presetGHM.py live <repo>         what one real session there runs under (haiku, ~$0.003)
    python <GithubMaster>/loadout/presets/presetGHM.py --selftest

A stack is a list of pieces you may add to. A preset is not: it is one file (<preset>.json beside this
one) that fixes the pieces, the limits (environment variables for Claude Code) and the steps a session
follows, chosen together and measured together. `apply` first finds every piece the preset names; if
one is missing or two folders carry the name, it stops and nothing is changed. Then it runs each piece's
installer in order, writes the steps to .claude/preset.md (fractal.base shows them at session start,
at most 1,200 bytes), and sets the limits under `env` in .claude/settings.local.json, removing the limits
the previous preset set. A workspace has one preset at a time: .claude/preset.txt names it.
Before the first piece, the programs the pieces run are looked for (loadout/readyGHM.py): one that is missing
is shown in a banner, and --install-tools installs it first. The workspace gets readyGHM's SessionStart hook,
which shows that banner at every session start until all is ready.

What else a preset needs from outside the repo, beyond readyGHM's programs, is named under `outside` with
how to do it: a plugin switched on in Max's own settings (`plugin:`), or a step no file can hold (`hand:`,
such as typing a user-only skill). `show` and `apply` check each plugin on this PC and print `ok`, or
`MISSING` with the how, and print every `hand:` step as BY HAND.

`apply` refuses, with nothing changed, a folder that is no git repository (half the pieces need its git folder) and
a preset whose piece needs another piece that comes later in it or not at all (applyGHM.needed reads the refusal).

`live` is the check of a claim about a setting: one headless haiku turn in the workspace, and what the CLI itself
says it runs under: the output style, compaction on or off, its window and the size it compacts at (and which
settings source chose it), the tools and MCP servers it loaded, the hooks that started and the first request's
prefix in tokens. A workspace with cache.handoff whose compaction comes before the handoff's size is a clash.

Applying a second preset replaces the steps and the limits. It does not remove the first one's pieces
(no piece has an uninstaller); the doctor still sees them.
"""

import os
import shutil
import subprocess
import json
import re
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
             "cache.handoff", "guide.whyline", "tests.near", "deep.check",
             # 2026-12-02: lean-talk, the one preset holding it, went to the archive; a prompt asking how still
             # gets numbered steps, and what only the person can do goes under YOUR TURN
             "caveman.steps",
             # 2026-12-03, Max: "make sure literally all our work is saved"; asked where: "Yes use the whole githubmaster"
             "unsaved.push"]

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


def outside(preset: dict, repo: Path | None = None, home: Path | None = None) -> list[str]:
    """Check on this PC what the preset needs from outside the repo, programs aside (readyGHM checks those):
    `plugin:<name@marketplace>` switched on (the repo's own switch wins over Max's settings), `hand:` told."""
    switches, said = {}, []
    for settings in [(home or Path.home()) / ".claude" / "settings.json"] + (
            [repo / ".claude" / "settings.json", repo / ".claude" / "settings.local.json"] if repo else []):
        if settings.is_file():
            try:
                switches.update(json.loads(settings.read_text(encoding="utf-8-sig")).get("enabledPlugins", {}))
            except ValueError:          # one malformed file must not abort the apply: its switches are unknown
                said.append(f"outside    {settings} is not valid JSON, plugin switches unknown")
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
    if not repo.is_dir():
        raise SystemExit(f"{repo} is not a folder")
    if subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-dir"], capture_output=True).returncode:
        raise SystemExit(f"nothing was changed: {repo} is not a git repository, and pieces keep their state in its git "
                         "folder (git init it first, or use `apply ... --local` from a folder of repos)")
    found, missing = [], []
    for piece in preset["pieces"]:
        try:
            found.append((settings_merge.find_piece(piece.split()[0], root), piece.split()[1:]))
        except LookupError as why:
            missing.append(str(why))
    import applyGHM                                          # needed(): what a piece refuses to go without
    for at, (folder, _) in enumerate(found):
        before = [earlier.name for earlier, _ in found[:at]]
        missing += [f"{folder.name} needs {need} installed first, and the preset does not name it before"
                    for need in applyGHM.needed(folder.relative_to(root).as_posix()) if root == G
                    and not any(name.startswith(need) for name in before)]
    if missing:
        raise SystemExit("nothing was changed:\n  " + "\n  ".join(missing))
    said = []
    for folder, options in found:
        # each installer is run as its own program, as applyGHM.py runs it: some have no install() to call
        if subprocess.run([sys.executable, "-B", str(folder / "install.py"), str(repo), *options]).returncode:
            raise SystemExit(f"STOPPED at {folder.relative_to(root).as_posix()}: fix what it says and apply again; nothing is installed twice.")
        said.append(f"installed  {folder.relative_to(root).as_posix()}")
    sys.path.insert(0, str(G))
    import readyGHM as ready
    ready.apply.settings_merge.start_hook(repo, ready.G / "readyGHM.py")
    return said + limits(name, repo, preset) + outside(preset, repo)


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
    settings_merge.save(local, settings)                    # whole beside it, then swapped in
    if (repo / ".git").exists():        # this clone's own file: git must not offer it for a commit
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


def hook_key(command: str) -> str:
    """A hook command with each script path cut to its file name: the same script by two paths is one hook. Claude
    Code runs identical command strings once but the same script by two paths twice (2026-11-27, GithubMaster: RTK's
    line and the map printed twice at every start, from .claude/hooks copies beside the kit paths)."""
    return " ".join(re.sub(r'^"?.*[/\\]([^/\\"]+)"?$', r"\1", word) for word in command.split())


def run_by_repo(repo: Path, event: str) -> set:
    """The hook keys the repo's own tracked .claude/settings.json runs at this event."""
    try:
        own = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return set()
    return {hook_key(h.get("command", "")) for g in own.get("hooks", {}).get(event, []) for h in g.get("hooks", [])}


def unshared(groups: list, have: set) -> list:
    """The hook groups less every command the repo already runs (by hook_key); a group left empty goes."""
    out = []
    for g in groups:
        kept = [h for h in g.get("hooks", []) if hook_key(h.get("command", "")) not in have]
        if kept:
            out.append({**g, "hooks": kept})
    return out


def compacts_at(window: int, pct: int | None = None) -> int:
    """The size a window compacts at, the CLI's own rule (the same one doctorGHM.py uses): the window less 20,000, then
    13,000 under that, or that times CLAUDE_AUTOCOMPACT_PCT_OVERRIDE where it is lower. Read off the CLI's
    autocompact_state event 2026-11-28 (2.1.332): 100,000 -> 67,000; 300,000 -> 267,000, at 92% 257,600, at 70% 196,000."""
    whole = window - 20000
    return whole - 13000 if pct is None else min(whole - 13000, whole * pct // 100)


def handoff_first(preset: dict) -> str:
    """'' or why a preset with cache.handoff would compact before the handoff speaks. The handoff holds the stop at
    GHM_HANDOFF_SIZE (290,000 by default) or 40,000 under where the window compacts, whichever is lower
    (idle_handoff.limit()); so only a window too small to leave it room is a clash. A preset that sets no window or
    turns compaction off is not judged here; `live` judges the workspace as it really is."""
    names = [piece.split()[0] for piece in preset.get("pieces", [])]
    window, on = preset.get("settings", {}).get("autoCompactWindow"), preset.get("settings", {}).get("autoCompactEnabled", True)
    if "cache.handoff" not in names or not window or on is False:
        return ""
    env = preset.get("env", {})
    pct = str(env.get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", ""))
    at = compacts_at(int(window), int(pct) if pct.isdigit() else None)
    size = min(int(env.get("GHM_HANDOFF_SIZE", 290000)), at - 40000)
    return "" if size > 0 else f"window {window} compacts at {at:,}: no room for the handoff 40,000 under it, compaction comes first"


def read_live(lines: list[str]) -> dict:
    """What a stream-json session says it ran under, from its own events (system/init, autocompact_state,
    hook_started, the first assistant message's usage)."""
    seen = {"hooks": []}
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = (event.get("type"), event.get("subtype"))
        if kind == ("system", "init"):
            seen.update(output_style=event.get("output_style"), tools=len(event.get("tools", [])), cli=event.get("claude_code_version"),
                        mcp=[f"{s.get('name')}:{s.get('status')}" for s in event.get("mcp_servers", [])], model=event.get("model"))
        elif event.get("type") == "autocompact_state":
            seen["compaction"] = event.get("value") or {}
        elif kind == ("system", "hook_started"):
            seen["hooks"].append(event.get("hook_event") or event.get("hook_name"))
        elif event.get("type") == "assistant" and "prefix" not in seen:
            use = event.get("message", {}).get("usage", {})
            seen["prefix"] = sum(use.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        elif event.get("type") == "result":
            seen["cost"] = event.get("total_cost_usd")
    return seen


def live(repo: Path, model: str = "haiku", run=None) -> tuple[int, list[str]]:
    """One headless turn in `repo` and the rows of what it ran under; exit 1 on a clash (cache.handoff's size at or
    over the threshold the CLI really uses). `run` stands in for the CLI in the selftest."""
    repo = Path(repo).resolve()
    command = ["claude", "-p", "--model", model, "--output-format", "stream-json", "--verbose", "--include-hook-events",
               "--max-turns", "1", "Reply with the word OK and nothing else."]
    out = (run or (lambda: subprocess.run(command, cwd=repo, capture_output=True, text=True, timeout=300,
                                          stdin=subprocess.DEVNULL).stdout))()
    seen = read_live(out.splitlines())
    if "output_style" not in seen:
        return 1, [f"live       no session started in {repo}: nothing to read"]
    state = seen.get("compaction", {})
    rows = [f"cli        {seen.get('cli')} {seen.get('model')}",
            f"style      {seen.get('output_style')}",
            f"compaction enabled {state.get('enabled')}, effective window {state.get('effective_window')}, threshold "
            + (f"{state['threshold']:,}" if isinstance(state.get("threshold"), int) else str(state.get("threshold")))
            + f", source {state.get('source')}",
            f"tools      {seen.get('tools')}",
            f"mcp        {', '.join(seen.get('mcp') or []) or 'none'}",
            f"hooks      {', '.join(sorted(set(filter(None, seen['hooks'])))) or 'none started'}",
            f"prefix     {seen.get('prefix', 0):,} tokens in the first request (cost ${seen.get('cost') or 0:.4f})"]
    files = {}
    for name in ("settings.json", "settings.local.json"):
        path = repo / ".claude" / name
        files[name] = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    # A settings file holding one value the CLI refuses is dropped whole: seen live 2026-11-28 (2.1.332),
    # skillListingBudgetFraction 0 took outputStyle, the window and every env limit of that file with it. A text-mode -p
    # warns on stderr ("These settings did not load"); stream-json says nothing at all (seen the same day), so the
    # drop is read from what the file set and the session did not get: its outputStyle, or its autoCompactWindow.
    window = {name: held.get("autoCompactWindow") for name, held in files.items() if held.get("autoCompactWindow")}
    if window and state.get("source") == "model-default":
        name = next(iter(window))
        return 1, rows + [f"IGNORED    {name} sets autoCompactWindow {window[name]} and the session took the model's default: "
                          "the CLI dropped that whole file (a value it refuses, such as skillListingBudgetFraction 0)"]
    for name, held in files.items():
        style = held.get("outputStyle")
        if style and style != seen.get("output_style") and not (name == "settings.json" and files["settings.local.json"].get("outputStyle")):
            return 1, rows + [f"IGNORED    {name} sets outputStyle {style} and the session runs {seen.get('output_style')}: "
                              "the CLI dropped that whole file (a value it refuses, such as skillListingBudgetFraction 0)"]
    handoff = (repo / ".claude" / "hooks" / "idle_handoff.py").is_file()
    if handoff and state.get("enabled") and isinstance(state.get("threshold"), int):
        # the size the installed hook itself holds the stop at (its limit(): SIZE, or 40,000 under the window it reads),
        # asked of the hook with the env the settings give it, against the threshold the CLI really uses
        env = {**files["settings.json"].get("env", {}), **files["settings.local.json"].get("env", {})}
        ask = subprocess.run([sys.executable, "-S", "-B", "-c", "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
                              "import idle_handoff; print(idle_handoff.limit(Path(sys.argv[2])))", str(repo / ".claude" / "hooks"), str(repo)],
                             capture_output=True, text=True, env={**os.environ, **{k: str(v) for k, v in env.items()}})
        size = int(ask.stdout.strip()) if ask.stdout.strip().isdigit() else int(env.get("GHM_HANDOFF_SIZE", 290000))
        if state["threshold"] <= size:
            return 1, rows + [f"CLASH      compaction at {state['threshold']:,} comes before cache.handoff's {size:,}"]
        rows.append(f"handoff    at {size:,}, before compaction at {state['threshold']:,}")
    return 0, rows


def apply_local(name: str, repo: Path, root: Path = G) -> list[str]:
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
        with open(repo / ".git" / "info" / "exclude", "a", encoding="utf-8") as exclude:
            exclude.write("*\n")
        common = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    if common.returncode:
        raise SystemExit(f"{repo} is not a git repository, nor a folder of repos: nothing was changed")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        stage = Path(tmp) / "stage"
        subprocess.run(["git", "init", "-q", str(stage)], check=True)
        said = [line for line in apply(name, stage, root) if not line.startswith("outside")]
        local = repo / ".claude" / "settings.local.json"
        mine = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
        from doctorGHM import hook_keys, prune                      # one key for a hook: event, matcher, script by name
        shared = repo / ".claude" / "settings.json"          # the repo's own, committed: its hooks already run
        committed = hook_keys(json.loads(shared.read_text(encoding="utf-8-sig"))) if shared.is_file() else set()
        for source in ("settings.json", "settings.local.json"):
            for key, value in json.loads((stage / ".claude" / source).read_text(encoding="utf-8")).items():
                if key == "hooks":                           # a script settings.json already runs is not wired again:
                    for event, groups in value.items():      # by another path both copies run (22-mine.md, tested)
                        have = mine.setdefault(key, {}).setdefault(event, [])
                        for group in groups:
                            group = {**group, "hooks": [h for h in group.get("hooks", [])
                                                        if not hook_keys({"hooks": {event: [{**group, "hooks": [h]}]}}) & committed]}
                            if group["hooks"] and group not in have:
                                have.append(group)
                    mine[key] = {event: groups for event, groups in mine[key].items() if groups}
                elif key == "permissions":                   # lists by kind: add what is not there yet
                    for part, items in value.items():
                        have = mine.setdefault(key, {}).setdefault(part, [])
                        have.extend(item for item in items if item not in have)
                elif key == "env":
                    mine["env"] = {**value, **mine.get("env", {})}
                elif key != "$schema":
                    mine.setdefault(key, value)
        mine, _ = prune(mine, committed)                     # and a twin an older apply left here: it runs twice too
        carried = [".claude/settings.local.json"]
        for item in sorted(p for p in (stage / ".claude").rglob("*") if p.is_file() and not p.name.startswith("settings")):
            target = repo / item.relative_to(stage)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(item, target)
            carried.append(item.relative_to(stage).as_posix())
        # Carrying only adds. A hook file one piece ships and a later piece of the preset takes out (graphify.nomcp takes
        # graph_serve.py) is not in the stage, but an earlier apply's copy stayed in the repo with nothing running it
        # (doctor "not run", 2026-11-28). It goes when it is still GithubMaster's copy byte for byte and git does not track it.
        for piece in presets()[name]["pieces"]:
            for source in sorted(settings_merge.find_piece(piece.split()[0], root).glob("*.py")):
                old = repo / ".claude" / "hooks" / source.name
                if source.name == "install.py" or (stage / ".claude" / "hooks" / source.name).exists() or not old.is_file():
                    continue
                if old.read_bytes() == source.read_bytes() and subprocess.run(
                        ["git", "-C", str(repo), "ls-files", "--error-unmatch", old.relative_to(repo).as_posix()],
                        capture_output=True).returncode:
                    old.unlink()
                    said.append(f"removed    .claude/hooks/{source.name}: a piece of {name} takes it out, an earlier apply left it")
        left = sorted({p.relative_to(stage).parts[0] + ("/" if p.is_dir() else "") for p in stage.iterdir()
                       if p.name not in (".claude", ".git")})
        for event in list(mine.get("hooks", {})):       # a copy an earlier apply carried, that the repo's own runs
            mine["hooks"][event] = unshared(mine["hooks"][event], run_by_repo(repo, event))
            if not mine["hooks"][event]:
                del mine["hooks"][event]
        text = json.dumps(mine, indent=2) + "\n"
        if stage.as_posix() in text or str(stage) in text:
            raise SystemExit("STOPPED: a piece wrote the stage's own path into its settings; nothing was carried over")
        local.parent.mkdir(exist_ok=True)
        local.write_text(text, encoding="utf-8")
    exclude = Path(common.stdout.strip() if Path(common.stdout.strip()).is_absolute() else repo / common.stdout.strip()) / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    have = exclude.read_text(encoding="utf-8").splitlines() if exclude.is_file() else []
    wanted = [f"/{path}" for path in carried] + ["/graphify-out/", "/scratch/"]     # and where the pieces write as they run
    exclude.write_text("\n".join(have + [line for line in wanted if line not in have]) + "\n", encoding="utf-8")
    return said + [f"local      {len(carried)} files carried, all ignored by this clone (.git/info/exclude); no tracked file touched"] \
        + [f"left out   {path} (a local apply writes nothing git would see)" for path in left] + outside(presets()[name], repo)


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    own = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": 'python -S -B "$D/loadout/kits/x/x.base/x.py"'}]}]}}
    twice = [{"hooks": [{"type": "command", "command": 'python -S -B "$D/.claude/hooks/x.py"'},
                        {"type": "command", "command": "python y.py"}]}, {"hooks": [{"type": "command", "command": "a/x.py"}]}]
    (tmp / "own" / ".claude").mkdir(parents=True)
    (tmp / "own" / ".claude" / "settings.json").write_text(json.dumps(own), encoding="utf-8")
    left = unshared(twice, run_by_repo(tmp / "own", "Stop"))
    bad += ["a hook the repo runs by another path was carried again"] * (left != [{"hooks": [twice[0]["hooks"][1]]}, twice[1]])
    root, repo = tmp / "loadout", tmp / "repo"
    repo.mkdir()
    bare = tmp / "not-git"
    bare.mkdir()
    for kind, family, piece in [("kits", "a", "a.base"), ("guards", "b", "b.base"), ("kits", "twin", "c.base"), ("guards", "twin", "c.base")]:
        folder = root / kind / family / piece
        folder.mkdir(parents=True)
        (folder / "install.py").write_text(
            f"import sys\nfrom pathlib import Path\n(Path(sys.argv[1]) / 'got-{kind}-{piece}').write_text('x')\n", encoding="utf-8")
    real = presets()
    globals()["presets"] = lambda: {"one": {"pieces": ["a.base", "b.base+opt"], "env": {"X": "1", "Y": "2"}, "workflow": ["ONE"],
                                            "settings": {"promptCacheTtl": "1h", "model": "theirs"}},
                                    "two": {"pieces": ["a.base"], "env": {"Y": "9", "Z": "3"}, "workflow": ["TWO"]},
                                    "gap": {"pieces": ["a.base", "nope.base"], "env": {"Q": "1"}, "workflow": ["GAP"]},
                                    "dup": {"pieces": ["c.base"], "env": {}, "workflow": ["DUP"]}}
    try:
        apply("one", bare, root)
        bad.append("a folder that is no git repository was given the preset")
    except SystemExit:
        bad += ["a refused non-git folder was changed"] * any(bare.iterdir())
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.local.json").write_text('{"permissions": {"deny": ["x"]}, "env": {"X": "mine"}, "model": "mine"}', encoding="utf-8")
    apply("one", repo, root)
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
    kept = tmp / "kept"                                   # a repo whose own files must not change
    kept.mkdir()
    subprocess.run(["git", "init", "-q", str(kept)], check=True)
    (kept / "tracked.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "-C", str(kept), "add", "tracked.txt"], check=True)
    apply_local("one", kept, root)
    apply_local("one", kept, root)
    seen = subprocess.run(["git", "-C", str(kept), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    bad += ["a local apply left something git sees: " + seen] * (seen != "A  tracked.txt")
    bad += ["a local apply wrote the repo's own settings.json"] * (kept / ".claude" / "settings.json").exists()
    carried = json.loads((kept / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
    bad += ["a local apply did not carry the limits and the hooks"] * (carried.get("env", {}).get("Y") != "2" or not carried.get("hooks"))
    bad += ["a local apply run twice wired a hook twice"] * any(
        len(groups) != len({json.dumps(group, sort_keys=True) for group in groups}) for groups in carried.get("hooks", {}).values())
    bad += ["a piece's own file was carried into the repo"] * (kept / "got-kits-a.base").exists()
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
    shared = tmp / "shared"                              # a repo whose committed settings.json already runs readyGHM
    (shared / ".claude").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(shared)], check=True)
    (shared / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command",
        "command": 'python -B "$CLAUDE_PROJECT_DIR/loadout/readyGHM.py" --start "$CLAUDE_PROJECT_DIR"'}]}]}}), encoding="utf-8")
    apply_local("one", shared, root)
    wired = json.dumps(json.loads((shared / ".claude" / "settings.local.json").read_text(encoding="utf-8")).get("hooks", {}))
    bad += ["a local apply wired again, by another path, a script the repo's settings.json already runs"] * ("readyGHM.py" in wired)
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
        outer != "" or inner != "A  tracked.txt" or not json.loads((tmp / ".claude" / "settings.local.json").read_text(
            encoding="utf-8")).get("hooks"))
    home = tmp / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "settings.json").write_text('{"enabledPlugins": {"on@m": true, "off@m": true}}', encoding="utf-8")
    (repo / ".claude" / "settings.json").write_text('{"enabledPlugins": {"off@m": false}}', encoding="utf-8")
    checked = outside({"outside": [{"needs": "plugin:on@m", "how": "-"}, {"needs": "plugin:off@m", "how": "turn it on"},
                                   {"needs": "hand:type a skill", "how": "/x"}]}, repo, home)
    bad += ["`outside` judged a plugin or a step by hand wrongly: " + "; ".join(checked)] * (
        [line.split()[1] for line in checked] != ["ok", "MISSING", "BY"] or not checked[1].endswith("turn it on"))
    bad += ["compacts_at() is not the threshold seen live"] * ([compacts_at(100000), compacts_at(300000), compacts_at(300000, 92), compacts_at(300000, 70)]
                                                               != [67000, 267000, 257600, 196000])
    clash = {"pieces": ["cache.handoff"], "settings": {"autoCompactWindow": 60000}, "env": {}}   # compacts at 27,000
    bad += ["a window of 60000 with cache.handoff was not called a clash"] * (not handoff_first(clash))
    bad += ["a window of 300000 with cache.handoff was called a clash (the handoff moves to 217,600)"] * bool(
        handoff_first({**clash, "settings": {"autoCompactWindow": 300000}}))
    stream = "\n".join(json.dumps(e) for e in [
        {"type": "system", "subtype": "hook_started", "hook_event": "SessionStart"},
        {"type": "system", "subtype": "init", "output_style": "Concise", "tools": ["Read"] * 16, "mcp_servers": [], "claude_code_version": "2"},
        {"type": "autocompact_state", "value": {"enabled": True, "effective_window": 280000, "threshold": 257600, "source": "settings"}},
        {"type": "assistant", "message": {"usage": {"input_tokens": 2, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 900}}},
        {"type": "result", "total_cost_usd": 0.002}])
    (repo / ".claude" / "hooks").mkdir(exist_ok=True)
    (repo / ".claude" / "hooks" / "idle_handoff.py").write_text("def limit(repo):\n    return 270000\n", encoding="utf-8")
    code, rows = live(repo, run=lambda: stream)
    bad += ["live did not read the session, or missed the clash: " + "; ".join(rows)] * (
        code != 1 or not any("257,600" in row and "source settings" in row for row in rows)
        or not any(row.startswith("prefix") and "1,002" in row for row in rows) or not any("SessionStart" in row for row in rows))
    code, rows = live(repo, run=lambda: stream.replace("257600", "349600"))
    bad += ["live called a threshold above the handoff's size a clash"] * (code != 0)
    (repo / ".claude" / "settings.json").write_text('{"outputStyle": "Explanatory"}', encoding="utf-8")
    code, rows = live(repo, run=lambda: stream.replace("257600", "349600"))
    bad += ["live did not say a settings file the CLI dropped"] * (code != 1 or not rows[-1].startswith("IGNORED"))
    (repo / ".claude" / "settings.json").unlink()
    (repo / ".claude" / "settings.local.json").write_text('{"autoCompactWindow": 400000}', encoding="utf-8")
    code, rows = live(repo, run=lambda: stream.replace('"settings"', '"model-default"'))
    bad += ["live did not say a window the CLI dropped"] * (code != 1 or "autoCompactWindow 400000" not in rows[-1])
    (repo / ".claude" / "settings.local.json").unlink()
    (repo / ".claude" / "settings.local.json").write_text("{not json", encoding="utf-8")
    broken = outside({"outside": [{"needs": "plugin:on@m", "how": "-"}]}, repo, home)
    bad += ["`outside` stopped on a malformed settings file instead of saying so: " + "; ".join(broken)] * (
        len(broken) != 2 or "not valid JSON" not in broken[0] or "ok" not in broken[1])
    for name, preset in real.items():
        bad += [f"{name}: {handoff_first(preset)}"] * bool(handoff_first(preset))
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
        # lean-long's cave.hook (ticket 22-cave, Max's "I choose A") gives a terse rule by hook; lean-talk has the
        # plugin instead, so the hook is not in it (both at once would give caveman twice)
        cave = "plugins.on --on caveman@githubmaster"
        bad += ["lean-talk's pieces are not lean-long's (less cave.hook) plus plugins.on caveman@githubmaster: copy lean-long's change into it"] * (
            talk["pieces"] != [p for p in long_["pieces"] if not p.startswith("cave.hook")] + [cave])
        bad += ["lean-talk's env is not lean-long's: copy lean-long's change into it"] * (talk["env"] != long_["env"])
        bad += ["lean-talk's settings or steps differ from lean-long's"] * (
            talk.get("settings") != long_.get("settings") or talk["workflow"][1:] != long_["workflow"][1:])
    # sure-quality (the default from 2026-11-29) is lean-long plus three quality steps: the same pieces, env and
    # settings. A change to lean-long must reach it too, or the default falls behind as lean-talk once did.
    if "sure-quality" in real and "lean-long" in real:
        sure, long_ = real["sure-quality"], real["lean-long"]
        # every lean-long piece, cave.hook too (Max, 2026-11-30: "sure-quality has all the bells and whistles lean-long
        # has"), then MEMORY_SET, then CHECK_SET (Max, 2026-11-30: all memory pieces in the default); its own steps 7-9
        # stay its own ("keeping the best unique parts of each unmolested")
        bad += ["sure-quality's pieces are not lean-long's plus the memory and check sets: copy lean-long's change into it"] * (
            sure["pieces"] != long_["pieces"] + MEMORY_SET + CHECK_SET)
        bad += ["sure-quality's steps lost lean-long's TOLL line or the PC path"] * (
            not any(line.startswith("TOLL =") for line in sure["workflow"]) or not any("(PC: C:/brain)" in line for line in sure["workflow"]))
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
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["list"]:
        for name, preset in presets().items():
            print(f"{name:14} {len(preset['pieces']):2} pieces  {preset['for']}")
    elif args[:1] == ["show"] and len(args) == 2:
        preset = presets()[args[1]]
        print(f"{args[1]}: {preset['for']}\npieces: " + " + ".join(preset["pieces"]) + "\nlimits: "
              + ", ".join(f"{k}={v}" for k, v in preset["env"].items()) + f"\nleaves out: {preset['leaves_out']}\n\n" + "\n".join(preset["workflow"])
              + "".join(f"\njudged     {key}: {why}" for key, why in preset.get("judged", {}).items())
              + "".join("\n" + line for line in outside(preset)))
    elif args[:1] == ["apply"] and len(args) == 4 and args[3] == "--local":
        sys.stdout.reconfigure(encoding="utf-8")
        print("\n".join(apply_local(args[1], Path(args[2]))))
    elif args[:1] == ["apply"] and len(args) in (3, 4) and args[3:] in ([], ["--install-tools"]):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.path.insert(0, str(G))
        import readyGHM as ready
        gaps = ready.missing([piece.split()[0] for piece in presets()[args[1]]["pieces"]])
        if gaps and args[3:]:
            print("\n".join(ready.install(gaps)))
            gaps = ready.missing([piece.split()[0] for piece in presets()[args[1]]["pieces"]])
        ready.shout(gaps, Path(args[2]).resolve().as_posix())
        print("\n".join(apply(args[1], Path(args[2]))))
    elif args[:1] == ["live"] and len(args) == 2:
        code, rows = live(Path(args[1]))
        print("\n".join(rows))
        sys.exit(code)
    elif args[:1] == ["restore"] and len(args) == 2:
        print(restore(Path(args[1])) or "nothing to put back")
    else:
        print(__doc__)
        # Words it does not know are a refusal, not the guide: a setup script that ran `apply ... --local` on a
        # copy without --local read exit 0 and every cloud session started without the preset (2026-11-24).
        sys.exit(2 if args else 0)
