"""ghmGHM: `ghm`, the one command for all of GithubMaster, the same on Windows, macOS, Linux and in the cloud.

The install scripts (install/install.sh, install/install.ps1) put it on PATH as `ghm`. From a clone it also runs as
`python loadout/ghmGHM.py <command>`. Every command below is a thin door into a tool that already exists here
(applyGHM, doctorGHM, readyGHM, usageGHM, presetGHM, the starts): it adds no second way of doing their work.

    ghm go [<folder>] [--plan]       no questions: the stacks that fit the folder, applied; ends with the undo line
    ghm baton list|start LINE|say|take   a job that has to wait: code walks its steps and keeps the proof, and git (hold)
    ghm baton waiting                    or fab0 holds it while it waits for the owner, a clock or another session (batonGHM)
    ghm init [<folder>]              the guide that asks: which folder, what kind, what it is for, which stack
    ghm new <kind> <folder> --purpose "<one sentence>"     a start: prototype, seed or project
    ghm apply <repo> [<stack>] [...] a stack, or the update of one (applyGHM.py: --with, --without, --plan)
    ghm plan <repo> <stack> [...]    what a stack would install; installs nothing (--measured: its bench row)
    ghm                              where you are, what is wrong, the one command to run next
    ghm help [<command>]             every command, one line each, made from CONTRACT.md (this list is the code's copy);
                                     with a command (fix, api here): its rows whole: you give, you get, writes, exit
    ghm <any command> --json         one JSON document: the command's own JSON, else its output whole in an envelope
    ghm --json <command...>          the command run as it is, always in the envelope: exit, ok, answer, verdict, next, lines, data
    ghm doctor [<repo> ...]          whether a workspace's pieces are present, current and running (default: here)
    ghm latest [<folder>]            is this the newest GithubMaster, and which preset is on; run by code at every start, 0 tokens
    ghm fix [<repo>] [--plan]        the doctor's faults repaired; what only a person can decide is left, with its command
    ghm ready [<repo>|--all] [--install-tools]   the programs the pieces run (rtk, graphify, uv, python...)
    ghm usage <repo> [--week]        what the workspace's sessions spent
    ghm pulse [<repo>]               where the last session leaked usage against the workspace's norm (pulseGHM)
    ghm fleet census|collisions|leaks|drift  many sessions' pull requests at once: a scoreboard, merge risks, template caches,
                                     and what each workspace lacks that most of the others have (fleetGHM)
    ghm context [show [<repo>]|adopt|on|quiet|off|cap|budget|move|lever|rent|release ...]   every hook a slot with a switch:
                                     what each adds to the context, cut, quieted or turned off (kits/limit/switchboard)
    ghm context trial start SLOT..|read|stop SLOT..   does a hook earn its place? half the ordinary sessions run without
                                     it, by a coin, and `read` says what it saves or costs; no paid run (switchboard.trial)
    ghm cpu [<files>|map|score|wait|tell|halt|go]   the sessions on this machine as programs on one CPU: who holds which file,
                                     who waits for the cores, an interrupt to a running one (kits/limit/run/run.cpu)
    ghm tune [<repo>] [--json]       the newest session's hook output ranked by what it cost, each with its switch and what the
                                     bench measured it is worth; proposes off only what the bench calls SIMPLIFY; changes nothing
    ghm do "<what you want to know>" one of the workspace's sleeping tools, found by plain words and run now (moments.base)
    ghm moments [<words>|off <piece>|on <piece>]   the pieces asleep in this workspace, and the moment each wakes at
    ghm agents [<repo>]              the workspace's rules as a block for AGENTS.md (Codex, Cursor, Gemini); prints, writes nothing
    ghm fit <repo> [--json]          the stacks that fit a repo, one reason a line, then its apply line (fitGHM, a clone only)
    ghm prune [--days N]             pieces that woke and changed nothing, or never spoke, in N days: a proposal list (retireGHM unheard, a clone only)
    ghm play [--keep <dir>] <command> ...   any ghm command in a throwaway sandbox, then what it wrote and whether anything LEAKED (playGHM)
    ghm lens [make|check|need ...]   small GithubMasters made from this one, each only what one folder needs (lensGHM)
    ghm shelf              the pieces the bench has tested and no stack uses, the ones that pay first (receiptsGHM, a clone only)
    ghm hands <chore> ...            a simple job done by code, no model asked: replace, move, bump, tidy, tables, sum...; `ghm hands list` (route.hands)
    ghm law fit|ask|price|bet ...    the lawbook: laws of agent work fitted on usage.txt, asked at a decision, priced (lawGHM, a clone only)
    ghm almanac [--json]             GithubMaster's records from its own git history: busiest day, streak, fossil (almanacGHM)
    ghm fortune [--seed N|--today]   one hard-won lesson from the repo's own notes; --haiku: one hidden in its commits (fortuneGHM)
    ghm blocked ["<refusal>"|--paste]   what blocked me: who said no, why and the proper way on; bare: the newest refusal here (blockedGHM)
    ghm compare <repoA> <repoB> [--all]   why sessions act differently in two workspaces: every difference in
                                     start text, hooks, permissions, settings, skills, agents, MCP, stack (compareGHM);
                                     <repo>@<rev> reads a commit, --pr <n> a pull request's base against its head,
                                     3+ folders a fleet, --set-baseline/--baseline [--brief] your usual workspace
    ghm bisect <repo> [--fault W|--check C]   the commit that brought a doctor fault in, and what it changed (bisectGHM)
    ghm surface <repo> propose|add|check|update   pin what any repo's commands print; propose finds them (goldenGHM)
    ghm quarantine <repo> -- <command>   any installer run on a copy with a throwaway HOME: what it wrote, LEAKED,
                                     what it would change for every session (quarantineGHM)
    ghm rhythm [<repo>] [--days 30]  commits against session tokens by hour of day: when work is cheap (rhythmGHM)
    ghm upstream <repo> [--write]    its hook copies brought level with GithubMaster's in one checked sync, each
                                     ruling in kept-local.txt kept; without --write, only what it would do (upstreamGHM)
    ghm programs [run|install <name>] Deck and Assay from inside GHM, and what else the pieces run (programsGHM)
    ghm borrow [job] [input]     an outside tool for a job (read, fetch, pack, lint, ...), chosen by what runs here (borrow.tools)
    ghm gauntlet <repo>... [--quick] its hooks run on a copy under the PC's conditions (cp1252, Windows paths, a space
                                     in the path, CRLF, many at once, killed part way, python3) (gauntletGHM)
    ghm sync [--json|--compare F]    GHM and Deck versions and branches across this machine's clones, read-only (a clone only)
    ghm mcp                          the GHM MCP server over stdio: 7 tools and a ghm_tool door (a clone only)
    ghm away "<task>" [--repo <folder>] [--max-usd N] ...   a headless claude -p run on its own branch, ending in a stub (awayGHM.py)
    ghm nightshift setup|run|loop N|watch|status|schedule on|off   a cloud agent that opens one proven fix a run as a draft PR (cloud-environment/nightshift)
    ghm factory [board|add "<title>"|say N "<text>"|plan|tick|events N|mirror [--file]|wonder [--file]]   the ticket line of the repo you are in: issues labelled
                                     factory worked by capped runs, proved by code, landed as PRs (kits/loom/factory)
    ghm preset <list|apply ...>      the presets (presetGHM.py)
    ghm owner <name>                 what this PC's owner is called in messages and notes
    ghm list | track <repo> | untrack <repo>   the workspaces this PC knows; apply, new and init track theirs
    ghm update [--no-apply]          GithubMaster itself made current, then every tracked workspace brought up to date
    ghm uninstall <repo> [--yes]     GithubMaster's pieces out of a workspace. Without --yes it only shows what it would do
    ghm uninstall --self [--yes]     ... and GithubMaster off this PC, each tracked workspace first
    ghm serve [--port 8765] [--lan]  the dashboard (apps/ui) in a browser or on a phone, with its JSON API
    ghm workbench [<folder>]         hunt, change and experiment by hand in a git repo, in the browser; no Claude (a clone only)
    ghm shell-integration install|remove   "Make GHM workspace" in Explorer, Finder and the Linux file managers
    ghm setup [--yes] [--link]       what the installers run: GithubMaster kept where hooks can find it, python checked
    ghm chain list|run|show|save|delete|on|off   buttons: named chains of the commands above, run in one go (chainGHM.py)
    ghm clinic [<repo>] [--only a,b] every clinician on a workspace in one go: one line each, findings under it
                                     (--names: each one's plain name and what it checks; --only takes either name)
    ghm compile "<label>: <step>, then <step>" [--save]   one plain sentence into one checked button
    ghm console [<repo>]             a prompt to stay in: buttons by number, plain phrases, every command here
    ghm spell '<a-b-c = word>' --meaning "<line>"   word-math: = name, > breed, ~ shrink, ! law, ^ family, % drift, ? find (spellGHM.py)
    ghm api <name> [<args>]          one JSON document, for the apps: here (this folder's state and next command), commands, status, stacks, presets, pieces, programs, plan, usage, chains
    ghm run bench [...]              the bench (only where GithubMaster is a clone)
    ghm run lab <trials.txt> ...     the lab: test anything from trial files, `--list` its plug-ins (only in a clone)
    ghm run flow check <name>|list   a workflow script linted and dry-run for 0 tokens (only in a clone)
    ghm run [<tool> [...]]           bare: the bench's own reports, one line each; then one of them (reads only, no tokens; only in a clone)
    ghm "<what you want>"            plain words in; the commands and pieces that answer them out, nothing run (hearGHM)
    ghm haiku [on|off]               whether a question word search is unsure of may make one small Claude call (hearGHM)
    ghm brief                        the brief to fill in before a task: effort, goal, done when, where, don't, then
    ghm where | version
    ghm contract                     CONTRACT.md: what every ghm command takes, prints and writes (read it, not the code)

Where GithubMaster lives (home()). Hooks a stack installs name GithubMaster's own tools by their path on this PC
(settings_merge.start_hook), so that path must hold across updates. In order: $GHM_HOME; the folder named in
~/.githubmaster/home.txt (`ghm setup --link` writes it from a clone); this file's own tree when it is not inside an
installed package; else ~/.githubmaster/home, a copy of the tree the package carries, which `ghm setup` and
`ghm update` put there whole and swap in at once. Anything else of GithubMaster's on this PC is in ~/.githubmaster too
($GHM_DATA moves it): workspaces.txt, the dashboard's token, backups/.

Uninstall is a rehearsal first. The workspace's own record (config/stack.txt, .claude/preset.txt) is applied to an
empty folder, so what GithubMaster writes is known exactly instead of guessed; then each hook group, rule, setting,
line and file it wrote is taken out of the workspace, and only those. A file changed since it was written is kept
and named. Everything changed is first saved in a zip under ~/.githubmaster/backups/. What a start made (a seed's
or a project's folders and files) is the workspace's own and stays.

    --selftest
"""

from __future__ import annotations

import argparse
import io
import json
import contextlib
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

__version__ = "0.1.0"

LOADOUT = Path(__file__).resolve().parent
SOURCE = LOADOUT.parent                           # the tree this file is in: a clone, or the package's copy
DATA = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster")
CARRIED = ("loadout", "vendor", "workshop/bench", "workshop/maps", "apps/ui", "README.md", "CONTRACT.md")   # what the package carries
KINDS = {"prototype": "starts/prototype/prototype.base/prototype.py", "seed": "starts/seed/seed.base/seed.py",
         "project": "starts/project/project.base/new_project.py"}
SERVED = {"apply", "plan", "doctor", "ready", "new", "track", "untrack", "usage", "update",     # what the dashboard may run
          "chain", "clinic", "compile"}       # ... and the buttons, whose every step chainGHM.check() holds to its own fence
LISTS = ("config/checks.txt", "config/allowed-new.txt", "config/do-not-edit.txt")   # a line in one is GHM's alone
STAMP = ".ghm-version"
sys.dont_write_bytecode = True     # it loads other tools, and must leave no cache among the code, even when run without -B


# ---------------------------------------------------------------- where GithubMaster is kept

def packaged(tree: Path) -> bool:
    """Whether a tree is inside an installed package, where an upgrade can move or delete it."""
    return any(part in ("site-packages", "dist-packages") for part in tree.parts)


def home() -> Path:
    """The GithubMaster whose tools a workspace's hooks name (the order is the docstring's)."""
    # a GHM_HOME with no loadout/ in it is another PC's path (a committed settings.json carries the cloud's
    # /home/user/GithubMaster to Max's PC): it is passed over, never trusted (2026-11-29)
    if os.environ.get("GHM_HOME") and (Path(os.environ["GHM_HOME"]).expanduser() / "loadout").is_dir():
        return Path(os.environ["GHM_HOME"]).expanduser().resolve()
    pointer = DATA / "home.txt"
    if pointer.is_file() and pointer.read_text(encoding="utf-8").strip():
        return Path(pointer.read_text(encoding="utf-8").strip()).expanduser().resolve()
    return DATA / "home" if packaged(SOURCE) else SOURCE


def keep_home(force: bool = False) -> Path:
    """Put the package's tree at ~/.githubmaster/home when that is home and it is missing or another version.
    Copied beside it whole, then swapped in, so a hook starting meanwhile never meets half a tree."""
    target = home()
    if target == SOURCE or not packaged(SOURCE) or target != DATA / "home":
        return target
    stamp = target / STAMP
    if not force and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == __version__:
        return target
    fresh, old = target.with_name("home.new"), target.with_name("home.old")
    # Max, 2026-12-10: "it might be frozen". Thousands of files and no word looked like a hang on Windows,
    # where each file is scanned as it is written. stderr: a hook's stdout is its JSON.
    print(f"GithubMaster {__version__}: copying its files to {target} (on Windows this can take a few minutes; "
          "nothing is printed until it is done)", file=sys.stderr, flush=True)
    for leftover in (fresh, old):
        shutil.rmtree(leftover, ignore_errors=True)
    for part in CARRIED:
        origin = SOURCE / part
        if origin.is_dir():
            shutil.copytree(origin, fresh / part, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        elif origin.is_file():
            (fresh / part).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origin, fresh / part)
    (fresh / STAMP).write_text(__version__ + "\n", encoding="utf-8")
    if target.exists():
        target.rename(old)
    fresh.rename(target)
    shutil.rmtree(old, ignore_errors=True)
    return target


def handed_over(argv: list) -> int | None:
    """When home is not this tree, the same command is run by the ghmGHM.py that is there, so every path it
    writes into a workspace is home's. None: this tree is home, carry on here."""
    target = keep_home()
    if target.resolve() == SOURCE.resolve():
        return None
    there = target / "loadout" / "ghmGHM.py"
    if not there.is_file():
        raise SystemExit(f"REFUSED: GithubMaster's home {target} has no loadout/ghmGHM.py. Run: ghm setup --force")
    return subprocess.run([sys.executable, "-B", str(there), *argv], env={**os.environ, "GHM_HOME": str(target)}).returncode


def tool(name: str) -> Path:
    """One of the tools GithubMaster already has, in home."""
    return home() / "loadout" / name


def run_tool(name: str, *args: str, alone: bool = False) -> int:
    """Run a tool of home's as its own program, the way a person would type it, and hand back its exit code.
    alone: nobody is there to answer, so the tool gets no stdin and an hour at most; one that waits stops loudly."""
    if not alone:
        return subprocess.run([sys.executable, "-B", str(tool(name)), *args]).returncode
    try:
        return subprocess.run([sys.executable, "-B", str(tool(name)), *args], stdin=subprocess.DEVNULL,
                              timeout=ALONE_TIMEOUT).returncode
    except subprocess.TimeoutExpired:
        raise SystemExit(f"STOPPED: {name} {' '.join(args)} was still running after {ALONE_TIMEOUT} seconds with "
                         "nobody to answer it. Run it yourself to see what it waits for.") from None


ALONE_TIMEOUT = 3600      # seconds a tool run with nobody there may take (a stack's installers, graphify's first map)
GIT_TIMEOUT = 120         # seconds a local git command may take


# ---------------------------------------------------------------- the workspaces this PC knows

def tracked() -> list[Path]:
    listed = DATA / "workspaces.txt"
    lines = listed.read_text(encoding="utf-8").splitlines() if listed.is_file() else []
    return [Path(line) for line in dict.fromkeys(line.strip() for line in lines) if line and not line.startswith("#")]


def set_tracked(paths: list[Path]) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    text = "# The workspaces GithubMaster knows on this PC: `ghm update` brings each up to date. One folder per line.\n"
    (DATA / "workspaces.txt").write_text(text + "".join(f"{p.as_posix()}\n" for p in dict.fromkeys(paths)), encoding="utf-8")


TRACK_WAIT = 30           # seconds to wait for another ghm that is changing the list of workspaces


@contextlib.contextmanager
def list_lock():
    """One ghm at a time between reading the list of workspaces and writing it: without it, thirty tracks run at once
    left one to three lines."""
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / "workspaces.lock", "a+b") as held:
        until = time.monotonic() + TRACK_WAIT
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    held.seek(0)
                    msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() > until:
                    raise SystemExit(f"STOPPED: {DATA / 'workspaces.lock'} was still held after {TRACK_WAIT} seconds, "
                                     "so the list of workspaces was not changed") from None
                time.sleep(0.02)
        try:
            yield
        finally:
            if os.name == "nt":
                held.seek(0)
                msvcrt.locking(held.fileno(), msvcrt.LK_UNLCK, 1)


def track(repo: Path) -> None:
    if str(repo).splitlines() != [str(repo)]:   # one folder a line, read back by splitlines(): \x85, U+2028, \x0b... cut it as
                                                # \n does, and `ghm update` would bring the cut path, another workspace, up to
                                                # date. Judged before resolve(), which an ASCII locale cannot encode.
        raise SystemExit(f"REFUSED: a folder with a line break in its name cannot be tracked: {str(repo)!r}")
    with list_lock():
        set_tracked(tracked() + [Path(repo).resolve()])


def untrack(repo: Path) -> None:
    with list_lock():
        set_tracked([path for path in tracked() if path != Path(repo).resolve()])


def takes(argv: list, flags: tuple, folders: int = 1) -> None:
    """Refuses a flag a command does not have, or one folder too many, before it does anything. These commands read their
    own words, and until 2027-01-01 dropped the ones they did not know: `ghm go <dir> --dry-run` installed."""
    unknown = [arg for arg in argv if arg.startswith("-") and arg not in flags]
    extra = [arg for arg in argv if not arg.startswith("-")][folders:]
    if unknown or extra:
        raise SystemExit(f"REFUSED: {' '.join(unknown + extra)} is not something this command takes, so nothing was done. "
                         f"It takes {' '.join(flags)}" + (" and one folder" if folders else " and no folder"))


def has_ghm(repo: Path) -> bool:
    return (Path(repo) / "config" / "stack.txt").is_file() or (Path(repo) / ".claude" / "preset.txt").is_file()


# ---------------------------------------------------------------- JSON for the apps (ghm api ...)

def own_tools():
    """applyGHM, doctorGHM, readyGHM and usageGHM of home, imported. Here, not at the top: home is decided first."""
    sys.path.insert(0, str(home() / "loadout"))
    import applyGHM
    import doctorGHM
    import readyGHM
    import usageGHM
    return applyGHM, doctorGHM, readyGHM, usageGHM


def ready_tool():
    """readyGHM of home alone: its list of programs, without importing the doctor and the rest (~0.2 s an uninstall)."""
    sys.path.insert(0, str(home() / "loadout"))
    import readyGHM
    return readyGHM


def buttons():
    """chainGHM of home, imported: the buttons, the clinic, compile and the console."""
    sys.path.insert(0, str(home() / "loadout"))
    import chainGHM
    return chainGHM


def workspace_states(repos: list) -> list:
    """Every workspace as the apps show it, in the order given. The clinics are child processes, so they run side by side;
    one after another they were most of `ghm api status`."""
    states = [workspace_state(repo, clinic=False) for repo in repos]
    there = [state for state in states if state["exists"]]
    from concurrent.futures import ThreadPoolExecutor  # here: a bare `ghm` does not pay for it
    with ThreadPoolExecutor(min(4, len(there) or 1)) as side:
        for state, count in zip(there, side.map(clinic_count, [Path(state["path"]) for state in there])):
            state["clinic_findings"] = count
    return states


def workspace_state(repo: Path, clinic: bool = True) -> dict:
    """One workspace as the apps show it: its stacks, preset, the doctor's faults and the programs it lacks."""
    apply, doctor, ready, _ = own_tools()
    repo = Path(repo).resolve()
    state = {"path": repo.as_posix(), "name": repo.name, "exists": repo.is_dir(), "stacks": [], "preset": None,
             "faults": [], "missing": {}, "alive": False}
    if not repo.is_dir():
        state["faults"] = ["the folder is not there"]
        return state
    record = repo / ".claude" / "preset.txt"
    state["preset"] = (record.read_text(encoding="utf-8").split() or [None])[0] if record.is_file() else None
    try:
        state["stacks"] = apply.chosen(repo)[0]
        state["faults"] = doctor.faults(repo)
        state["missing"] = ready.missing(ready.workspace(repo))
    except (Exception, SystemExit) as error:          # a record it cannot read is a fault to show, not a crash
        state["faults"].append(f"could not examine: {type(error).__name__}: {error}")
    state["alive"] = not state["faults"] and not state["missing"]
    state["clinic_findings"] = clinic_count(repo) if clinic else None
    return state


CLINIC_QUICK = "acupuncturist,coroner,somnologist"     # the start clinicians: well under a second on this repo (2026-12-18)
CLINIC_WAIT = 20                                       # seconds; slower than that, the count is None, not a wait


def clinic_count(repo: Path, runner=None) -> int | None:
    """How many findings the start clinicians have on a workspace (lines with `needle:`, the clinic's finding format);
    None when they could not say in CLINIC_WAIT seconds, or one of them broke: a crash is not 0 findings. For `ghm api status`: a number on each workspace's card."""
    def ask() -> str:
        import warmrun                                 # loadout/ is this file's folder; a clinician goes with the clinic
        done = warmrun.limited([sys.executable, "-B", str(tool("ghmGHM.py")), "clinic", str(repo), "--only", CLINIC_QUICK], CLINIC_WAIT,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
        if done.returncode not in (0, 1):              # 2: a clinician broke
            raise SystemExit(f"the clinic exited {done.returncode}")
        return done.stdout
    runner = runner or ask
    try:
        said = runner()
        if "Traceback (most recent call last)" in said:
            return None
        return sum("needle:" in line for line in said.splitlines())
    except (Exception, SystemExit):
        return None


def stack_measured(stack: str, table: Path | None = None) -> str:
    """The bench's measured row for a stack (workshop/bench/STACKS.md, written by benchGHM), as one line for `ghm plan`
    (IDEAS.md #21); '' when the stack has no row or the table is not here (the package carries no workshop)."""
    table = table or home() / "workshop" / "bench" / "STACKS.md"
    try:
        lines = table.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    head = next((line for line in lines if line.startswith("| stack |")), "")
    row = next((line for line in lines if line.startswith(f"| **stack {stack}** |")), "") or \
          next((line for line in lines if line.startswith(f"| **{stack}** |")), "")    # the stack file's own row first
    if not head or not row:
        return ""
    names, cells = [c.strip() for c in head.strip("|").split("|")], [c.strip() for c in row.strip("|").split("|")]
    got = dict(zip(names, cells))
    keep = [f"{key} {got[key]}" for key in ("holds", "read at start", "per shell command", "per edit", "per reply end") if got.get(key)]
    return f"measured ({table.name}, benchGHM): " + "; ".join(keep) if keep else ""


API_NAMES = "here, commands, status, stacks, presets, pieces, programs, plan, usage, chains"


class ApiFault(Exception):
    """A `ghm api` call given wrong: the one JSON it prints is {"error": what is wrong, "usage": how to call it}."""
    def __init__(self, error: str, usage: str):
        super().__init__(error)
        self.usage = usage


class ApiArguments(argparse.ArgumentParser):
    """argparse for `ghm api`: a fault is raised, never printed as usage text (the api prints JSON and nothing else)."""
    def error(self, message: str):
        raise ApiFault(message.replace("the following arguments are required:", "missing:"), self.usage)


def api(name: str, args: list) -> object:
    """The JSON the desktop app, the dashboard and the VS Code extension read. One document per call."""
    if name == "here":                    # the bare `ghm`, for a program: the same facts and the same next command
        return standing(Path(args[0]).resolve() if args else here())
    if name == "commands":
        return commands()
    apply, _, ready, usage = own_tools()
    if name == "status":
        repos = [Path(arg) for arg in args] or tracked()
        return {"version": __version__, "home": home().as_posix(), "owner": apply.settings_merge.owner(),
                "platform": sys.platform, "workspaces": workspace_states(repos)}
    if name == "stacks":
        return [{"name": stack, "for": apply.meant_for(stack), "pieces": [row[0] for row in apply.lineup([stack], {}, [])]}
                for stack in apply.stacks_here()]
    if name == "presets":
        preset_tool = apply.settings_merge.piece(tool("presets/presetGHM.py"))
        return [{"name": key, "for": value.get("for", ""), "pieces": [piece.split()[0] for piece in value.get("pieces", [])]}
                for key, value in preset_tool.presets().items()]
    if name == "pieces":
        return [{"name": piece.rsplit("/", 1)[-1], "kind": piece.split("/")[0], "path": f"loadout/{piece}",
                 "says": apply.says(apply.G / piece / "install.py"), "needs": list(ready.needs([piece]))}
                for piece in apply.installable()]
    if name == "programs":
        wanted = ready.needs(ready.workspace(Path(args[0]).resolve())) if args else {key: [] for key in ready.PROGRAMS}
        return [{"name": key, "what": ready.PROGRAMS[key][1], "there": ready.there(key),
                 "command": shlex.join(ready.command(key)) or None, "needed_by": users} for key, users in wanted.items()]
    if name == "plan":
        parsed = ApiArguments(prog="ghm api plan", add_help=False,      # --help too is a fault: its answer is the usage
                              usage="ghm api plan <repo> <stack> [--with X] [--without Y]")
        parsed.add_argument("repo", type=Path)
        parsed.add_argument("stack")
        parsed.add_argument("--with", dest="extra", action="append", default=[])
        parsed.add_argument("--without", action="append", default=[])
        given = parsed.parse_args(args)
        extra = {apply.piece_named(words[0]): words[1:] for words in map(shlex.split, given.extra) if words}
        rows = apply.lineup([given.stack], extra, [apply.piece_named(word) for word in given.without])
        return {"lines": apply.plan(rows, given.repo.name)}
    if name == "usage":
        rows = usage.rows_for(Path(args[0]).resolve()) if args else []
        plain = lambda row: {key: (value.isoformat() if hasattr(value, "isoformat") else value) for key, value in row.items()}  # noqa: E731
        spent = lambda row: sum(int(row.get(key) or 0) for key in ("in", "write", "read", "out"))  # noqa: E731
        fresh = lambda row: sum(int(row.get(key) or 0) for key in ("in", "write", "out"))  # noqa: E731  no cache reads
        return {"sessions": [plain(row) | {"start": plain(row)["began"], "tokens": spent(row), "fresh": fresh(row)} for row in rows],
                "weeks": [{"week": row["label"], "tokens": spent(row), "sessions": row.get("count", 0)} for row in usage.by_week(rows)],
                "scoreboard": usage.scoreboard(rows) if rows else []}
    if name == "chains":
        return buttons().described(DATA) | {"served": sorted(SERVED)}
    raise ApiFault(f"REFUSED: there is no api {name!r}. They are: {API_NAMES}", f"ghm api <{API_NAMES.replace(', ', '|')}> [args]")


# ---------------------------------------------------------------- the guide that asks (ghm init)

def ask_line(question: str, default: str = "") -> str:
    answer = input(f"{question}{f' [{default}]' if default else ''}: ").strip()
    return answer or default


def pick(question: str, options: list[tuple[str, str]], default: int = 1) -> str:
    """A numbered list, each option with what it means; the answer is a number or a name."""
    print(question)
    for at, (name, meaning) in enumerate(options, 1):
        print(f"  {at}. {name}{'  (recommended)' if at == default else ''}\n     {meaning}")
    names = [name for name, _ in options]
    while True:
        answer = ask_line("Type a number", str(default))
        if answer in names:
            return answer
        if answer.isdigit() and 0 < int(answer) <= len(options):
            return names[int(answer) - 1]
        print(f"  {answer!r} is not one of them.")


def init(argv: list) -> int:
    """Asks what applyGHM and the starts need, one plain question at a time, says what it will do, then does it.
    Every question has a flag, so a script or CI gives the answers instead. A folder and --yes ask nothing, even at
    a terminal: the flags are the answers and the rest take their defaults (2026-12-01: question 6 was still asked,
    unseen, at Max's console, and `ghmGHM.py --selftest` waited for it for ever)."""
    ap = argparse.ArgumentParser(prog="ghm init", description="Set up a folder for Claude sessions, step by step.")
    ap.add_argument("folder", nargs="?", type=Path)
    ap.add_argument("--kind", choices=[*KINDS, "existing"])
    ap.add_argument("--purpose", default="")
    ap.add_argument("--stack", default="")
    ap.add_argument("--owner", default="")
    ap.add_argument("--install-tools", action="store_true")
    ap.add_argument("--yes", action="store_true")
    given = ap.parse_args(argv)
    apply = own_tools()[0]
    asking = sys.stdin is not None and sys.stdin.isatty() and not (given.folder and given.yes)
    if not asking and not (given.folder and given.yes):
        raise SystemExit('REFUSED: nobody is at a terminal to answer. Give the answers instead, for example:\n'
                         '  ghm init <folder> --kind seed --purpose "<one sentence>" --stack knowing --yes')
    if asking:
        print("GithubMaster setup. Enter takes the answer in [brackets].\n")
    folder = (given.folder or Path(ask_line("1. Which folder? A new one is made", str(Path.cwd())))).expanduser().resolve()
    empty = not folder.exists() or not any(folder.iterdir())
    kinds = [("seed", "small workspace, needs nothing afterwards: a README, a CLAUDE.md, guards"),
             ("project", "a project with docs, tests and data folders laid out, and its stack applied"),
             ("prototype", "a throwaway try: the folder and one file, no rules")]
    kind = given.kind or ("existing" if not empty else pick("2. What kind of folder?", kinds) if asking else "seed")
    if kind != "existing" and not empty:
        raise SystemExit(f"REFUSED: {folder} already holds files, and a start needs a new or empty folder. "
                         "Use --kind existing to put a stack on it.")
    purpose = given.purpose or (ask_line("3. In one sentence, what is it for?") if kind != "existing" and asking else "")
    if kind != "existing" and not purpose:
        raise SystemExit('REFUSED: a start needs --purpose "<one sentence>".')
    stack = given.stack
    if not stack and kind in ("seed", "existing") and asking:
        options = [("none", "no stack now: add one later with ghm apply")] + \
                  [(name, apply.meant_for(name)) for name in apply.stacks_here() if name != "project"]
        recommended = next((at for want in ("frugal", "lean") for at, (name, _) in enumerate(options, 1) if name == want), 1)
        stack = pick("4. Which stack of pieces?", options, recommended)
    stack = "" if stack == "none" else stack
    nobody = apply.settings_merge.owner() == apply.settings_merge.NOBODY
    name = given.owner or (ask_line("5. What should sessions call you? Enter to skip") if nobody and asking else "")
    tools = given.install_tools or (asking and ask_line("6. Install the programs the pieces need (rtk, graphify...)? y/n", "y")
                                    .lower().startswith("y"))
    steps = ([f"set the owner's name to {name!r}"] if name else []) + \
            ([f"make a {kind} in {folder}"] if kind != "existing" else []) + \
            ([f"apply the stack {stack!r} to {folder}"] if stack else []) + \
            (["install the programs its pieces need"] if tools else []) + [f"track {folder} so `ghm update` keeps it current"]
    print("This will:\n" + "".join(f"  - {step}\n" for step in steps))
    if not given.yes and not ask_line("Go ahead? y/n", "y").lower().startswith("y"):
        print("Stopped. Nothing was changed.")
        return 1
    if name:
        apply.settings_merge.name_owner(name)
    if kind != "existing":
        code = run_tool(KINDS[kind], str(folder), "--purpose", purpose, alone=not asking)
        if code:
            return code
    if stack:
        code = run_tool("applyGHM.py", str(folder), stack, *(["--install-tools"] if tools else []), alone=not asking)
        if code:
            return code
    elif tools and has_ghm(folder):
        run_tool("readyGHM.py", str(folder), "--install-tools", alone=not asking)
    track(folder)
    print(f"Done. Next: open {folder} in Claude Code. Check it any time with: ghm doctor {folder}")
    return 0


# ---------------------------------------------------------------- update, backups, uninstall

def backup(repo: Path, paths: list[Path], why: str) -> Path | None:
    """Every file named, as it is now, into ~/.githubmaster/backups/<folder>-<when>-<why>.zip. None when none exist."""
    there = [path for path in paths if path.is_file()]
    if not there:
        return None
    folder = DATA / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{Path(repo).name}-{time.strftime('%Y%m%d-%H%M%S')}-{why}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as kept:
        for path in there:
            kept.write(path, path.relative_to(repo).as_posix())
    return target


UPDATE_TRIES = 60          # 2-second tries the hand-off makes while the old ghm is still closing


def hand_off(command: list, argv: list, launch=None) -> Path:
    """Windows: a running program cannot be replaced (os error 32), and `ghm update` is ghm.exe and the python of
    the package uv installed, both running while uv tries to replace them (Max's PC, 2026-12-10). So the update is
    written as a script that runs after this ghm has closed, in a window of its own: the package command, tried
    again every 2 seconds until the old files are free, then `ghm setup` and `ghm update --after-package`, which
    applies the tracked workspaces with the new version. Returns the script."""
    ghm = shutil.which("ghm") or "ghm"
    line = lambda words: subprocess.list2cmdline([str(w) for w in words]).replace("%", "%%")     # noqa: E731
    after = [ghm, "update", "--after-package", *[w for w in argv if w == "--no-apply"]]
    script = DATA / "update.cmd"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text("\r\n".join([
        "@echo off",
        "title GithubMaster update",
        "echo GithubMaster update: waiting for the old ghm to close, then updating the package.",
        "set tries=0",
        ":again",
        "timeout /t 2 /nobreak >nul",
        line(command) + " && goto updated",
        "set /a tries+=1",
        f"if %tries% lss {UPDATE_TRIES} goto again",
        f"echo STOPPED: the package could not be updated after {UPDATE_TRIES} tries. Close every ghm window and run: ghm update",
        "pause",
        "exit /b 1",
        ":updated",
        line([ghm, "setup", "--force", "--quiet"]) + " || (echo STOPPED: ghm setup could not put the new version in place. & pause & exit /b 1)",
        line(after),
        "pause",
        ""]), encoding="utf-8", newline="")
    flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x10)
    (launch or (lambda words: subprocess.Popen(words, creationflags=flags, close_fds=True)))(["cmd.exe", "/c", str(script)])
    return script


def renewed(repo: Path) -> list:
    """The runs that bring a workspace up to date: its recorded stacks, then its preset, the way each was applied. Until 2026-12-31 a
    folder with only a preset (every folder on the default one) was refused for want of a stack, and kept the pieces of its first day."""
    lines, record = [], repo / ".claude" / "preset.txt"
    if (repo / "config" / "stack.txt").is_file():
        lines.append(("applyGHM.py", str(repo)))
    named = record.read_text(encoding="utf-8", errors="replace").splitlines()[:1] if record.is_file() else []
    if named and named[0].strip():
        local = ["--local"] if (repo / ".claude" / "state" / "preset-local.json").is_file() else []
        lines.append(("presets/presetGHM.py", "apply", named[0].strip(), str(repo), *local))
    return lines


def update(argv: list, system: str | None = None, launch=None) -> int:
    """GithubMaster made current where it is kept, then each tracked workspace's recorded stacks and preset applied again.
    On Windows a package (not a clone) is updated by hand_off, after this ghm closes."""
    takes(argv, ("--after-package", "--no-apply"), folders=0)
    target = home()
    if "--after-package" in argv:
        pass                                                # the hand-off updated the package; apply with it
    elif (target / ".git").exists():
        print(f"updating the clone at {target}")
        if subprocess.run(["git", "-C", str(target), "pull", "--ff-only"]).returncode:
            raise SystemExit("STOPPED: git could not update the clone (local changes, or another branch). Nothing else was run.")
    else:
        uv = shutil.which("uv")
        listed = subprocess.run([uv, "tool", "list"], capture_output=True, text=True).stdout if uv else ""
        source = (DATA / "source.txt").read_text(encoding="utf-8").strip() if (DATA / "source.txt").is_file() else ""
        command = ([uv, "tool", "install", "--force", "--reinstall", source] if source else [uv, "tool", "upgrade", "githubmaster"]) \
            if "githubmaster" in listed else [sys.executable, "-m", "pip", "install", "--upgrade", source or "githubmaster"]
        if (system or os.name) == "nt":
            script = hand_off(command, argv, launch)
            print(f"updating the package after this ghm closes, in a new window ({script}): Windows cannot replace "
                  "a program while it runs. That window then brings every tracked workspace up to date.")
            return 0
        print("updating the package: " + " ".join(command))
        if subprocess.run(command).returncode:
            raise SystemExit("STOPPED: the package could not be updated. Nothing else was run.")
        fresh = shutil.which("ghm")
        if fresh and subprocess.run([fresh, "setup", "--force", "--quiet"]).returncode:
            raise SystemExit("STOPPED: the new version could not be put in place (ghm setup).")
    if "--no-apply" in argv:
        return 0
    bad = 0
    for repo in tracked():
        if not has_ghm(repo):
            print(f"skipped {repo}: no stack or preset recorded there")
            continue
        saved = backup(repo, [repo / ".claude" / "settings.json", repo / ".claude" / "settings.local.json",
                                *(repo / ".claude" / "hooks").glob("*.py")], "update")
        print(f"\n{repo}" + (f"  (settings and hooks saved in {saved})" if saved else ""))
        bad += any([run_tool(*line) for line in renewed(repo)])
    print("UPDATE OK" if not bad else f"UPDATE: {bad} workspace(s) stopped; each says why above")
    return 1 if bad else 0


def stand_ins(folder: Path) -> str:
    """PATH with a do-nothing stand-in, last, for each program the pieces run (rtk, graphify...). A piece's installer
    refuses when its program is missing, but only looks for it; a rehearsal must write what the real install wrote
    even on a PC that has since lost the program. A real program earlier on PATH still wins."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in ready_tool().PROGRAMS:
        if name in ("python", "git"):
            continue
        (folder / name).write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
        (folder / name).chmod(0o755)
        (folder / f"{name}.bat").write_text("@exit /b 0\r\n", encoding="utf-8")
    return os.environ.get("PATH", "") + os.pathsep + str(folder)


def rehearse(repo: Path, folder: Path, lent: set) -> str:
    """Apply what the workspace recorded to an empty folder, so what GithubMaster writes there is known exactly.
    Returns what a step that stopped said, '' when none did. A file of the owner's a piece had to read is lent to the
    folder and named in `lent`: it is not one GithubMaster wrote."""
    subprocess.run(["git", "init", "-q", str(folder)], capture_output=True, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
    said, steps = [], []
    if (repo / "config" / "stack.txt").is_file():
        (folder / "config").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / "config" / "stack.txt", folder / "config" / "stack.txt")
        steps.append([str(tool("applyGHM.py")), str(folder)])
    record = repo / ".claude" / "preset.txt"
    if record.is_file():
        steps.append([str(tool("presets/presetGHM.py")), "apply", (record.read_text(encoding="utf-8").split() or [""])[0], str(folder)])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as bin_dir:
        env = {**os.environ, "PATH": stand_ins(Path(bin_dir))}
        for step in steps:
            run = lambda env: subprocess.run([sys.executable, "-B", *step], capture_output=True, text=True, encoding="utf-8",  # noqa: E731, B023
                                             errors="replace", stdin=subprocess.DEVNULL, env=env, timeout=ALONE_TIMEOUT)
            try:
                done = run(env)
                if done.returncode and (repo / "README.md").is_file() and not (folder / "README.md").exists():
                    shutil.copyfile(repo / "README.md", folder / "README.md")      # recall.situate stops without one
                    lent.add("README.md")
                    done = run(env)
                if done.returncode:            # a stand-in some installer saw through (graphify.cloud asks for its mcp): with
                    done = run(None)           # the PC's own programs that piece waits and the rest is written (2026-12-26)
            except subprocess.TimeoutExpired:
                said.append(f"{Path(step[0]).name} was still running after {ALONE_TIMEOUT} seconds and was stopped")
                continue
            if done.returncode:
                said.append((done.stdout + done.stderr)[-400:])
    return "\n".join(said)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    except ValueError:
        return {}


def off_the_board(repo: Path) -> dict | None:
    """The settings.json this workspace would have with every hook of its switchboard back as a plain one (as `ghm
    context release` does, on a copy); None without a switchboard. Uninstall needs it (2026-12-26): a hook of the
    person's own that sat on the board was dropped with it, and a board made by `ghm context adopt`, which no stack
    records, stayed wired to the hooks uninstall had deleted, so a guard among them refused every call."""
    if not read_json(repo / ".claude" / "switchboard.json").get("slots"):
        return None
    sys.path.insert(0, str(home() / "loadout"))
    from settings_merge import piece
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name in ("settings.json", "switchboard.json"):
            if (repo / ".claude" / name).is_file():
                (Path(tmp) / ".claude").mkdir(exist_ok=True)
                shutil.copyfile(repo / ".claude" / name, Path(tmp) / ".claude" / name)
        piece(tool(BOARD_TOOL)).release(Path(tmp))
        return read_json(Path(tmp) / ".claude" / "settings.json")


def unwire(settings: dict, written: dict) -> tuple[dict, int]:
    """settings less what the rehearsal wrote: its hook groups (one hook spelled two ways is one hook, and a script of
    the same name in a folder of a person's own is another: settings_merge.respells), its permission rules, its env
    values and plugin switches where they still hold the value it wrote."""
    sys.path.insert(0, str(home() / "loadout"))
    from settings_merge import respells
    taken = 0
    theirs = [group for groups in written.get("hooks", {}).values() for group in groups]
    for event, groups in list(settings.get("hooks", {}).items()):
        kept = [group for group in groups if not any(respells(group, one) for one in theirs)]
        taken += len(groups) - len(kept)
        if kept:
            settings["hooks"][event] = kept
        else:
            del settings["hooks"][event]
    for kind, rules in written.get("permissions", {}).items():
        have = settings.get("permissions", {}).get(kind)
        if isinstance(have, list) and isinstance(rules, list):
            settings["permissions"][kind] = [rule for rule in have if rule not in rules]
            taken += len(have) - len(settings["permissions"][kind])
    for section in ("env", "enabledPlugins"):
        for key, value in written.get(section, {}).items():
            if settings.get(section, {}).get(key) == value:
                del settings[section][key]
                taken += 1
    for key, value in written.items():         # one setting on its own: outputStyle, statusLine, agent, autoCompactEnabled
        if key not in ("$schema", "hooks", "permissions", "env", "enabledPlugins") and settings.get(key) == value:
            del settings[key]                  # seven stacks left theirs behind until 2026-12-26
            taken += 1
    for section in ("hooks", "permissions", "env", "enabledPlugins"):
        if isinstance(settings.get(section), dict) and not any(settings[section].values()):
            del settings[section]
    return settings, taken


def drop_dead(settings: dict, gone: list) -> int:
    """Take out the hooks that run a file this uninstall deletes (repo-relative paths): a stack stopped half way leaves
    a hook that a later piece of the rehearsal takes over, so the rehearsal's settings no longer name it."""
    import re
    dead = [re.compile(r"(?<![\w./\\-])(?:[\"']?\$\{?CLAUDE_PROJECT_DIR\}?[\"']?/|\./)?" + re.escape(rel) + r"(?![\w.-])") for rel in gone]
    taken = 0
    for event, groups in list(settings.get("hooks", {}).items()):
        kept = []
        for group in groups:
            hooks = [h for h in group.get("hooks", []) if not any(d.search(str(h.get("command", "")).replace("\\", "/")) for d in dead)]
            taken += len(group.get("hooks", [])) - len(hooks)
            if hooks or not group.get("hooks"):
                kept.append({**group, "hooks": hooks} if hooks else group)
        if kept:
            settings["hooks"][event] = kept
        else:
            del settings["hooks"][event]
    if "hooks" in settings and not settings["hooks"]:
        del settings["hooks"]
    return taken


def uninstall(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm uninstall", description="Take GithubMaster out of a workspace, or off this PC.")
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--self", dest="whole", action="store_true", help="GithubMaster off this PC, each tracked workspace first")
    ap.add_argument("--yes", action="store_true", help="do it; without this, only show what would be done")
    given = ap.parse_args(argv)
    if given.whole:
        bad = sum(bool(take_out(repo, given.yes)) for repo in tracked() if repo.is_dir() and has_ghm(repo))
        if bad:
            raise SystemExit("STOPPED: a workspace could not be cleaned (above). GithubMaster stays on this PC.")
        if not given.yes:
            print(f"WOULD ALSO remove {DATA} and the file-manager entries. Nothing was changed: add --yes to do it.")
            return 0
        shell_integration(["remove"])
        if home() == DATA / "home":
            shutil.rmtree(DATA, ignore_errors=True)
        else:                              # a clone is the owner's own folder: only GithubMaster's notes about it go
            for name in ("workspaces.txt", "home.txt", "token", "source.txt"):
                (DATA / name).unlink(missing_ok=True)
        print("GithubMaster's files are off this PC. Last step, the command itself:\n  uv tool uninstall githubmaster"
              "\n  (or, if pip installed it: python -m pip uninstall githubmaster)")
        return 0
    if not given.repo:
        raise SystemExit("REFUSED: name the workspace: ghm uninstall <repo> [--yes], or ghm uninstall --self")
    return take_out(given.repo.resolve(), given.yes)


def empty_shell(repo: Path, path: Path) -> bool:
    """A settings file with nothing left in it but its frame, that git does not track: `uninstall` left two such behind
    in a folder that had neither before (2026-12-26). A tracked one stays, for its owner to see in the diff."""
    held = {key: value for key, value in read_json(path).items() if key != "$schema" and value not in ({}, [], None)}
    known = subprocess.run(["git", "-C", str(repo), "ls-files", "--error-unmatch", "--", path.relative_to(repo).as_posix()],
                           capture_output=True, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT).returncode == 0
    return not held and not known


ADDED_LINE = re.compile(rb"- `([^`]+)`: added by [^;`]+; that piece's docstring in GithubMaster says what it is\.\r?\n?")


def less_added(readme: Path) -> bytes:
    """A folder's README without the lines settings_merge.name_in_readme added for a file or folder that is gone, and
    without the blank line it put before each. Anything else in it is the owner's and stays, byte for byte."""
    out: list = []
    for line in readme.read_bytes().splitlines(keepends=True):
        named = ADDED_LINE.fullmatch(line)
        if not named or (readme.parent / named[1].decode("utf-8", "replace")).exists():
            out.append(line)
        elif len(out) > 1 and not out[-1].strip():
            out.pop()
    return b"".join(out)


def own_git_hooks(repo: Path) -> list:
    """The files settings_merge.git_hook wrote into the git folder: `uninstall` left them, and a push to main was still
    refused by a guard nobody could see (2026-12-26). A hook with a line of somebody's own in it is not in the list. Nor
    is anything from a linked worktree, whose hooks are the main checkout's."""
    gitdir = repo / ".git"
    if not gitdir.is_dir():                    # a linked worktree's .git is a file
        return []
    line = "# GithubMaster: runs the guard copied into the git folder."
    hooks = [path for path in sorted((gitdir / "hooks").glob("pre-*")) if path.is_file()
             and len(text := path.read_text(encoding="utf-8", errors="replace").splitlines()) == 4 and text[1].startswith(line)]
    return hooks + sorted((gitdir / "ghm-githooks").glob("*.py"))


def take_out(repo: Path, really: bool) -> int:
    """One workspace: rehearse, then take out what the rehearsal wrote and nothing else (the docstring)."""
    if not has_ghm(repo):
        print(f"{repo}: GithubMaster recorded nothing here (no config/stack.txt, no .claude/preset.txt). Nothing to do.")
        return 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp) / repo.name
        folder.mkdir()
        lent: set = set()
        trouble = rehearse(repo, folder, lent)
        # a git hook names its script by the whole path, so the rehearsal's copy names the rehearsal's folder
        here, there = folder.resolve().as_posix().encode(), repo.resolve().as_posix().encode()
        written = {path.relative_to(folder).as_posix(): path.read_bytes().replace(here, there) for path in folder.rglob("*")
                   if path.is_file() and ".git" not in path.relative_to(folder).parts and path.relative_to(folder).as_posix() not in lent}
        settings_written = {name: read_json(folder / name) for name in (".claude/settings.json", ".claude/settings.local.json")}
        settings_written[".claude/settings.json"] = off_the_board(folder) or settings_written[".claude/settings.json"]
        mcp_written = read_json(folder / ".mcp.json").get("mcpServers", {})
        hooks_path = subprocess.run(["git", "-C", str(folder), "config", "--get", "core.hooksPath"], capture_output=True,
                                    text=True, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT).stdout.strip()
    delete, edit, kept, changes = [], {}, [], []
    plain = off_the_board(repo)
    board = [repo / ".claude" / name for name in ("hooks/switchboard.py", "switchboard.json")] if plain is not None else []
    delete += [path for path in board if path.is_file()]
    for rel, content in sorted(written.items()):
        path = repo / rel
        if rel in settings_written or rel == ".mcp.json" or not path.is_file() or path in delete:
            continue
        if rel in ("config/stack.txt", ".claude/preset.txt") or path.read_bytes() == content:
            delete.append(path)
        elif rel in LISTS:
            theirs = set(content.decode("utf-8", "replace").splitlines())
            lines = path.read_text(encoding="utf-8").splitlines()
            edit[path] = "".join(line + "\n" for line in lines if line not in theirs or not line.strip())
            changes.append(f"lines GithubMaster added taken out of {rel}")
        else:
            kept.append(rel)
    for name, wrote in settings_written.items():
        path = repo / name
        if path.is_file():
            back = plain if name == ".claude/settings.json" else None       # its hooks plain again: the board goes
            settings, taken = unwire(read_json(path) if back is None else back, wrote)
            taken += drop_dead(settings, [p.relative_to(repo).as_posix() for p in delete])
            if taken or back is not None:
                edit[path] = json.dumps(settings, indent=2) + "\n"
                changes.append(f"{taken} hook groups, rules and settings GithubMaster wrote taken out of {name}")
    if mcp_written and (repo / ".mcp.json").is_file():
        servers = read_json(repo / ".mcp.json")
        gone = [key for key in mcp_written if key in servers.get("mcpServers", {})]
        for key in gone:
            del servers["mcpServers"][key]
        if gone:
            edit[repo / ".mcp.json"] = json.dumps(servers, indent=2) + "\n"
            changes.append(f"MCP servers {', '.join(gone)} taken out of .mcp.json")
    delete += own_git_hooks(repo)
    print(f"{repo}:")
    print("".join(f"  delete  {path.relative_to(repo).as_posix()}\n" for path in delete), end="")
    print("".join(f"  edit    {line}\n" for line in changes), end="")
    print("".join(f"  keep    {rel} (changed since GithubMaster wrote it: yours to look at)\n" for rel in kept), end="")
    listed = [readme for readme in sorted({parent / "README.md" for path in delete if ".git" not in path.relative_to(repo).parts
                                           for parent in path.parents if parent == repo or repo in parent.parents})
              if readme.is_file() and readme not in delete and any(ADDED_LINE.fullmatch(line) for line in readme.read_bytes().splitlines(keepends=True))]
    print("".join(f"  edit    the lines for what goes taken out of {path.relative_to(repo).as_posix()}\n" for path in listed), end="")
    if hooks_path:
        print(f"  git     core.hooksPath ({hooks_path}) unset")
    if trouble:
        print(f"  note    the rehearsal stopped early, so some pieces may be left: {trouble.strip()[:300]}")
    if not really:
        print("WOULD DO the above. Nothing was changed: add --yes to do it.")
        return 0
    saved = backup(repo, delete + list(edit) + listed, "uninstall")
    for path in delete:
        path.unlink()
    for path, text in edit.items():
        path.write_text(text, encoding="utf-8")
    shells = [path for path in edit if path.suffix == ".json" and empty_shell(repo, path)]
    for path in shells:                        # a file GithubMaster made, with nothing of anybody's left in it
        path.unlink()
    if hooks_path and subprocess.run(["git", "-C", str(repo), "config", "--get", "core.hooksPath"], capture_output=True,
                                     text=True, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT).stdout.strip() == hooks_path:
        subprocess.run(["git", "-C", str(repo), "config", "--unset", "core.hooksPath"], stdin=subprocess.DEVNULL,
                       timeout=GIT_TIMEOUT)
    for path in sorted({p.parent for p in delete + shells}, key=lambda p: len(p.parts), reverse=True):
        while path not in (repo, repo / ".git" / "hooks") and path.is_dir() and not any(path.iterdir()):
            path.rmdir()
            path = path.parent
    for path in listed:
        path.write_bytes(less_added(path))
    untrack(repo)
    print(f"UNINSTALLED from {repo}." + (f" Everything changed is saved in {saved}" if saved else ""))
    return 0


# ---------------------------------------------------------------- the dashboard (ghm serve)

def token() -> str:
    """The dashboard's key: made once, kept in ~/.githubmaster/token, sent with every API call."""
    path = DATA / "token"
    if not path.is_file():
        DATA.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_urlsafe(18), encoding="utf-8")
        if os.name != "nt":
            path.chmod(0o600)
    return path.read_text(encoding="utf-8").strip()


def serve(argv: list) -> int:
    """apps/ui at / and the api at /api/<name>; POST /api/run runs one of SERVED. Every /api call needs the token."""
    import http.server
    import socket
    import urllib.parse

    ap = argparse.ArgumentParser(prog="ghm serve")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--lan", action="store_true", help="reachable from a phone on the same network (needs the token)")
    given = ap.parse_args(argv)
    ui, key = home() / "apps" / "ui", token()
    if not ui.is_dir():
        raise SystemExit(f"REFUSED: the dashboard is not in {ui}. Run: ghm update")

    class Door(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json",
                          ".svg": "image/svg+xml", ".js": "text/javascript", ".css": "text/css"}

        timeout = 30                          # a client that stops sending frees its thread; a request line, headers or body

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ui), **kwargs)

        def end_headers(self):                # the service worker and the page are never kept stale by the browser
            if self.path.split("?")[0] in ("/", "/index.html", "/sw.js"):
                self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        # quiet: the terminal shows the address, not every request. http.server names this method; bound, not defined
        log_message = staticmethod(lambda *_: None)

        def answer(self, code: int, body: object) -> None:
            data = json.dumps(body, default=str).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def allowed(self, query: dict) -> bool:
            given_key = self.headers.get("X-GHM-Token") or (query.get("token") or [""])[0]
            return secrets.compare_digest(given_key.encode("utf-8", "replace"), key.encode("utf-8"))   # bytes: a non-ASCII str raises

        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            if not url.path.startswith("/api/"):
                return super().do_GET()
            query = urllib.parse.parse_qs(url.query)
            if not self.allowed(query):
                return self.answer(401, {"error": "the token is missing or wrong: open the address ghm serve printed"})
            try:
                self.answer(200, api(url.path[5:], query.get("arg", [])))
            except (Exception, SystemExit) as error:
                self.answer(400, {"error": str(error)})

        def run_served(self):
            """POST: one of SERVED, run as ghm would."""
            url = urllib.parse.urlparse(self.path)
            if url.path != "/api/run":
                return self.answer(404, {"error": "not found"})
            if not self.allowed(urllib.parse.parse_qs(url.query)):
                return self.answer(401, {"error": "the token is missing or wrong"})
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 <= size <= 65536:          # a command line is short; a bigger or negative length is refused unread
                    return self.answer(413, {"error": "the request body is too large"})
                words = json.loads(self.rfile.read(size) or b"{}").get("args", [])
            except (ValueError, AttributeError, OSError):
                words = []
            if not isinstance(words, list) or not words or words[0] not in SERVED or not all(isinstance(w, str) for w in words):
                return self.answer(400, {"error": f"the dashboard may run only: {', '.join(sorted(SERVED))}"})
            done = subprocess.run([sys.executable, "-B", str(LOADOUT / "ghmGHM.py"), *words], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=3600)
            self.answer(200, {"code": done.returncode, "output": done.stdout + done.stderr})

        do_POST = run_served                  # the name http.server calls for a POST

    server = http.server.ThreadingHTTPServer(("0.0.0.0" if given.lan else "127.0.0.1", given.port), Door)
    where = "127.0.0.1"
    if given.lan:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            try:
                probe.connect(("10.255.255.255", 1))           # no packet is sent: it only picks this PC's LAN address
                where = probe.getsockname()[0]
            except OSError:
                pass
        print("LAN mode: anyone on this network who has the address below can run GithubMaster here. Keep it private.")
    print(f"GithubMaster dashboard: http://{where}:{given.port}/?token={key}\nCtrl+C stops it.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


# ---------------------------------------------------------------- the file managers, setup

def ghm_command() -> list[str]:
    """How another program starts ghm on this PC: `ghm` on PATH, else this python and home's ghmGHM.py."""
    found = shutil.which("ghm")
    return [found] if found else [sys.executable, str(tool("ghmGHM.py"))]


def shell_integration(argv: list) -> int:
    """`Make GHM workspace` on a folder: Explorer (the registry, this user only), Finder (an app osacompile makes in
    ~/Applications: drop a folder on it, or put it in Finder's toolbar), Nautilus, Nemo and Dolphin (their per-user
    script folders). Each opens a terminal running `ghm init <that folder>`. remove takes every one of them out."""
    action = (argv or ["install"])[0]
    if action not in ("install", "remove"):
        print("REFUSED: ghm shell-integration [install|remove]")
        return 2
    command = subprocess.list2cmdline(ghm_command()) if os.name == "nt" else shlex.join(ghm_command())
    label, done = "Make GHM workspace", []
    if os.name == "nt":
        import winreg
        for base in (r"Software\Classes\Directory\shell\GithubMaster", r"Software\Classes\Directory\Background\shell\GithubMaster"):
            target = "%V" if "Background" in base else "%1"
            if action == "remove":
                for sub in (base + r"\command", base):
                    try:
                        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
                    except OSError:
                        pass
                continue
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base) as key:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, label)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + r"\command") as key:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, f'cmd.exe /k {command} init "{target}"')
        done.append("Explorer: right-click a folder, or inside one (Windows 11: Show more options)")
    elif sys.platform == "darwin":
        app = Path.home() / "Applications" / f"{label}.app"
        if action == "remove":
            shutil.rmtree(app, ignore_errors=True)
        elif shutil.which("osacompile"):
            run = f'tell application "Terminal" to do script "{command} init " & quoted form of '
            script = (f"on open dropped\nrepeat with one in dropped\n{run}POSIX path of one\nend repeat\n"
                      'activate application "Terminal"\nend open\n'
                      'on run\ntell application "Finder" to set here to POSIX path of (target of front window as alias)\n'
                      f'{run}here\nactivate application "Terminal"\nend run\n')
            app.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["osacompile", "-o", str(app), "-e", script], check=True)
            done.append(f"Finder: {app} (drop a folder on it, or Cmd-drag it into a Finder window's toolbar)")
    else:
        opener = ('for t in x-terminal-emulator gnome-terminal konsole xfce4-terminal xterm; do command -v "$t" >/dev/null && break; '
                  f'done\n[ "$t" = gnome-terminal ] && exec "$t" -- {command} init "$d"\nexec "$t" -e {command} init "$d"\n')
        files = {
            Path.home() / ".local/share/nautilus/scripts" / label:
                '#!/bin/sh\nd="$(printf %s "$NAUTILUS_SCRIPT_SELECTED_FILE_PATHS" | head -n 1)"\n[ -d "$d" ] || d="$(pwd)"\n' + opener,
            Path.home() / ".local/share/nemo/actions/githubmaster.nemo_action":
                f"[Nemo Action]\nName={label}\nExec=sh -c 'd=\"%F\"; {opener.replace(chr(10), '; ')}'\nSelection=any\nExtensions=dir;\n",
            Path.home() / ".local/share/kio/servicemenus/githubmaster.desktop":
                "[Desktop Entry]\nType=Service\nMimeType=inode/directory;\nActions=ghm;\nX-KDE-ServiceTypes=KonqPopupMenu/Plugin\n\n"
                f"[Desktop Action ghm]\nName={label}\nExec=konsole -e {command} init %f\n",
        }
        for path, text in files.items():
            if action == "remove":
                path.unlink(missing_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            path.chmod(0o755)
            done.append(str(path))
    print("taken out of the file managers" if action == "remove" else "\n".join(["added:", *("  " + line for line in done)]))
    return 0


def python_ok(name: str = "python") -> str:
    """'' when `python` (what every hook runs) is a real python 3.11 or newer, else what is wrong."""
    found = shutil.which(name)
    if not found:
        return f"`{name}` is not on PATH, and every hook runs `{name}`"
    done = subprocess.run([found, "-c", "import sys; print(sys.version_info >= (3, 11))"], capture_output=True, text=True)
    return "" if done.stdout.strip() == "True" else f"`{name}` at {found} is not python 3.11 or newer (a Store stub, or too old)"


def setup(argv: list) -> int:
    """What the installers run after the package is in: home put in place (or pointed at a clone with --link),
    python checked, and what to type next."""
    quiet = "--quiet" in argv
    if "--link" in argv:
        DATA.mkdir(parents=True, exist_ok=True)
        (DATA / "home.txt").write_text(SOURCE.as_posix() + "\n", encoding="utf-8")
    if "--source" in argv and argv.index("--source") + 1 < len(argv):
        DATA.mkdir(parents=True, exist_ok=True)
        (DATA / "source.txt").write_text(argv[argv.index("--source") + 1] + "\n", encoding="utf-8")
    target = keep_home(force="--force" in argv)
    wrong = python_ok()
    if not quiet:
        print(f"GithubMaster {__version__} is kept at {target}")
        print(f"  ! {wrong}. Fix: uv python install 3.12 --default   (then open a new terminal)" if wrong else "  python: ready")
        print("Next:\n  ghm init            set up a folder, step by step\n  ghm ready --all     the programs the pieces run")
    return 1 if wrong and "--strict" in argv else 0


# ---------------------------------------------------------------- the brief
# Max's usage atlas (2026-10-31, 16 days): prompts of 6-20 characters averaged 500k weighted tokens, briefs of
# 2k-10k averaged 346k with fewer replies; "fix it" cost 1.87M a time. Effort is set first because a switch in
# the middle of a conversation re-reads it uncached; right after /clear it costs nothing.
BRIEF = """\
1. /clear              one task per session: start each task fresh
2. /effort medium      or high for a bug hunt, a design, a change across files. Set it now, never mid-task
3. Paste and fill in:

Goal: <one sentence: what should be different when this is done>
Done when: <the check that proves it: a test, a command and its output, a file>
Where: <the files or folder, if you know them; else "find it with the graph">
Don't: <what not to touch, change or try>
Then: <commit and push | open a draft PR | only tell me>
Stuck: <name the one thing that blocks the Done check, then stop and ask; never guess past it>
"""


# ---------------------------------------------------------------- the door

def here() -> Path:
    """The workspace a command typed with no folder means: this folder, or the nearest one above it GHM was applied to."""
    at = Path.cwd().resolve()
    return next((folder for folder in (at, *at.parents) if has_ghm(folder)), at)


def recorded_preset(repo: Path) -> list[str]:
    """The `ghm preset apply` words that put a preset-only workspace's recorded preset back: [] when the workspace
    records a stack (config/stack.txt: `ghm apply` is its update) or no preset. A preset applied --local (its record
    .claude/state/preset-local.json, presetGHM.RECORD) is applied --local again, so nothing git sees is written."""
    repo, record = Path(repo), Path(repo) / ".claude" / "preset.txt"
    if (repo / "config" / "stack.txt").is_file() or not record.is_file():
        return []
    name = (record.read_text(encoding="utf-8", errors="replace").split() or [""])[0]
    if not re.fullmatch(r"[\w.+-]+", name) or not any((home() / "loadout" / "presets").rglob(f"{name}.json")):
        return []                                     # no such preset: the doctor's `preset` fault says so
    return ["apply", name, repo.as_posix(), *(["--local"] if (repo / ".claude" / "state" / "preset-local.json").is_file() else [])]


def said(command: str, repo: Path) -> str:
    """A doctor's remedy as a person types it here: the folder left out when it is the one they stand in. In a
    workspace that records only a preset, `ghm apply` has no stack to apply: its remedy is the preset applied again."""
    words = recorded_preset(repo)
    if words and "ghm apply {ws}" in command:
        command = command.replace("ghm apply {ws}", "ghm preset " + shlex.join(words[:2]) + f' "{repo.as_posix()}"'
                                  + (" --local" if words[3:] else ""))
    return command.replace(" {ws}", "" if repo == here() else f' "{repo.as_posix()}"')


def standing(repo: Path) -> dict:
    """How one folder stands, as bare `ghm` says it and `ghm api here` prints it: the two read this, so a person and
    a program are told the same thing. `next` is the one command to run now ("" when nothing is wrong); each fault
    carries what mends it and whether `ghm fix` does that itself (doctorGHM.MEND)."""
    out = {"path": repo.as_posix(), "workspace": has_ghm(repo), "stacks": [], "preset": None, "alive": False,
           "faults": [], "missing_programs": [], "next": "", "next_why": ""}
    if not out["workspace"]:
        out["next"], out["next_why"] = said("ghm go {ws}", repo), "the stack that fits this folder, applied; `--plan` only shows it"
        return out
    apply, doctor, ready, _ = own_tools()
    try:
        out["stacks"], found = apply.chosen(repo)[0], doctor.faults(repo)
        out["missing_programs"] = sorted(ready.missing(ready.workspace(repo)))
    except (Exception, SystemExit) as error:
        found = [f"doctor      could not examine this workspace: {type(error).__name__}: {error}"]
    record = repo / ".claude" / "preset.txt"
    out["preset"] = (record.read_text(encoding="utf-8").split() or [None])[0] if record.is_file() else None
    out["faults"] = [{"line": line, "kind": line[:12].strip(), "fix_does_it": doctor.remedy(line, repo)[0],
                      "remedy": said(doctor.remedy(line, repo)[1], repo)} for line in found]
    out["alive"] = not found
    if any(fault["fix_does_it"] for fault in out["faults"]):
        out["next"], out["next_why"] = said("ghm fix {ws}", repo), "repairs what it can, then says what is left"
    elif found:
        out["next"] = doctor.first_step([(fault["line"], fault["remedy"]) for fault in out["faults"]])
        out["next_why"] = "one fault's remedy: a person's to do"
    elif out["missing_programs"]:
        out["next"], out["next_why"] = said("ghm ready {ws} --install-tools", repo), "programs its pieces run are not installed"
    return out


def commands() -> list:
    """Every ghm command as CONTRACT.md's tables state it, one object each: what you give, what you get, what it
    writes, its exit codes, and the surface case that proves the row. CONTRACT.md is the one list (the bench holds
    it true), so this reads it and keeps no second one."""
    page, out, heads, section = home() / "CONTRACT.md", [], [], ""
    for line in page.read_text(encoding="utf-8").splitlines() if page.is_file() else []:
        if line.startswith("## "):
            section, heads = line[3:].strip(), []
            continue
        cells = [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))] if line.startswith("|") else []
        if not cells or set(cells[0]) <= set("-: "):
            continue
        if not heads:
            heads = [cell.lower() for cell in cells]
            continue
        row = dict(zip(heads, cells))
        out.append({"command": row.get("command", "").replace("`", ""), "changes_files": section.startswith("Writes"),
                    "pinned": not section.startswith("Not tested"), **{key: row[key] for key in heads[1:] if row.get(key)}})
    return out


def verbs_of(row: dict) -> set:
    """The words after each `ghm` in a contract row's command: `ghm track <ws> / ghm untrack <ws>` is both."""
    return set(re.findall(r"\bghm ([a-z][\w-]*)", row["command"]))


HELP_WIDTH = 120     # the longest line `ghm help` prints: a row's gist is cut to fit, its command never


def help_text(words: list) -> tuple[str, int]:
    """`ghm help [<command>]`, made from CONTRACT.md's rows (commands()), so the help and the page cannot disagree: the
    page is the one list, and the bench holds it true. Bare: every row on one line, its command and what you get, by
    the page's sections. With words (`fix`, `api here`): each row whose command starts with them, or, for one word, each
    row that word is a command of (`ghm track <ws> / ghm untrack <ws>`), whole. No page (a package that lost it): the
    docstring's list, said as such, and `ghm setup --force` to put the page back."""
    rows = commands()
    if not rows:
        return (__doc__.split("\n\nWhere GithubMaster lives")[0] + "\n\n(CONTRACT.md is missing, so this is the code's own "
                "list: `ghm setup --force` puts the page back)\n", 0)
    if words:
        mine = [row for row in rows if row["command"].split()[1:1 + len(words)] == words] \
            or ([row for row in rows if words[0] in verbs_of(row)] if len(words) == 1 else [])
        if not mine:
            return (f"REFUSED: CONTRACT.md has no command starting `ghm {' '.join(words)}`. Every command: ghm help\n", 1)
        return "".join(f"{row['command']}\n" + "".join(f"  {key}: {value}\n" for key, value in row.items()
                                                       if key not in ("command", "changes_files", "pinned"))
                       + f"  changes files: {'yes' if row['changes_files'] else 'no'}\n" for row in mine), 0
    out, section = [], None
    for row in rows:
        kind = "writes: changes files" if row["changes_files"] else "read-only: changes nothing" if row["pinned"] else \
               "not run by the surface test (network, a question, the PC itself, slow)"
        if kind != section:
            out += ([""] if section else []) + [kind]
            section = kind
        gist = re.split(r"(?<=[^.])\. |; ", (row.get("you get") or "").replace("`", ""))[0]
        line = f"  {row['command']:<36}  "
        if len(line) > 40:                  # a long command keeps its words: what you get goes under it
            out.append(line.rstrip())
            line = " " * 40
        room = HELP_WIDTH - len(line)
        out.append(line + (gist if len(gist) <= room else gist[:room - 3].rstrip() + "..."))
    out += ["", "one command whole: ghm help <command>.  As JSON: ghm help --json.  Any command with --json: one JSON document.",
            "The page they come from: ghm contract"]
    return "\n".join(out) + "\n", 0


NATIVE_JSON = {"tune", "fit", "sync"}            # these print their own JSON for --json (CONTRACT.md says so)
NO_JSON = {"serve": "stays running", "workbench": "stays running", "mcp": "stays running and speaks JSON-RPC on stdio already",
           "console": "is a prompt to stay in", "shell-integration": "changes the PC's file managers; run it without --json"}


def enveloped(argv: list, wrap: bool = False) -> int:
    """Any command as one JSON document, so a program or an agent reads `ok`, `exit`, `answer`, `verdict` and `next`, and
    never parses prose. A command that baton/stations.txt knows how to read has an `answer` (clear, found, unsure or
    broke) and the line that says it as its `verdict`; for any other, that is the last line that is no `next:` hint. Until
    2026-12-24 it was the last line whatever it said, so a broken workspace's verdict was `next: ghm fix ...`. Two ways to ask:
    `ghm --json <command...>` (wrap): the command run as it is, always in the envelope;
    `ghm <command> ... --json`: its own JSON where it has one (`api`, `tune`, `fit`, `sync`, `context show|rent`, `chain
    run`; bare `ghm` is `api here`, `help` and `contract` are `api commands`, `version` and `where` give one key), else
    the envelope. The envelope: {"command", "exit", "ok", "answer", "verdict", "lines", "errors", "next", "contract"}, and "data"
    when the command printed JSON itself. `next` is the command its last `next:` line names, `contract` the CONTRACT.md
    rows of its word. The command runs alone (no stdin, so nothing can wait for an answer). The lines are the words a
    person reads, never a second version of them, so a program and a person cannot be told two things."""
    rest = list(argv) if wrap else [arg for arg in argv if arg != "--json"]
    word = rest[0] if rest else ""
    if word in NO_JSON:
        told = f"REFUSED: ghm {word} {NO_JSON[word]}: there is no one JSON document to give"
        print(json.dumps({"command": ["ghm", *rest], "exit": 1, "ok": False, "answer": "broke", "verdict": told, "lines": [], "errors": [],
                          "error": told.removeprefix("REFUSED: "), "usage": f"ghm {word} (without --json)"}))
        return 1
    if not wrap and word in ("", "help", "contract", "version", "where") and len(rest) <= 1:
        answer = {"": lambda: standing(here()), "help": commands, "contract": commands,
                  "version": lambda: {"version": __version__}, "where": lambda: {"home": home().as_posix()}}[word]()
        print(json.dumps(answer, default=str))
        return 0
    try:
        done = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), *rest], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=ALONE_TIMEOUT,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        code, stdout, errors = done.returncode, done.stdout, done.stderr.splitlines()
    except subprocess.TimeoutExpired:
        code, stdout, errors = 124, "", [f"STOPPED: still running after {ALONE_TIMEOUT} seconds with nobody to answer it"]
    lines = stdout.splitlines()
    said = [line for line in lines + (errors if code else []) if line.strip()]
    told = [line.split("next:", 1)[1].strip() for line in lines if line.lstrip().startswith("next:")]
    sys.path.insert(0, str(home() / "loadout"))
    import batonGHM
    known = batonGHM.answer_for(rest, code, stdout, "\n".join(errors))
    last = next((line for line in reversed(said) if not line.lstrip().startswith("next:")), said[-1] if said else "")
    out = {"command": ["ghm", *rest], "exit": code, "ok": code == 0, "answer": known["verdict"] if known else None,
           "verdict": known["say"] if known else last.strip(),
           "lines": lines, "errors": errors, "next": re.split(r"\s{2,}\(", told[-1])[0] if told else "",
           "contract": [row["command"] for row in commands() if word in verbs_of(row)]}
    try:
        out["data"] = json.loads(stdout)
    except ValueError:
        pass
    print(json.dumps(out))
    return code


def wants_json(argv: list) -> bool:
    """Whether `--json` is asked of ghm itself, not handed to a command that prints its own JSON for it."""
    if "--json" not in argv or argv[:1] == ["api"] or (argv[:1] and argv[0] in NATIVE_JSON):
        return False
    if argv[:1] == ["context"] and (argv[1:2] in (["show"], ["rent"]) or len([a for a in argv if a != "--json"]) == 1):
        return False
    return argv[:2] != ["chain", "run"]


OWN_WORDS = 'or say it in your own words: ghm "it keeps forgetting what we decided"'


def status() -> int:
    """Bare `ghm`: where you are, what is wrong, and the one command to run next. Until 2026-12-18 it printed the menu
    of every command (`ghm help` still does), which answers "what is there?" and never "what now?"."""
    repo = here()
    now = standing(repo)
    if not now["workspace"]:
        known = [path for path in tracked() if path.is_dir()]
        print(f"{repo.as_posix()}: not a GHM workspace" + (f" ({len(known)} tracked on this PC: ghm list)" if known else ""))
        print(f"next: {now['next']}          ({now['next_why']})")
        print("every command: ghm help")
        print(OWN_WORDS)
        return 0
    found, lacking = [fault["line"] for fault in now["faults"]], now["missing_programs"]
    print(f"{repo.as_posix()}: " + "; ".join(part for part in (now["stacks"] and "stack " + ", ".join(now["stacks"]),
                                                               now["preset"] and "preset " + now["preset"]) if part))
    if found:
        print(f"{len(found)} fault{'s' if len(found) > 1 else ''}:")
        print("".join(f"    {line}\n" for line in found[:5]) + (f"    ... {len(found) - 5} more: ghm doctor\n" if len(found) > 5 else ""), end="")
        print(f"next: {now['next']}" + ("          (repairs what it can, then says what is left)" if now["next"].startswith("ghm fix") else ""))
    elif lacking:
        print(f"alive, but {len(lacking)} program{'s' if len(lacking) > 1 else ''} its pieces run {'are' if len(lacking) > 1 else 'is'} "
              f"not installed: {', '.join(lacking)}")
        print(f"next: {now['next']}")
    else:
        print("alive: every piece is present, current and running")
        print("next: nothing to repair. `ghm brief` is the brief to fill in before a task; "
              + said("`ghm usage {ws}`", repo) + " what its sessions spent")
    if held := own_tools()[1].held_jobs(repo):
        print(held)
    print("every command: ghm help")
    print(OWN_WORDS)
    return 1 if found else 0


PLAN_FLAGS = ("--plan", "--dry-run")


def fix(argv: list) -> int:
    """`ghm fix [<ws>] [--plan]`: the doctor's faults repaired. The doctor says what is wrong and changes nothing; this
    does what its lines used to tell a person to do: the carried hook copies put back or taken out (the doctor's own
    start repairs), then the recorded stack applied again when a fault is one apply mends (doctorGHM.MEND). What only
    a person can decide (a hook copy edited in the workspace, a program to install, a settings key named twice) is
    left, each with its command. A workspace with a preset and no stack has its recorded preset applied again instead
    (recorded_preset; until 2026-12-18 it got only the doctor's own repairs). --plan (or --dry-run) shows the same and
    writes nothing."""
    takes(argv, PLAN_FLAGS)
    plan = any(arg in PLAN_FLAGS for arg in argv)
    folders = [arg for arg in argv if not arg.startswith("-")]
    repo = Path(folders[0]).resolve() if folders else here()
    apply, doctor, _, _ = own_tools()
    before = doctor.faults(repo)
    if not before:
        print(f"{repo.as_posix()}: alive\nNOTHING TO FIX")
        return 0
    lines = lambda found: "".join(f"    {line}\n        {'fix does' if doctor.remedy(line, repo)[0] else 'yours'}: "  # noqa: E731
                                  f"{said(doctor.remedy(line, repo)[1], repo)}\n" for line in found)
    if plan:
        print(f"{repo.as_posix()}: {len(before)} fault{'s' if len(before) > 1 else ''}\n{lines(before)}PLAN ONLY: nothing was changed")
        return 0
    did = [f"put back {name} from GithubMaster" for name in doctor.refresh(repo)]
    did += [f"took out {name}: nothing here runs it" for name in doctor.unserved(repo)]
    did += [f"took the twin hook {name} out of .claude/settings.local.json" for name in doctor.untwin(repo)]
    again = (["applyGHM.py", str(repo)], "stack") if apply.chosen(repo)[0] else \
            (["presets/presetGHM.py", *recorded_preset(repo)], "preset") if recorded_preset(repo) else None
    if any(doctor.remedy(line, repo)[0] for line in doctor.faults(repo)) and again:
        done = subprocess.run([sys.executable, "-B", str(tool(again[0][0])), *again[0][1:]], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=ALONE_TIMEOUT)
        last = ((done.stdout if not done.returncode else done.stderr or done.stdout).strip().splitlines() or ["no output"])[-1]
        did.append(f"applied the recorded {again[1]} again: {last}")
    after = doctor.faults(repo)
    print(f"{repo.as_posix()}: {len(before)} fault{'s' if len(before) > 1 else ''}, {len(before) - len([f for f in after if f in before])} fixed")
    print("".join(f"    {line}\n" for line in did), end="")
    if after:
        print(f"{lines(after)}NOT ALIVE: {len(after)} left, each with its command above")
        return 1
    print("FIXED: alive")
    return 0


def go(argv: list) -> int:
    """`ghm go [<folder>] [--plan]`: a folder made a workspace with no question asked. `ghm fit` reads the folder and
    names the stacks that fit it, `ghm apply` installs them, and the last lines are the undo and what to do next.
    `ghm init` is the same with questions. A folder that is a workspace already gets `ghm fix`: go is safe to repeat."""
    takes(argv, PLAN_FLAGS)
    plan = any(arg in PLAN_FLAGS for arg in argv)
    folders = [arg for arg in argv if not arg.startswith("-")]
    repo = Path(folders[0]).expanduser().resolve() if folders else Path.cwd().resolve()
    if not repo.is_dir():
        print(f"REFUSED: {repo.as_posix()} is not a folder. A new one: ghm new seed <folder> --purpose \"<one sentence>\"")
        return 1
    if has_ghm(repo):
        print(f"{repo.as_posix()} is a GHM workspace already: checking it instead")
        return fix([str(repo), *(["--plan"] if plan else [])])
    fit = home() / "workshop" / "bench" / "fitGHM.py"
    read = subprocess.run([sys.executable, "-B", str(fit), str(repo), "--json"], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", stdin=subprocess.DEVNULL, timeout=ALONE_TIMEOUT) if fit.is_file() else None
    try:
        picks = [(row["stack"], row["why"]) for row in json.loads(read.stdout)["stacks"]]
    except (AttributeError, ValueError, KeyError, TypeError):
        picks = [("frugal", "the conservative default (the folder could not be read for a closer fit)")]
    print(f"{repo.as_posix()}: fits")
    print("".join(f"    {stack:<9} {why}\n" for stack, why in picks), end="")
    sys.stdout.flush()
    names = [stack for stack, _ in picks]
    code = run_tool("applyGHM.py", str(repo), *names, *(["--plan"] if plan else []), alone=True)
    if plan:
        print("to do it: " + said("ghm go {ws}", repo))
    elif code:
        print(f"NOT SET UP: the lines above say why. Programs its pieces run: ghm ready \"{repo.as_posix()}\" --install-tools")
    else:
        track(repo)
        print(f"undo: ghm uninstall \"{repo.as_posix()}\" --yes   (takes out only what this wrote; a backup is kept)")
        print("next: start a session in the folder. `ghm` there says how it stands")
    return code


BOARD_TOOL = "kits/limit/switchboard/switchboard.base/switchboard.py"


WORTH_MARGIN = 0.10   # retireGHM simplify's margin: without the piece is "no worse" when RIGHT and at most 10% dearer
WORDS = ("SIMPLIFY", "KEEP", "MORE RUNS")      # retireGHM.simplify()'s verdicts, in its own order


def hook_piece(command: str, shipped: dict) -> str:
    """The GHM piece a hook command runs (the folder with the install.py above its script), "" when none: a hook of
    the workspace's own, or a GHM tool that is not a piece (doctorGHM.py --start). `shipped` is doctorGHM.SHIPPED."""
    for name in re.findall(r"[\w.-]+\.py", command or ""):
        source = shipped.get(Path(name).name)
        folder = next((up for up in (source.parents if source else []) if (up / "install.py").is_file()), None)
        if folder:
            return folder.name
    return ""


def bench_worth(pieces: set, holders: dict, margin: float = WORTH_MARGIN) -> dict:
    """What the bench measured each piece is worth: per piece {verdict, arms, needs}. The measurement is retireGHM's
    simplify test (Fishtest's simplification SPRT) of each `<preset>~<piece>` leave-one-out arm usage.txt holds against
    its `<preset>`: SIMPLIFY (no worse without it), KEEP, MORE RUNS. It reads rows the bench already has (no run, no
    token): ~3 s for every arm on 2026-12-18 (retireGHM simplify --all: 3.4 s CPU, 14 arms), where rent() and odds(),
    which judge cost alone, took 30 s. `holders` is {piece: [presets naming it]}, for the arm a piece never had.
    No bench (a package without workshop/bench/usage.d): every piece UNMEASURED, and `needs` says so."""
    bench = home() / "workshop" / "bench"
    out = {piece: {"verdict": "UNMEASURED", "arms": [], "needs": ""} for piece in pieces if piece}
    rows = []
    if out and (bench / "retireGHM.py").is_file() and ((bench / "usage.d").is_dir() or (bench / "usage.txt").is_file()):
        import importlib.util
        sys.path.insert(0, str(bench))
        spec = importlib.util.spec_from_file_location("retire_for_tune", bench / "retireGHM.py")
        retire = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(retire)
        from nextGHM import graded
        from powerGHM import measured_cvs
        rows = graded(bench / "usage.txt")
        cvs = measured_cvs(rows)
        arms = {row["arm"] for row in rows if row.get("arm")}
        for arm in sorted(arms):
            preset, _, piece = arm.partition("~")
            if piece in out and "~" not in piece and preset in arms:
                said = retire.simplify(rows, preset, piece, margin, cv=cvs[len(cvs) // 2] if cvs else None)[0]
                used = re.search(r"(\d+) of (\d+) rounds", said)
                out[piece]["arms"].append({"arm": arm, "against": preset, "verdict": next(w for w in WORDS if f": {w} " in said),
                                           "rounds": int(used.group(2)) if used else 0})
    run = "ghm run bench --exam <repo> --questions <sheet.toml> --arm {p} --arm {p}~{piece}"
    for piece, worth in out.items():
        said = {arm["verdict"] for arm in worth["arms"]}
        worth["verdict"] = "KEEP" if "KEEP" in said else "SIMPLIFY" if said == {"SIMPLIFY"} else \
                           "MORE RUNS" if said else "UNMEASURED"
        first = (worth["arms"] or [{"against": (holders.get(piece) or [""])[0]}])[0]["against"]
        worth["needs"] = "" if worth["verdict"] in ("KEEP", "SIMPLIFY") else \
            "the bench is not here (a clone of GithubMaster has it)" if not rows else \
            f"more rounds: {run.format(p=first, piece=piece)}" if worth["arms"] else \
            f"a leave-one-out arm: {run.format(p=first, piece=piece)}" if first else \
            f"a preset that holds {piece}, then its leave-one-out arm <preset>~{piece}"
    return out


def hooked(repo: Path) -> list:
    """The hooks .claude/settings.json and settings.local.json run, as slots with no switch: what tune joins to the
    rent when the workspace has no switchboard (`ghm context adopt` gives them switches)."""
    out = []
    for name in ("settings.json", "settings.local.json"):
        for event, groups in (read_json(Path(repo) / ".claude" / name).get("hooks") or {}).items():
            for group in groups if isinstance(groups, list) else []:
                for hook in (group.get("hooks") or []) if isinstance(group, dict) else []:
                    command = hook.get("command", "") if isinstance(hook, dict) else ""
                    scripts = re.findall(r"([\w.-]+)\.py", command)
                    out.append({"id": f"{event}:{scripts[-1] if scripts else command.split()[0] if command.split() else '?'}",
                                "event": event, "command": command, "mode": "on", "switch": False})
    return out


def tuned(rent: dict, shown: dict, top: int = 5, worth: dict | None = None) -> list:
    """What the newest session paid for its hooks, joined to the switches that change it: one row per hook event,
    dearest first: {event, tokens, rent, slots: [{id, mode, cap, kept, ms, piece, worth, needs}]}. `ghm context
    rent` says what an event cost and `ghm context show` what each slot printed; a person had to hold one against the
    other. `worth` is bench_worth()'s: a slot's piece and what the bench measured it is worth."""
    slots, last, worth = (shown.get("board") or {}).get("slots") or shown.get("hooks") or [], shown.get("last") or {}, worth or {}
    rows = []
    for source, cost in (rent.get("sources") or {}).items():
        parts = source.split(":")
        if not parts[0].startswith("hook") or len(parts) < 2:
            continue
        mine = [{"id": slot["id"], "mode": slot.get("mode", "on"), "cap": slot.get("cap", 0),
                 "kept": (last.get(slot["id"]) or {}).get("kept"), "ms": (last.get(slot["id"]) or {}).get("ms"),
                 "piece": slot.get("piece", ""),
                 "worth": (worth.get(slot.get("piece")) or {}).get("verdict", "NOT A PIECE" if not slot.get("piece") else "UNMEASURED"),
                 "needs": (worth.get(slot.get("piece")) or {}).get("needs", "" if slot.get("piece") else
                                                                    "nothing can: the bench measures GHM pieces, and this hook is not one")}
                for slot in slots if slot.get("event") == parts[1]]
        rows.append({"event": parts[1], "source": source, "tokens": cost.get("tokens", 0), "rent": cost.get("rent", 0),
                     "slots": sorted(mine, key=lambda slot: -(slot["kept"] or 0))})
    return sorted(rows, key=lambda row: -row["rent"])[:top]


THRESHOLD = ("a slot is proposed off only when the bench measured its piece no worse without it: every leave-one-out "
             f"arm <preset>~<piece> reads SIMPLIFY (retireGHM simplify, margin {WORTH_MARGIN:.0%}); KEEP keeps it; "
             "MORE RUNS or no arm proposes nothing and names the run that would decide")


def tune(argv: list) -> int:
    """`ghm tune [<ws>] [--json]`: where the newest session's context went to hooks, the switch for each, and what the
    bench measured each slot's piece is worth (bench_worth). The threshold is the bench's, never a token count: a
    slot is proposed off only when its piece reads SIMPLIFY (THRESHOLD). A transcript says what a hook cost, never
    what it bought; a leave-one-out arm on the bench says both. It changes nothing."""
    as_json = "--json" in argv
    folders = [arg for arg in argv if not arg.startswith("-")]
    repo = Path(folders[0]).resolve() if folders else here()
    if not repo.is_dir():
        print(f"REFUSED: {repo.as_posix()} is not a folder")
        return 2
    ask = lambda *words: subprocess.run([sys.executable, "-B", str(tool(BOARD_TOOL)), *words, "--json"], capture_output=True,  # noqa: E731
                                        text=True, encoding="utf-8", errors="replace", cwd=str(repo), stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
    _, doctor, _, usage = own_tools()
    # this workspace's own newest transcript: `context rent` with no name takes the newest on the PC, any folder's
    mine = sorted((path for folder in usage.project_dirs(repo) for path in folder.glob("*.jsonl")), key=lambda path: path.stat().st_mtime)
    try:
        rent = json.loads(ask("rent", str(mine[-1])).stdout) if mine else {}
    except ValueError:
        rent = {}
    try:
        shown = json.loads(ask("show", str(repo)).stdout)
    except ValueError:
        shown = {}
    board = bool(shown.get("board"))
    if not board:
        shown["hooks"] = hooked(repo)
    slots = (shown.get("board") or {}).get("slots") or shown.get("hooks") or []
    for slot in slots:
        slot["piece"] = hook_piece(slot.get("command", ""), doctor.SHIPPED)
    rows = tuned(rent, shown)
    worth = {}
    if rows:                          # the bench is read only when there is something to judge
        presets = own_tools()[0].settings_merge.piece(tool("presets/presetGHM.py")).presets()
        named = {slot["piece"] for row in rows for slot in row["slots"] if slot["piece"]}
        holders = {piece: sorted(key for key, value in presets.items() if any(item.split()[0].rsplit("/", 1)[-1] == piece
                                                                               for item in value.get("pieces", []))) for piece in named}
        worth = bench_worth(named, holders)
        rows = tuned(rent, shown, worth=worth)
    off = [slot["id"] for row in rows for slot in row["slots"] if slot["worth"] == "SIMPLIFY"]
    proposals = [f"ghm context off {slot}" for slot in dict.fromkeys(off)]
    if as_json:
        print(json.dumps({"path": repo.as_posix(), "turns": rent.get("turns", 0), "switchboard": board, "events": rows,
                          "threshold": THRESHOLD, "proposals": proposals,
                          "worth": {piece: value for piece, value in sorted(worth.items())}}))
        return 0
    if not rows:
        print(f"{repo.as_posix()}: no session transcript with hook output to rank: run a session here first")
        return 0
    print(f"{repo.as_posix()}: the newest session, {rent.get('turns', 0)} turns. Hook output by rent (tokens x the turns that re-read them):")
    for row in rows:
        print(f"  {row['rent']:>9} rent  {row['tokens']:>6} tok  {row['source']}")
        for slot in row["slots"][:4]:
            kept = "not run yet" if slot["kept"] is None else f"{slot['kept']} tok kept last run"
            print(f"      {slot['mode']:<6}{slot['id']}  ({kept})  worth: {slot['worth']}" + (f" ({slot['piece']})" if slot["piece"] else ""))
    counts = {word: sum(1 for value in worth.values() if value["verdict"] == word) for word in (*WORDS, "UNMEASURED")}
    print(f"worth: the {len(worth)} GHM pieces these hooks run, as the bench measured them: " + ", ".join(f"{n} {word}" for word, n in counts.items()))
    needs = {piece: value["needs"] for piece, value in sorted(worth.items()) if value["needs"]}
    print("".join(f"    {piece}: needs {what}\n" for piece, what in list(needs.items())[:6]), end="")
    if len(needs) > 6:
        print(f"    ... {len(needs) - 6} more: ghm tune --json")
    print(f"threshold: {THRESHOLD}")
    if proposals:
        print("proposed: " + " ; ".join(proposals if board else ["ghm context adopt", *proposals]))
    else:
        print("proposed: nothing: no slot's piece is measured no worse without it")
    if board:
        print("switches: ghm context cap <slot> <tokens> | ghm context quiet <slot> | ghm context off <slot> | ghm context budget <event> <tokens>")
    else:
        print("no switchboard here, so no switch yet: `ghm context adopt` gives every hook one (`ghm context release` undoes it)")
    print("PROPOSAL only: nothing was changed. A guard that printed nothing may still have stopped a bad write.")
    return 0


# The workshop's reports that no other command reached (2026-12-24: built, tested, and only their README named them).
# {name: (path under workshop/, what it says)}. Only a tool that starts no session: one that spends tokens
# (clearGHM, trialGHM, hook_canary) is run by its path, by someone who read its page.
REPORTS = {
    "look": ("build/lookGHM.py", "what a piece or stack is and what uses it, how two differ: catalog, what, diff, unused, map-check"),
    "breed": ("build/breedGHM.py", "bred cards with no piece yet, and crosses not tried: todo, crosses"),
    "arena": ("bench/arenaGHM.py", "the presets ranked by head-to-head exam wins (--cost: by price)"),
    "breakeven": ("bench/breakevenGHM.py", "when a fresh session would have been cheaper: <transcript>, or --scan"),
    "claims": ("bench/claimGHM.py", "which session is building what: list, claim, release"),
    "contractdiff": ("bench/contractdiffGHM.py", "CONTRACT.md's rows against what each command printed"),
    "core": ("bench/coreGHM.py", "the good parts that are always on, the need each answers, and whether each is sealed"),
    "diet": ("bench/dietGHM.py", "what the default setup costs a session, moment by moment, against the ceiling"),
    "fulluse": ("bench/fulluseGHM.py", "how much of GithubMaster is in use, in percent"),
    "history": ("bench/historyGHM.py", "git commits by kind of fix, and the piece that stands against each kind now"),
    "idle": ("bench/retireGHM.py", "the pieces nothing uses and nothing measured"),
    "wakes": ("bench/wakesGHM.py", "what wakes each piece, and what Claude did next (wakes asleep, wakes ears)"),
    "ladder": ("bench/ladderGHM.py", "every piece on a ladder of proof, and which to prove next"),
    "lensproof": ("bench/lensproofGHM.py", "whether a small GithubMaster does what the whole one does: <preset or piece>"),
    "lineage": ("bench/lineageGHM.py", "the pieces' family tree: tree, or stale for what has no recent proof"),
    "metabolism": ("bench/metabolismGHM.py", "what each piece saves to disk and who reads it back"),
    "miner": ("bench/minerGHM.py", "mistakes in past sessions, as rows for incidents.txt"),
    "models": ("bench/modelsGHM.py", "which pieces help which model: map, or watch"),
    "notes": ("build/notesGHM.py", "a note on a file that confused you: leave, gather"),
    "oneline": ("bench/oneLineGHM.py", "pieces that cannot be explained in one line"),
    "panel": ("bench/panelGHM.py", "what each preset has for twelve needs, and which it leaves empty"),
    "persona": ("bench/personaGHM.py", "a character sheet for each preset, from its exam runs"),
    "roundtrip": ("bench/roundtripGHM.py", "every stack: does it go on, live, and come off again (40 s)"),
    "sheets": ("bench/sheetsGHM.py", "a new exam sheet from a repo's own code: <repo> --out <file>"),
    "signals": ("agents/agentsGHM.py", "every meter's open findings, each with who should act on it (`ghm agents` is AGENTS.md)"),
    "split": ("bench/splitGHM.py", "where a preset's dollars went, turn by turn: --sheet --model"),
    "touch": ("bench/touchGHM.py", "the pieces that touch a file or a function: <file or function>"),
    "tri": ("bench/triGHM.py", "each preset against bare, measured three ways (needs Deck)"),
    "wintraps": ("bench/wintrapsGHM.py", "code that may break on Windows"),
    "yield": ("bench/yieldGHM.py", "the most right answers for a dollar, by exam"),
}


def report_words(rest: list) -> list:
    """What `ghm run <name> [...]` hands the report's script. agentsGHM also starts paid agents, so `signals` reaches
    that one word of it and no other."""
    return ["signals", *rest[1:]] if rest[0] == "signals" else ["idle"] if rest == ["idle"] else rest[1:]


def main(argv: list | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--selftest"]:
        return selftest()
    plain_terminal()
    if argv and argv[0] != argv[0].lower() and argv[0].lower() in {"help", *(verb for row in commands() for verb in verbs_of(row))}:
        argv[0] = argv[0].lower()                        # `ghm Doctor`, as a phone's keyboard writes it
    if argv[:1] == ["--json"]:
        return enveloped(argv[1:], wrap=True)
    if wants_json(argv):
        return enveloped(argv)
    if not argv:
        return status()
    if argv[:1] in (["-h"], ["--help"], ["help"]):
        text, code = help_text(argv[1:])
        if code and len(argv) > 2 and (heard := hears(argv[1:])):      # `ghm help push to main`: no command starts so, but
            text, code = heard, 0                                      # the words mean something. One word stays a refusal
        print(text, end="")
        return code
    if " " in argv[0].strip():                           # `ghm "it keeps forgetting"`: one quoted sentence is a question
        text = hears(argv)
        print(text or f"REFUSED: nothing in GithubMaster sounds like {argv[0]!r}. `ghm help` lists its commands.\n", end="")
        return 0 if text else 1
    if a_sentence(argv):
        print(hears(argv), end="")
        raise SystemExit(f"REFUSED: `ghm {' '.join(argv)}` reads like a sentence, and no such folder is here: nothing was run. "
                         f"The command itself: ghm help {argv[0]}")
    word, rest = argv[0], argv[1:]
    if {"-h", "--help"} & set(rest) and (word in ACTS_BY_HAND or (word == "chain" and rest[0] not in ("run", "save"))):
        text, code = help_text([word, *(arg for arg in rest[:1] if not arg.startswith("-"))])
        print(text if not code else help_text([word])[0], end="")
        return 0
    if word in ("version", "--version"):
        print(f"githubmaster {__version__}")
        return 0
    if word == "setup":
        return setup(rest)
    handed = handed_over(argv)
    if handed is not None:
        return handed
    if gone := not_a_folder(argv):
        raise SystemExit(f"REFUSED: {gone} is not a folder. The workspaces this PC knows: ghm list")
    if word == "where":
        print(home().as_posix())
        return 0
    if word == "haiku":
        import hearGHM
        return hearGHM.haiku(rest)
    if word == "brief":
        print(BRIEF, end="")
        return 0
    if word == "contract":
        page = home() / "CONTRACT.md"
        if not page.is_file():
            print(f"REFUSED: {page.as_posix()} is missing: run `ghm setup --force`")
            return 1
        print(page.read_text(encoding="utf-8"), end="")
        return 0
    if word == "api":
        rest = [arg for arg in rest if arg != "--json"]          # its answer is JSON already
        try:
            print(json.dumps(api(rest[0] if rest else "", rest[1:]), default=str))
            return 0
        except ApiFault as fault:
            print(json.dumps({"error": str(fault), "usage": fault.usage}))
            return 1
        except (Exception, SystemExit) as error:
            print(json.dumps({"error": str(error)}))
            return 1
    if word in ("chain", "clinic", "compile", "console"):
        return buttons().main(argv, DATA)
    passing = {"apply": "applyGHM.py", "doctor": "doctorGHM.py", "usage": "usageGHM.py", "away": "awayGHM.py", "preset": "presets/presetGHM.py",
               "spell": "spellGHM.py", "pulse": "pulseGHM.py", "fleet": "fleetGHM.py", "play": "playGHM.py",
               "almanac": "almanacGHM.py", "fortune": "fortuneGHM.py", "baton": "batonGHM.py", "latest": "latestGHM.py", "lens": "lensGHM.py",
               "blocked": "blockedGHM.py", "compare": "compareGHM.py", "bisect": "bisectGHM.py", "surface": "goldenGHM.py",
               "quarantine": "quarantineGHM.py", "rhythm": "rhythmGHM.py", "upstream": "upstreamGHM.py",
               "gauntlet": "gauntletGHM.py", "programs": "programsGHM.py",
               "borrow": "kits/reflex/borrow/borrow.tools/borrow_tools.py",
               "hands": "kits/reflex/route/route.hands/route_hands.py",
               "context": BOARD_TOOL, "cpu": "kits/limit/run/run.cpu/run_cpu.py", "agents": "kits/mirror/mirror/mirror.agents/mirror_agents.py"}
    if word in ("do", "moments"):
        there = next((p for p in (Path.cwd(), *Path.cwd().parents) if (p / ".claude" / "moments" / "moments.py").is_file()), None)
        if there is None:
            print("REFUSED: no sleeping pieces here: `ghm apply . moments` brings them (0 bytes at session start)")
            return 1
        verb = ["ask", *rest] if word == "do" else rest if rest[:1] in (["on"], ["off"]) else ["list", *rest]
        return subprocess.run([sys.executable, "-B", str(there / ".claude" / "moments" / "moments.py"), *verb], cwd=there,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": str(there)}).returncode
    if word in passing:
        if os.name == "nt":                                  # a program winget installed in an earlier run is on PATH
            ready_tool().fresh_path()                        # in the registry only, until a new terminal
        if word == "context" and rest == ["--json"]:          # `ghm context --json` is `ghm context show --json`
            rest = ["show", "--json"]
        if word == "usage" and rest in ([], ["--week"]):
            rest = [str(here()), *rest]
        code = run_tool(passing[word], *(rest or ([str(Path.cwd())] if word in ("doctor", "pulse", "agents") else
                                             ["show"] if word == "context" else
                                             ["top"] if word == "cpu" else [])))
        if word == "apply" and not code and rest and not rest[0].startswith("-") and "--plan" not in rest:
            track(Path(rest[0]))
        return code
    if word == "plan":
        want = "--measured" in rest                  # opt-in: the bench's row changes each time STACKS.md is rebuilt
        rest = [r for r in rest if r != "--measured"]
        code = run_tool("applyGHM.py", *rest, "--plan")
        measured = stack_measured(rest[1]) if want and len(rest) > 1 and not rest[1].startswith("-") else ""
        if measured:
            print(measured)
        return code
    if word == "factory":                            # the ticket line of the repo you stand in; it works before the stack is applied
        line = home() / "loadout/kits/loom/factory/factory.line/factory.py"
        return subprocess.run([sys.executable, "-B", str(line), *rest], env={**os.environ, "FACTORY_ME": "ghm factory"}).returncode
    clone_only = {"fit": ("workshop/bench/fitGHM.py", []), "law": ("workshop/bench/lawGHM.py", []),
                  "shelf": ("workshop/bench/receiptsGHM.py", ["--shelf"]), "prune": ("workshop/bench/retireGHM.py", ["unheard"]),
                  "sync": ("apps/mcp/ghm_sync.py", []), "mcp": ("apps/mcp/ghm_mcp.py", []),
                  "workbench": ("apps/workbench/workbench.py", []),
                  "nightshift": ("cloud-environment/nightshift/nightshift.py", [])}
    if word in clone_only:
        program = home() / clone_only[word][0]
        if not program.is_file():
            raise SystemExit(f"REFUSED: ghm {word} comes with a clone of GithubMaster, not with the package.")
        return subprocess.run([sys.executable, "-B", str(program), *clone_only[word][1], *rest]).returncode
    if word == "ready":
        if "--all" in rest:
            ready = ready_tool()
            gaps = {key: ["--all"] for key in ready.PROGRAMS if not ready.there(key)}
            if gaps and "--install-tools" in rest:
                print("\n".join(ready.install(gaps)))
                gaps = {key: users for key, users in gaps.items() if not ready.there(key)}
            ready.ME = "ghm ready"               # the fix line names the command typed, not readyGHM.py
            ready.shout(gaps, "--all")
            print("ALL READY" if not gaps else f"NOT READY: {', '.join(gaps)}")
            return 1 if gaps else 0
        return run_tool("readyGHM.py", *(rest if rest and not rest[0].startswith("-") else [str(Path.cwd()), *rest]))
    if word == "owner" and rest:
        return run_tool("applyGHM.py", "--owner", " ".join(rest))
    if word == "new" and len(rest) > 1 and rest[0] in KINDS:
        code = run_tool(KINDS[rest[0]], *rest[1:])
        if not code:
            track(Path(rest[1]))
        return code
    if word in ("track", "untrack") and rest:
        takes(rest, (), folders=len(rest))
        if word == "track" and (gone := [folder for folder in rest if not Path(folder).is_dir()]):
            print(f"REFUSED: {', '.join(gone)} is not a folder, so nothing was tracked")
            return 1
        for folder in rest:
            (track if word == "track" else untrack)(Path(folder))
            print(f"{word}ed {Path(folder).resolve()}")
        return 0
    if word == "list":
        print("".join(f"{'ok  ' if path.is_dir() else 'GONE'} {path}\n" for path in tracked()) or "no workspace tracked yet: ghm init")
        return 0
    workshop = {"bench": "bench/benchGHM.py", "lab": "lab/labGHM.py", "flow": "build/flowGHM.py"}   # (lab: workshop/lab trials)
    workshop |= {name: path for name, (path, _) in REPORTS.items()}
    if word == "run" and not rest:
        print("\n".join(f"{name:13} {says}" for name, (_, says) in sorted(REPORTS.items()))
              + "\nghm run <name> [...]: one of these; no tokens; the page of each says if it writes. A clone only."
                "\nghm run bench|lab|flow: the bench, the trial files, the workflow checker")
        return 0
    if word == "run" and rest[0] not in workshop:
        raise SystemExit(f"REFUSED: ghm run has no {rest[0]!r}. `ghm run` lists what it runs.")
    if word == "run":
        program = home() / "workshop" / workshop[rest[0]]
        if not program.is_file():
            raise SystemExit(f"REFUSED: the {rest[0]} comes with a clone of GithubMaster, not with the package.")
        return subprocess.run([sys.executable, "-B", str(program), *report_words(rest)]).returncode
    doors = {"init": init, "update": update, "uninstall": uninstall, "fix": fix, "go": go, "tune": tune, "serve": serve, "shell-integration": shell_integration}
    if word in doors:
        return doors[word](rest)
    refused = f"REFUSED: {word!r} is not a ghm command. `ghm help` lists them."
    row = next((row for row in commands() if word in verbs_of(row)), None)
    if row:                                              # `ghm new seed`, `ghm owner`: a command, not all of it
        refused = f"REFUSED: `ghm {word}` needs more: {row['command']}. The whole of it: ghm help {word}"
    if word not in {verb for row in commands() for verb in verbs_of(row)} and (text := hears(argv)):
        print(text, end="")                              # stdout: what it may have meant; the refusal stays on stderr, exit 1
    raise SystemExit(refused)


# The commands that read their own words, with no argparse to answer --help: main answers it from CONTRACT.md before they
# run. Until 2026-12-26 `ghm go --help` installed stacks in the folder and `ghm track --help` tracked a folder named --help.
ACTS_BY_HAND = {"setup", "fix", "go", "update", "tune", "track", "untrack", "haiku", "shell-integration", "context", "cpu", "moments", "do", "agents",
                "list", "run", "shelf", "prune", "sync"}
FOLDER_WORDS = {"doctor": 2, "fix": 2, "go": 2, "track": 2, "usage": 2, "tune": 2, "pulse": 2, "list": 1, "update": 1}   # plain words from
# which on a line starting so is a sentence: these take one folder (doctor: some), `list` and `update` none


FOLDER_AT = {"usage": 1, "pulse": 1, "tune": 1, "agents": 1, "uninstall": 1, "track": 1, "plan": 1, "fix": 1,      # where a
             ("context", "show"): 2, ("cpu", "map"): 2, ("api", "here"): 2, ("api", "plan"): 2, ("api", "usage"): 2}  # folder is typed


def not_a_folder(argv: list) -> str:
    """The folder a command was given when it is not there, else "". Until 2026-12-26 a mistyped path was read as an empty
    workspace: `usage` and `pulse` found no sessions, `track` listed it, `plan` planned for it and `tune` ended in a
    traceback. `untrack` takes one that is gone, and `doctor` names each of the folders it is given."""
    at = FOLDER_AT.get(argv[0]) or FOLDER_AT.get(tuple(argv[:2]))
    given = argv[at] if at and len(argv) > at else "-"
    return "" if given.startswith("-") or Path(given).is_dir() else given


def plain_terminal() -> None:
    """A terminal that cannot print a letter (an ASCII locale, cp1252) shows its code instead of ending in a traceback,
    here and in every tool started from here."""
    for out in (sys.stdout, sys.stderr):
        if out is not None and hasattr(out, "reconfigure") and (out.encoding or "").lower().replace("-", "") != "utf8" and out.errors == "strict":
            out.reconfigure(errors="backslashreplace")
            os.environ.setdefault("PYTHONIOENCODING", f"{out.encoding}:backslashreplace")


def a_sentence(argv: list) -> bool:
    """`ghm update the docs`, `ghm track my spending`: plain words after a command that takes a folder, none of them a
    path that is there. Until 2026-12-26 the first pulled GithubMaster and applied it to every tracked workspace, and
    the second put a folder `my` that does not exist on the list of workspaces."""
    said = [word for word in argv[1:] if not word.startswith("-")]
    return len(said) == len(argv) - 1 and len(said) >= FOLDER_WORDS.get(argv[0], len(argv)) and all(
        re.fullmatch(r"[A-Za-z']+[?.!]?", word) and not Path(word).exists() for word in said)


def hears(words: list) -> str:
    """What plain words may have meant (hearGHM): the commands and the pieces that answer them; "" when nothing here does."""
    sys.path.insert(0, str(LOADOUT))
    import hearGHM
    text, found = hearGHM.answer(list(words), here())
    return text if found else ""


class AtATerminal(io.StringIO):
    """A stdin that says it is a terminal and fails loudly when read: the selftest's person who never answers."""
    class Asked(Exception):
        pass

    def isatty(self) -> bool:
        return True

    def readline(self, *_) -> str:
        raise self.Asked("something read stdin")

    read = readline


def serve_problems(tmp: Path) -> list:
    """ghm serve in a child, in a copy of this file that is its own home, on a free port: each case is the status it must get."""
    import http.client
    import socket as sock
    fake = tmp / "serve-home"
    (fake / "loadout").mkdir(parents=True)
    (fake / "apps" / "ui").mkdir(parents=True)
    shutil.copyfile(__file__, fake / "loadout" / "ghmGHM.py")
    (fake / "apps" / "ui" / "index.html").write_text("page", encoding="utf-8")
    (fake / "secret.txt").write_text("above the page", encoding="utf-8")
    with sock.socket() as pick_port:
        pick_port.bind(("127.0.0.1", 0))
        port = pick_port.getsockname()[1]
    child = subprocess.Popen([sys.executable, "-B", str(fake / "loadout" / "ghmGHM.py"), "serve", "--port", str(port)],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env={**os.environ, "GHM_DATA": str(tmp / "serve-data"), "GHM_HOME": str(fake)})

    def ask(method, path, body=b"", **headers):
        link = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        try:
            link.request(method, path, body, {"Content-Length": str(len(body)), **headers})
            return link.getresponse().status
        except (OSError, http.client.HTTPException) as error:
            return type(error).__name__
        finally:
            link.close()
    try:
        for _ in range(100):
            if (tmp / "serve-data" / "token").is_file() and ask("GET", "/") == 200:
                break
            time.sleep(0.1)
        key = {"X-GHM-Token": (tmp / "serve-data" / "token").read_text(encoding="utf-8").strip()}
        cases = [("no token", ask("GET", "/api/chains"), 401), ("a non-ASCII token", ask("GET", "/api/chains?token=t%C3%B8"), 401),
                 ("the token", ask("GET", "/api/x", **key), 400), ("a POST without the token", ask("POST", "/api/run", b"{}"), 401),
                 ("a word outside SERVED", ask("POST", "/api/run", b'{"args":["init"]}', **key), 400),
                 ("a body of 100 KB", ask("POST", "/api/run", b"x" * 10**5, **key), 413),
                 ("a negative length", ask("POST", "/api/run", b"", **{**key, "Content-Length": "-5"}), 413),
                 ("a path above the page", ask("GET", "/%2e%2e/secret.txt"), 404)]
        return [f"serve: {what} answered {got}, not {want}" for what, got, want in cases if got != want]
    except (OSError, ValueError) as error:
        return [f"serve: the check could not run: {error}"]
    finally:
        child.terminate()
        child.wait(timeout=10)


def hear_list_faults() -> list:
    """Words and flags a command was given and could not take. Until 2027-01-01 `ghm go <dir> --dry-run` installed a stack,
    `ghm track a b` tracked only a, tracks run at once lost each other's line, and a clinic that crashed counted 0."""
    global DATA
    problems, real, real_run = [], DATA, subprocess.run
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        DATA = Path(tmp) / "data"
        spots = [Path(tmp) / f"ws{n}" for n in range(12)]
        for spot in spots:
            spot.mkdir()
        ran = []

        def nothing_may_run(*words, **_):
            ran.append(words)
            raise SystemExit("a program was started")
        try:
            for words in (["go", str(spots[0]), "--dryrun"], ["fix", str(spots[0]), "--dryrun"], ["go", str(spots[0]), str(spots[1])],
                          ["update", "--plan"], ["update", "--dry-run"], ["update", str(spots[0])]):
                subprocess.run, said, ran[:] = nothing_may_run, "", []
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        main(words)
                except SystemExit as stopped:
                    said = str(stopped)
                finally:
                    subprocess.run = real_run
                if not said.startswith("REFUSED:") or ran:
                    problems.append(f"ghm {words[0]} {words[-1] if words[-1].startswith('-') else 'with a second folder'} was not refused: {said!r}")
            dry = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "go", str(spots[0]), "--dry-run"],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                                 env={**os.environ, "GHM_DATA": str(DATA)}, timeout=ALONE_TIMEOUT)
            if "PLAN ONLY" not in dry.stdout or list(spots[0].iterdir()) or tracked():
                problems.append("ghm go --dry-run is not --plan: it wrote, tracked or planned nothing")
            with contextlib.redirect_stdout(io.StringIO()):
                main(["track", str(spots[0]), str(spots[1])])
            if tracked() != [spot.resolve() for spot in spots[:2]]:
                problems.append(f"ghm track with two folders listed {len(tracked())}")
            with contextlib.redirect_stdout(io.StringIO()):
                gone = main(["track", str(spots[2]), str(Path(tmp) / "no such")])
                main(["untrack", str(spots[0]), str(spots[1])])
            if not gone or tracked():
                problems.append(f"ghm track took a list with a folder that is not there, or untrack left one of two: {tracked()}")
            env = {**os.environ, "GHM_DATA": str(DATA)}
            at_once = [subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "track", str(spot)], env=env,
                                        stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL) for spot in spots]
            for child in at_once:
                child.wait(timeout=ALONE_TIMEOUT)
            if len(tracked()) != len(spots):
                problems.append(f"{len(spots)} tracks at once listed {len(tracked())}")
        finally:
            DATA = real
        if clinic_count(Path(tmp), lambda: "Traceback (most recent call last):\n  boom\n") is not None:
            problems.append("a clinic that crashed was counted as 0 findings")
    return problems


def selftest() -> int:
    """In a throwaway data folder: a clone is its own home; the api answers; init with its flags puts a stack on a
    folder and tracks it; uninstall without --yes changes nothing; with --yes it takes out the stack's hooks and record,
    keeps the owner's own file and a hook file the owner changed, saves a backup, and untracks the folder."""
    global DATA
    import contextlib
    import io

    problems, real = [], DATA
    from concurrent.futures import ThreadPoolExecutor
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(1) as beside:
        DATA = Path(tmp) / "data"
        os.environ["GHM_HOME"] = str(Path(tmp) / "another-pc" / "GithubMaster")
        os.environ["GHM_OWNER"] = "Zed"
        try:
            if home() != SOURCE:
                problems.append(f"a GHM_HOME that does not exist here was trusted: {home()}")
            os.environ.pop("GHM_HOME", None)
            if home() != SOURCE:
                problems.append(f"a clone is not its own home: {home()}")
            # the preset-only workspace (below) shares nothing with the others, so its child processes run beside the rest:
            # in turn they were 2 s of 8, and the speed proof passed or failed by the machine's load (2026-12-26)
            only = Path(tmp) / "preset-only"
            only.mkdir()
            subprocess.run(["git", "init", "-q", str(only)], capture_output=True, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
            settled = dict(os.environ)           # as it is now: a later case changes PATH for a while
            applied = beside.submit(subprocess.run, [sys.executable, "-B", str(tool("presets/presetGHM.py")), "apply", "stub-only",
                                    str(only)], capture_output=True, stdin=subprocess.DEVNULL, timeout=ALONE_TIMEOUT, env=settled)
            if not any(row["name"] == "lean" and row["pieces"] for row in api("stacks", [])):
                problems.append("api stacks did not list lean with its pieces")
            # --help answers and never acts: no folder tracked, nothing written beside it (ACTS_BY_HAND)
            stood, desk = Path.cwd(), Path(tmp) / "asked"
            desk.mkdir()
            os.chdir(desk)
            try:
                for asked in (*([word] for word in sorted(ACTS_BY_HAND)), ["context", "adopt"], ["chain", "off"]):
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        code = main([*asked, "--help"])
                    if code or not out.getvalue().strip() or list(desk.iterdir()) or tracked():
                        problems.append(f"ghm {' '.join(asked)} --help acted, or said nothing")
            finally:
                os.chdir(stood)
            # `ghm run`: every report it lists is there and has a page, one that is not listed is refused by name
            problems += [f"ghm run lists {name}, and {path} is not there" for name, (path, _) in REPORTS.items()
                         if not (SOURCE / "workshop" / path).is_file()] if (SOURCE / "workshop/bench").is_dir() else []
            with contextlib.redirect_stdout(io.StringIO()) as out:
                listed = main(["run"])
            if listed or any(f"\n{name} " not in "\n" + out.getvalue() for name in REPORTS):
                problems.append("bare `ghm run` did not list every report")
            if not {"look", "breed"} <= set(REPORTS):
                problems.append("`ghm run` has no door to lookGHM and breedGHM")
            if REPORTS.get("signals", ("",))[0] != "agents/agentsGHM.py" or report_words(["signals", "launch"]) != ["signals", "launch"]:
                problems.append("`ghm run signals` is not agentsGHM's list of findings, and only that")
            try:
                main(["run", "nosuch"])
                problems.append("ghm run took a tool it does not have")
            except SystemExit as refused:
                if "ghm run has no 'nosuch'" not in str(refused):
                    problems.append(f"ghm run refused an unknown tool without naming it: {refused}")
            if not any(row["name"] == "git" for row in api("programs", [])):
                problems.append("api programs did not list git")
            # the api is for machines: a call given wrong prints one JSON that says what is wrong, no argparse text
            for wrong, says in ((["plan"], "missing: repo, stack"), (["plan", "--help"], "missing"), (["nope"], "no api 'nope'")):
                with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                    code = main(["api", *wrong])
                try:
                    answer = json.loads(out.getvalue())
                except ValueError:
                    answer = {}
                if code != 1 or err.getvalue() or len(out.getvalue().splitlines()) != 1 or says not in answer.get("error", "") \
                        or "ghm api" not in answer.get("usage", ""):
                    problems.append(f"ghm api {' '.join(wrong)} did not print one JSON error with its usage: {out.getvalue()!r} {err.getvalue()!r}")
            repo = Path(tmp) / "ws"
            repo.mkdir()
            subprocess.run(["git", "init", "-q", str(repo)], capture_output=True, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
            # lean's rtk.base refuses without rtk on PATH: a PC or CI runner without it gets stand_ins
            path_before = os.environ.get("PATH", "")
            os.environ["PATH"] = stand_ins(Path(tmp) / "bin")
            # at a terminal, as on Max's PC: a folder and --yes must ask nothing (a question here once waited for ever)
            stdin_before, sys.stdin = sys.stdin, AtATerminal()
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code = init([str(repo), "--kind", "existing", "--stack", "lean", "--yes"])
            except AtATerminal.Asked as asked:
                code = 1
                problems.append(f"init with a folder and --yes asked a question at a terminal: {asked}")
            finally:
                sys.stdin = stdin_before
            os.environ["PATH"] = path_before
            if code or repo.resolve() not in tracked() or not (repo / ".claude" / "settings.json").is_file():
                problems.append("init --kind existing --stack lean --yes did not apply the stack and track the folder")
            listed = (DATA / "workspaces.txt").read_bytes()
            for cut in ("\n", "\r", "\r\n", "\N{LINE SEPARATOR}", "\N{PARAGRAPH SEPARATOR}", "\x85", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e"):
                try:                                      # by its name alone, so no folder is made (Windows forbids \n)
                    track(repo / f"evil{cut}x")
                    problems.append(f"a folder with {cut!r} in its name was tracked: read back cut, `ghm update` takes another workspace")
                except SystemExit:
                    pass
            if (DATA / "workspaces.txt").read_bytes() != listed:
                problems.append("a refused track still changed workspaces.txt")
            if workspace_state(repo)["stacks"] != ["lean"]:
                problems.append(f"api status did not read the stack: {workspace_state(repo)['stacks']}")
            # ghm fix: a hook file of the stack deleted is one fault; --plan names the repair and writes nothing; fix puts
            # the file back and ends alive. Bare `ghm` in the folder says its state and the one next command.
            lost = next(path for path in sorted((repo / ".claude" / "hooks").glob("*.py")) if path.name != "hookkit.py")
            kept_bytes = lost.read_bytes()
            lost.unlink()
            os.environ["PATH"], cwd_before = stand_ins(Path(tmp) / "bin"), Path.cwd()
            os.chdir(repo)
            try:
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    bare_code = main([])
                with contextlib.redirect_stdout(io.StringIO()) as planned:
                    plan_code = fix([str(repo), "--plan"])
                still_lost = not lost.exists()
                with contextlib.redirect_stdout(io.StringIO()) as fixed:
                    fix_code = fix([str(repo)])
                with contextlib.redirect_stdout(io.StringIO()) as again:
                    again_code = fix([str(repo)])
            finally:
                os.chdir(cwd_before)
                os.environ["PATH"] = path_before
            os.chdir(repo)
            os.environ["PATH"] = stand_ins(Path(tmp) / "bin")      # a runner without rtk: the stack's programs stand in
            try:
                state = api("here", [str(repo)])
            finally:
                os.chdir(cwd_before)
                os.environ["PATH"] = path_before
            if not state["workspace"] or not state["alive"] or state["next"] or state["stacks"] != ["lean"]:
                problems.append(f"api here on a mended workspace did not say alive with no next command: {state}")
            if api("here", [tmp])["next"] != f'ghm go "{Path(tmp).resolve().as_posix()}"':
                problems.append(f"api here on a folder that is no workspace did not say `ghm go`: {api('here', [tmp])}")
            listed = {row["command"]: row for row in api("commands", [])}
            if not listed.get("ghm fix [<ws>]", {}).get("changes_files") or listed.get("ghm where", {}).get("changes_files") is not False \
                    or listed.get("ghm init", {}).get("pinned") is not False or len(listed) < 40:
                problems.append("api commands did not read CONTRACT.md's rows (fix writes, where reads, init is not pinned)")
            with contextlib.redirect_stdout(io.StringIO()) as helped:
                help_codes = [main(["help", "fix"]), main(["help", "api", "here"]), main(["help", "no-such-command"])]
            sentences = [a_sentence(line.split()) for line in ("update the docs", "track my spending", "fix the login bug",
                                                               "update", "update --no-apply", "fix /nowhere/app", "doctor .", "usage myapp")]
            if sentences != [True] * 3 + [False] * 5:
                problems.append(f"a sentence and a command were not told apart: {sentences}")
            if help_codes != [0, 0, 1] or "ghm fix [<ws>]\n  you give: " not in helped.getvalue() or "REFUSED" not in helped.getvalue() \
                    or "ghm api here" not in helped.getvalue() or "ghm go" in helped.getvalue():
                problems.append(f"ghm help <command> did not print that command's contract row: {help_codes} {helped.getvalue()[:300]!r}")
            with contextlib.redirect_stdout(io.StringIO()) as wrapped:
                wrap_codes = [main(["--json", "where"]), main(["--json", "no-such-command"]), main(["--json", "serve"]),
                              main(["--json", "api", "commands"])]
            docs = [json.loads(line) for line in wrapped.getvalue().splitlines()]
            if wrap_codes != [0, 1, 1, 0] or [d["ok"] for d in docs] != [True, False, False, True] or docs[0]["verdict"] != home().as_posix() \
                    or "REFUSED" not in docs[1]["verdict"] or "REFUSED" not in docs[2]["verdict"] or not isinstance(docs[3].get("data"), list):
                problems.append(f"ghm --json did not wrap a command's exit and last line: {wrap_codes} {[d['verdict'] for d in docs]}")
            # ghm help is CONTRACT.md's rows, one line each; every verb the docstring lists has its rows by `ghm help <verb>`
            text, code = help_text([])
            if code or any(row["command"] not in text for row in listed.values()) \
                    or any(len(line) > HELP_WIDTH for line in text.splitlines() if not line.startswith("  ghm ")):
                problems.append("ghm help is not every CONTRACT.md row, one line each within HELP_WIDTH")
            verbs = {word for line in __doc__.splitlines() if line.startswith("    ghm ")
                     for word in re.findall(r"(?:^\s+ghm |\| )([a-z][\w-]*)", line)}
            unhelped = sorted(verb for verb in verbs if help_text([verb])[1])
            if unhelped or help_text(["nope"])[1] != 1:
                problems.append(f"ghm help <verb> found no CONTRACT.md row for {unhelped}, or took an unknown word")
            # --json on every command: its own JSON where it has one, else the command's output whole in an envelope
            for words, want in ((["brief", "--json"], {"exit": 0, "lines": BRIEF.splitlines()}),
                                (["nope", "--json"], {"exit": 1, "ok": False}), (["version", "--json"], {"version": __version__}),
                                (["serve", "--json"], {"usage": "ghm serve (without --json)"})):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    main(words)
                try:
                    answer = json.loads(out.getvalue())
                except ValueError:
                    answer = {}
                if len(out.getvalue().splitlines()) != 1 or any(answer.get(key) != value for key, value in want.items()):
                    problems.append(f"ghm {' '.join(words)} did not print one JSON document with {want}: {out.getvalue()[:300]!r}")
            if bare_code != 1 or "2 faults" not in said.getvalue() or "next: ghm fix" not in said.getvalue():
                problems.append(f"bare ghm in a workspace with a fault did not say so with `next: ghm fix`: {said.getvalue()!r}")
            if plan_code != 0 or not still_lost or "PLAN ONLY" not in planned.getvalue() or lost.name not in planned.getvalue():
                problems.append(f"ghm fix --plan did not name the fault and leave the folder alone: {planned.getvalue()!r}")
            if fix_code != 0 or not lost.is_file() or lost.read_bytes() != kept_bytes or "FIXED" not in fixed.getvalue():
                problems.append(f"ghm fix did not put a deleted hook file back: {fixed.getvalue()!r}")
            if again_code != 0 or "NOTHING TO FIX" not in again.getvalue():
                problems.append(f"ghm fix on an alive workspace did not say NOTHING TO FIX: {again.getvalue()!r}")
            # a workspace with a preset and no stack: `ghm apply` has nothing to apply, so fix applies the recorded
            # preset again, and its plan names that command (until 2026-12-18 it fixed only the doctor's own repairs)
            applied.result()
            gone = only / ".claude" / "hooks" / "shutdown_stub.py"
            gone.unlink(missing_ok=True)
            with contextlib.redirect_stdout(io.StringIO()) as planned:
                fix([str(only), "--plan"])
            with contextlib.redirect_stdout(io.StringIO()) as fixed:
                fix_code = fix([str(only)])
            if f'fix does: ghm preset apply stub-only "{only.resolve().as_posix()}"' not in planned.getvalue() \
                    or fix_code or not gone.is_file() or "applied the recorded preset again" not in fixed.getvalue():
                problems.append(f"ghm fix on a preset-only workspace did not apply its preset again: {planned.getvalue()!r} {fixed.getvalue()!r}")
            # ghm fix at session start (Max, 2026-12-18): the doctor's start hook runs it when a fault is one it mends,
            # says so in one line, and is silent at the next start, when nothing is left to repair
            gone.unlink(missing_ok=True)
            start = lambda: subprocess.run([sys.executable, "-B", str(tool("doctorGHM.py")), "--start", str(only)],  # noqa: E731
                                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                                           stdin=subprocess.DEVNULL, timeout=ALONE_TIMEOUT, env=settled)
            started = beside.submit(lambda: (start(), start()))        # judged at the end
            rows = tuned({"sources": {"result:Bash": {"tokens": 900, "rent": 9000}, "hook_success:Stop": {"tokens": 5, "rent": 50},
                                      "hook_success:PreToolUse:Bash": {"tokens": 40, "rent": 400}}},
                         {"board": {"slots": [{"id": "PreToolUse:a", "event": "PreToolUse"}, {"id": "PreToolUse:b", "event": "PreToolUse", "mode": "quiet"},
                                              {"id": "Stop:c", "event": "Stop"}]}, "last": {"PreToolUse:b": {"kept": 30, "ms": 4}}})
            if [row["event"] for row in rows] != ["PreToolUse", "Stop"] or [slot["id"] for slot in rows[0]["slots"]] != ["PreToolUse:b", "PreToolUse:a"] \
                    or rows[0]["slots"][1]["kept"] is not None:
                problems.append(f"tune did not rank hook events by rent with their slots, dearest slot first, tools left out: {rows}")
            # tune's threshold is the bench's: a slot's piece found from its command, and the bench's word for it carried
            piece_dir = Path(tmp) / "loadout" / "kits" / "x" / "x.cut"
            piece_dir.mkdir(parents=True)
            (piece_dir / "install.py").write_text("", encoding="utf-8")
            (piece_dir / "cut.py").write_text("", encoding="utf-8")
            if hook_piece('python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cut.py" x', {"cut.py": piece_dir / "cut.py"}) != "x.cut" \
                    or hook_piece("rtk hook claude", {"cut.py": piece_dir / "cut.py"}):
                problems.append("tune's hook_piece did not find the piece a hook command runs, or found one where there is none")
            rows = tuned({"sources": {"hook_success:Stop": {"tokens": 5, "rent": 50}}},
                         {"hooks": [{"id": "Stop:cut", "event": "Stop", "piece": "x.cut"}, {"id": "Stop:own", "event": "Stop", "piece": ""}]},
                         worth={"x.cut": {"verdict": "SIMPLIFY", "needs": ""}})
            if [(slot["id"], slot["worth"]) for slot in rows[0]["slots"]] != [("Stop:cut", "SIMPLIFY"), ("Stop:own", "NOT A PIECE")] \
                    or "nothing can" not in rows[0]["slots"][1]["needs"]:
                problems.append(f"tune did not carry the bench's worth to each slot: {rows}")
            unmeasured = bench_worth({"no.such.piece"}, {"no.such.piece": []})["no.such.piece"]
            if unmeasured["verdict"] != "UNMEASURED" or not unmeasured["needs"]:
                problems.append(f"tune's bench_worth called a piece with no leave-one-out arm measured, or said nothing it needs: {unmeasured}")
            if (home() / "workshop" / "bench" / "usage.d").is_dir() and not any(worth["arms"] for worth in bench_worth({p.parent.name for p in (home() / "loadout" / "kits").rglob("install.py")}, {}).values()):
                problems.append("tune's bench_worth found no leave-one-out arm in the bench's own rows: it does not read them")
            mine = repo / "notes.md"
            mine.write_text("the owner's own file\n", encoding="utf-8")
            files = lambda: sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts)  # noqa: E731
            before = files()
            with contextlib.redirect_stdout(io.StringIO()):
                take_out(repo, False)
            if files() != before:
                problems.append("uninstall without --yes changed the workspace")
            hook_copy = next(iter(sorted((repo / ".claude" / "hooks").glob("*.py"))), None)
            if hook_copy:
                hook_copy.write_text(hook_copy.read_text(encoding="utf-8") + "# the owner's edit\n", encoding="utf-8")
            own_settings = read_json(repo / ".claude" / "settings.json")     # a hook of the owner's own, then `ghm context adopt`
            own_settings.setdefault("hooks", {}).setdefault("Stop", []).append(
                {"hooks": [{"type": "command", "command": "python tools/mine.py"}]})
            (repo / ".claude" / "settings.json").write_text(json.dumps(own_settings), encoding="utf-8")
            subprocess.run([sys.executable, "-B", str(tool(BOARD_TOOL)), "adopt", str(repo)], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
            boarded = (repo / ".claude" / "switchboard.json").is_file()
            with contextlib.redirect_stdout(io.StringIO()):
                take_out(repo, True)
            settings = read_json(repo / ".claude" / "settings.json")
            left = [hook.get("command") for groups in settings.pop("hooks", {}).values() for group in groups for hook in group["hooks"]]
            if not boarded or left != ["python tools/mine.py"] or (repo / ".claude" / "switchboard.json").exists():
                problems.append(f"uninstall on a switchboard did not leave the owner's own hook, plain and alone: {left}")
            if settings.get("hooks") or (repo / "config" / "stack.txt").exists() or not mine.is_file():
                problems.append(f"uninstall --yes left hooks or the record, or took the owner's file: {settings.get('hooks')}")
            if hook_copy and not hook_copy.is_file():
                problems.append("uninstall took out a hook file the owner had changed")
            if not any((DATA / "backups").glob("ws-*-uninstall.zip")):
                problems.append("uninstall saved no backup")
            if repo.resolve() in tracked():
                problems.append("uninstall left the workspace tracked")
            # Windows: a package update is handed to a script that runs after this ghm closes (os error 32)
            packaged_home = Path(tmp) / "packaged" / "home"
            (packaged_home / "loadout").mkdir(parents=True)
            os.environ["GHM_HOME"] = str(packaged_home)
            launched: list = []
            with contextlib.redirect_stdout(io.StringIO()) as told:
                code = update(["--no-apply"], system="nt", launch=launched.append)
            script = DATA / "update.cmd"
            text = script.read_bytes().decode("utf-8") if script.is_file() else ""       # bytes: the line ends as written
            if code != 0 or launched != [["cmd.exe", "/c", str(script)]]:
                problems.append(f"update on Windows did not hand off to a new window ({code}, {launched})")
            if not all(part in text for part in ("goto again", "setup --force --quiet", "update --after-package --no-apply",
                                                  "\r\n")) or "githubmaster" not in text:
                problems.append("the hand-off script lacks the retry, the setup, the apply or CRLF lines")
            if "new window" not in told.getvalue():
                problems.append("update on Windows did not say where the update goes on")
            launched.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                code = update(["--after-package", "--no-apply"], system="nt", launch=launched.append)
            if code != 0 or launched:
                problems.append("update --after-package updated the package again, or handed off again")
            os.environ.pop("GHM_HOME", None)
            only = Path(tmp) / "preset-only"             # a folder on the default preset records no stack: `update` refused it until 2026-12-31
            (only / ".claude" / "state").mkdir(parents=True, exist_ok=True)
            (only / ".claude" / "preset.txt").write_text("keel\n[]\n", encoding="utf-8")
            asked = [renewed(only)]
            (only / ".claude" / "state" / "preset-local.json").write_text("{}", encoding="utf-8")
            (only / "config").mkdir()
            (only / "config" / "stack.txt").write_text("lean\n", encoding="utf-8")
            asked.append(renewed(only))
            again = ("presets/presetGHM.py", "apply", "keel", str(only))
            if asked != [[again], [("applyGHM.py", str(only)), (*again, "--local")]]:
                problems.append(f"update does not bring a preset up to date the way it was applied: {asked}")
            problems.extend(serve_problems(Path(tmp)))
            table = Path(tmp) / "STACKS.md"          # ghm plan's measured line (#21): the stack file's row, not a namesake
            table.write_text("| stack | pieces | holds | read at start | per edit |\n|---|---|---|---|---|\n"
                             "| **lean** | seed.base | ✓ | 9 bytes | 1 hooks |\n| **stack lean** | deny.base | ✓ | 80 bytes | 0 hooks |\n",
                             encoding="utf-8")
            said = stack_measured("lean", table)
            if "80 bytes" not in said or "9 bytes" in said or stack_measured("nope", table) or stack_measured("lean", Path(tmp) / "none.md"):
                problems.append(f"plan's measured line is wrong: {said!r}")
            if clinic_count(Path(tmp), lambda: "acupuncturist  findings\n  .git  a stale lock  needle: rm x\n") != 1 \
                    or clinic_count(Path(tmp), lambda: (_ for _ in ()).throw(subprocess.TimeoutExpired("c", 1))) is not None:
                problems.append("api status's clinic count does not count needle lines, or a slow clinic was waited for")
            from unittest import mock
            import warmrun
            import threading
            from types import SimpleNamespace
            row = {"began": None, "in": 1, "write": 2, "read": 900, "out": 4}
            told = SimpleNamespace(rows_for=lambda repo: [row], by_week=lambda rows: [], scoreboard=lambda rows: [])
            with mock.patch.dict(globals(), own_tools=lambda: (None, None, None, told)):
                got = api("usage", [tmp])["sessions"][0]
            if (got.get("tokens"), got.get("fresh")) != (907, 7):
                problems.append(f"api usage does not give tokens and fresh (without cache reads): {got}")
            both = threading.Barrier(2, timeout=10)          # one clinic at a time would leave the first waiting alone
            seen = lambda repo, clinic=True: {"exists": True, "path": str(repo)}               # noqa: E731
            with mock.patch.dict(globals(), clinic_count=lambda repo: both.wait() * 0 + 1, workspace_state=seen):
                try:
                    counts = [state["clinic_findings"] for state in workspace_states([tmp, tmp])]
                except threading.BrokenBarrierError:
                    counts = None
            if counts != [1, 1]:
                problems.append(f"api status runs the workspaces' clinics one after another: {counts}")
            slow, pid = Path(tmp) / "slow.py", Path(tmp) / "slow.pid"      # a slow clinic is stopped with the clinician it started
            slow.write_text("import subprocess, sys, time\nkid = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                            f"open({str(pid)!r}, 'w').write(str(kid.pid))\ntime.sleep(60)\n", encoding="utf-8")
            with mock.patch.dict(globals(), tool=lambda name: slow, CLINIC_WAIT=3):
                counted = clinic_count(Path(tmp))
            if counted is not None or warmrun.running(int(pid.read_text(encoding="utf-8"))):
                problems.append("api status stopped a slow clinic and left the clinician it had started running")
            first, second = started.result()
            if first.returncode or not gone.is_file() or len(first.stdout.splitlines()) != 1 \
                    or "ghm fix repaired" not in first.stdout or second.stdout.strip():
                problems.append(f"the doctor's start hook did not run ghm fix in one line, then keep quiet: {first.stdout!r} {second.stdout!r}")
        finally:
            DATA = real
            os.environ.pop("GHM_OWNER", None)
    # unwire takes out the hook a rehearsal wrote, however it is spelled now, and never a person's script of the same
    # name in a folder of their own (read by the name alone, that one went too: the lace's attack round 16)
    group = lambda line: {"hooks": [{"type": "command", "command": line}]}                       # noqa: E731
    wrote_line, theirs = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/a.py"', "python tools/a.py"
    left, taken = unwire({"hooks": {"Stop": [group(theirs), group("python -B .claude/hooks/a.py"), group(wrote_line)]}}, {"hooks": {"Stop": [group(wrote_line)]}})
    if taken != 2 or left.get("hooks") != {"Stop": [group(theirs)]}:
        problems.append(f"unwire took {taken} hook groups and left {left.get('hooks')}: a person's tools/a.py is not the rehearsal's a.py")
    # a half-applied stack: the hook of a file uninstall deletes goes too, and a person's own hooks stay
    mine = [group("python tools/.claude/hooks/a.py"), group("python .claude/hooks/a.pyw"), group("echo hi")]
    left = {"hooks": {"Stop": [group(wrote_line), group("python ./.claude/hooks/a.py"), *mine], "Start": [group(wrote_line)]}}
    taken = drop_dead(left, [".claude/hooks/a.py"])
    if taken != 3 or left != {"hooks": {"Stop": mine}}:
        problems.append(f"drop_dead took {taken} hooks and left {left}")
    # one setting on its own goes when it still holds what the rehearsal wrote, and stays when the owner changed it
    left, taken = unwire({"outputStyle": "Emote", "agent": "mine", "model": "x"}, {"$schema": "s", "outputStyle": "Emote", "agent": "lead"})
    if taken != 1 or left != {"agent": "mine", "model": "x"}:
        problems.append(f"unwire took {taken} single settings and left {left}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        (repo / ".git" / "hooks").mkdir(parents=True)
        (repo / ".git" / "ghm-githooks").mkdir()
        ours = "#!/bin/sh\n# GithubMaster: runs the guard copied into the git folder. x\nPY=x\nexec x\n"
        for name, text in (("pre-push", ours), ("pre-commit", ours + "make lint\n"), ("pre-rebase", "#!/bin/sh\nexit 0\n")):
            (repo / ".git" / "hooks" / name).write_text(text, encoding="utf-8")
        (repo / ".git" / "ghm-githooks" / "a.py").write_text("", encoding="utf-8")
        (repo / "kept").mkdir()
        tail = "`: added by x.y; that piece's docstring in GithubMaster says what it is.\n"
        (repo / "README.md").write_text(f"# Mine\n\n- `lost/{tail}\n- `kept/{tail}\n- `lost/`: my own line\n", encoding="utf-8", newline="\n")
        if less_added(repo / "README.md").decode() != f"# Mine\n\n- `kept/{tail}\n- `lost/`: my own line\n":
            problems.append(f"uninstall's README edit is wrong: {less_added(repo / 'README.md')}")
        if [path.name for path in own_git_hooks(repo)] != ["pre-push", "a.py"]:
            problems.append(f"uninstall's own git hooks are misjudged: {own_git_hooks(repo)}")
        missing = str(repo / "no such")
        for words in (["usage", missing], ["track", missing], ["plan", missing], ["uninstall", missing], ["tune", missing]):
            if not not_a_folder(words):
                problems.append(f"`ghm {' '.join(words[:1])}` takes a folder that is not there")
        if not_a_folder(["usage", str(repo)]):
            problems.append("a folder that is there was refused")
    problems += hear_list_faults()
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("GHM " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except BrokenPipeError:
        # the reader stopped early (`ghm api pieces | head`): no traceback, and no second one at exit (Python docs)
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(1)
