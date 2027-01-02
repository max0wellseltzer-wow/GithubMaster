"""Builds GithubMaster's Claude Code plugins from pieces, so a piece runs in any repo with no install step.

    python loadout/plugins/pluginGHM.py build [plugin]    write each plugin's hooks.json and the manifests
    python loadout/plugins/pluginGHM.py check [plugin]    write nothing; exit 1 if build would change a file
    python loadout/plugins/pluginGHM.py export <plugin> <folder>   a standalone copy for the public directory
    python loadout/plugins/pluginGHM.py from-stack <stack> [--name <plugin>] [--plan]   a stack as a plugin
    python loadout/plugins/pluginGHM.py smoke [plugin] [--export] [--native]   every hook run as a plugin runs it, against
               a sandbox repo; --export: from a fresh public copy of each; --native: with the C++ program built first
    python loadout/plugins/pluginGHM.py threads <file.zip>   keel for Claude Code project threads, to upload, and the
               variables its cloud environment needs
    python loadout/plugins/pluginGHM.py --selftest

A plugin is `loadout/plugins/<plugin>/pieces.txt` (one piece per line, as a stack names it) plus its optional
`skills.txt` (one `.claude/skills/<name>` per line). The plugin's root is GithubMaster's own root, so each
hook runs the piece's own file (`${CLAUDE_PLUGIN_ROOT}/loadout/...`) and nothing is copied twice.

`build` installs each piece in a throwaway repo and keeps it only when its installer added hooks and nothing
else: a plugin carries hooks and skills, not deny rules, env or files a session reads. A kept hook's script must
pass its own --selftest where it lies. Each piece left out is printed with the reason. A piece is in one
plugin only: two plugins that both ran it would run it twice. It writes `loadout/plugins/<plugin>/hooks.json`
and this file's entries in `.claude-plugin/marketplace.json`, so `claude plugin marketplace add <this repo>`
finds them. Every plugin's root is this repo, so each entry is `"strict": false` with its own hooks written in
it: the entry is the whole manifest (a hooks path there loads nothing: `claude plugin details` counts 0), and
there is no root plugin.json (it could name one plugin only). hooks.json stays the source `export` reads.

`from-stack` makes a plugin of any stack in loadout/stacks/: `ghm-<stack>` unless --name says otherwise. It writes
`<plugin>/pieces.txt` with the pieces kept, and each piece left out as a comment with its reason (deny rules, env,
files a session reads, a hook run by this PC's own path, a piece another plugin already carries), then builds that
plugin. --plan prints the same and writes nothing. Run it again after the stack changes: it rewrites only a list
it made itself.

Because every plugin's root is this repo, Claude Code also loads what sits at the repo root in a plugin's default
places (a server in .mcp.json, agents/, commands/, skills/ and the rest of AUTOLOADED) into every plugin, whatever
its entry says. `build` and `check` refuse while any is there.

`smoke` runs each built hook's own command the way Claude Code runs a plugin's: CLAUDE_PLUGIN_ROOT is this repo,
CLAUDE_PROJECT_DIR a fresh sandbox repo, HOME a fresh folder, one plain event of its kind on stdin. A hook fails
when it raises, exits other than 0 or 2, or writes a file under loadout/ or in this repo's git folder: a plugin's
hook must keep to the session's repo. A selftest runs where the script lies, so it cannot see that; smoke can
(on 2026-12-04 it caught shutdown_stub writing its stub into GithubMaster's git folder). Another git command run in
this repo at the same time can be counted as a hook's write: run it again before believing one.
"""

from __future__ import annotations

import functools
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = HERE.parent
ROOT = LOADOUT.parent
OWNER = "max0wellseltzer-wow"
HOOKED = re.compile(r'"?(?:\$CLAUDE_PROJECT_DIR|\$\{CLAUDE_PROJECT_DIR[^}]*\})?/?\.claude/hooks/([\w.-]+)"?')
RUN = 'sh "${CLAUDE_PLUGIN_ROOT}/loadout/plugins/run.sh" '
CHECK = {"matcher": "startup", "hooks": [{"type": "command", "command": RUN + "--check"}]}
ABOUT = {"ghm-lean": "GithubMaster's savers and catches as hooks in any repo: shorter output, a state packet and "
                     "compaction that keep the work, a warm cache, tests without a turn, what was not found, and "
                     "the orbit checks (swallowed hook errors, apology loops, claimed files, unbacked test claims, "
                     "the way back after a destructive command, a question left unanswered, a long silence, stray "
                     "__pycache__).",
         "ghm-guard": "GithubMaster's guards as hooks in any repo: no push to main, no secret written or printed, "
                      "no huge or binary write, no command failing the same way again and again, no slow command cut "
                      "by its time limit, no edit going in "
                      "circles; scope, dry and work-in-progress limits; and the way back (undo of any edit, a "
                      "savepoint at every prompt, a warning when a deleted file is made again).",
         "ghm-find": "GithubMaster's finders as hooks in any repo: a reread, a repeated search or a big whole-file "
                     "read costs one line, not the file; a question already answered, an error already fixed, the "
                     "files that change together and the files touched last come back on their own.",
         "ghm-guide": "GithubMaster's session rhythm as hooks in any repo: numbered steps for how-to prompts, words "
                      "explained, a frustrated owner noticed; one goal, a time box, savepoint nudges and usage "
                      "warnings; and each session picks up where the last ended (new commits, new TODOs, a resume "
                      "note, dated notes, the last prompts)."}
KEYWORDS = {"ghm-lean": ["tokens", "context", "hooks", "checks"], "ghm-guard": ["safety", "guards", "undo", "hooks"],
            "ghm-find": ["tokens", "search", "memory", "hooks"], "ghm-guide": ["focus", "handoff", "steps", "hooks"]}


def lines(path: Path) -> list:
    if not path.is_file():
        return []
    return [ln.split("#")[0].strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.split("#")[0].strip()]


def servers(folder: Path) -> dict | None:
    """The MCP servers a plugin registers: `<plugin>/mcp.json` ({"mcpServers": {...}}), written into its marketplace
    entry. Never a root .mcp.json (it would load into every plugin: AUTOLOADED). A server's file is named from
    ${CLAUDE_PLUGIN_ROOT} (this repo), like a hook's. None when the plugin has no mcp.json."""
    path = folder / "mcp.json"
    if not path.is_file():
        return None
    found = json.loads(path.read_text(encoding="utf-8")).get("mcpServers") or {}
    for name, entry in found.items():
        for arg in [entry.get("command", "")] + list(entry.get("args", [])):
            if "${CLAUDE_PLUGIN_ROOT}/" in arg and not (LOADOUT.parent / arg.split("${CLAUDE_PLUGIN_ROOT}/", 1)[1]).is_file():
                raise SystemExit(f"{folder.name}/mcp.json: server {name} runs {arg}, which is not in GithubMaster")
    return found or None


def source(piece: Path, name: str) -> Path | None:
    """The file in GithubMaster an installer copied to .claude/hooks/<name>."""
    if (piece / name).is_file():
        return piece / name
    if name == "hookkit.py":
        return LOADOUT / "kits" / "hookkit.py"
    found = [p for p in sorted(LOADOUT.rglob(name)) if (p.parent / "install.py").is_file()]
    return found[0] if found else None


def selftest_ok(script: Path) -> bool:
    if "--selftest" not in script.read_text(encoding="utf-8", errors="replace"):
        return True
    run = subprocess.run([sys.executable, "-S", "-B", str(script), "--selftest"], capture_output=True, text=True,
                         timeout=300, cwd=str(ROOT))
    return run.returncode == 0


PROBE = ("import json, runpy, sys; g = runpy.run_path(sys.argv[1], run_name='ghm_probe'); "
         "print(json.dumps(None if g.get('ROOT') is None else str(g['ROOT'])))")


def roots_in_session(script: Path, repo: Path) -> bool:
    """A script that keeps a module-level ROOT must take it from the session (CLAUDE_PROJECT_DIR), as a plugin runs
    it: from its own folder outside the repo. One found by walking up from __file__ guards the plugin's cache, and
    lets everything through (rule_guard, goal_line, compact_keep, shutdown_stub and rebuild_notice did, to 2026-12-04)."""
    run = subprocess.run([sys.executable, "-S", "-B", "-c", PROBE, str(script)], capture_output=True, text=True,
                         timeout=60, cwd=str(repo), env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
    if run.returncode:
        return True             # nothing to judge: a module that will not load alone is its selftest's business
    found = json.loads(run.stdout.strip().splitlines()[-1] or "null")
    return found is None or Path(found).resolve() == Path(repo).resolve()


@functools.lru_cache(maxsize=None)        # pages(), readme() and from-stack ask for one piece more than once a run
def take(line: str) -> tuple:
    """(hooks of one piece with plugin paths, None) or (None, why it is left out)."""
    name, *args = line.split()
    piece = LOADOUT / name
    if not (piece / "install.py").is_file():
        return None, "no such piece"
    tmp = Path(tempfile.mkdtemp(prefix="plugin-"))
    try:
        subprocess.run(["git", "init", "-q", str(tmp)], capture_output=True)
        run = subprocess.run([sys.executable, "-B", str(piece / "install.py"), str(tmp), *args], capture_output=True,
                             text=True, timeout=300)
        if run.returncode:
            return None, "installer failed: " + (run.stderr or run.stdout).strip()[-200:]
        settings_file = tmp / ".claude" / "settings.json"
        settings = json.loads(settings_file.read_text(encoding="utf-8-sig")) if settings_file.is_file() else {}
        if set(settings.get("env", {})) <= {"GHM_OWNER"}:      # every merge names the owner; not a setting
            settings.pop("env", None)
        extra = sorted(set(settings) - {"$schema", "hooks"})
        if extra:
            return None, "sets " + ", ".join(extra)
        others = sorted(str(p.relative_to(tmp)) for p in tmp.rglob("*") if p.is_file() and ".git" not in p.parts
                        and p != settings_file and p.parent != tmp / ".claude" / "hooks")
        if others:
            return None, "writes " + ", ".join(others[:3])
        hooks, bad = settings.get("hooks", {}), []

        def to_plugin(match: re.Match) -> str:
            found = source(piece, match.group(1))
            if not found:
                bad.append(match.group(1))
                return match.group(0)
            if not selftest_ok(found):
                bad.append(match.group(1) + " (its selftest fails in place)")
            elif not roots_in_session(found, tmp):
                bad.append(match.group(1) + " (its ROOT is its own folder, not the session's repo)")
            return '"${CLAUDE_PLUGIN_ROOT}/' + found.relative_to(ROOT).as_posix() + '"'

        for groups in hooks.values():
            for group in groups:
                for hook in group.get("hooks", []):
                    old = hook.get("command", "")
                    named = HOOKED.search(old)
                    hook["command"] = HOOKED.sub(to_plugin, old)
                    if hook["command"].startswith("python "):     # run.sh finds a Python 3 that works on any
                        hook["command"] = RUN + hook["command"][len("python "):]   # system (python3, python, py -3)
                    if named:       # a repo that has the piece installed runs its own copy: never the hook twice
                        hook["command"] = (f'[ -f "$CLAUDE_PROJECT_DIR/.claude/hooks/{named.group(1)}" ] || '
                                           + hook["command"])
        if bad:
            return None, "cannot run in place: " + ", ".join(bad)
        here = sorted({h["command"] for groups in hooks.values() for g in groups for h in g.get("hooks", [])
                       if ROOT.as_posix() in h.get("command", "").replace("\\", "/") or str(tmp) in h.get("command", "")})
        if here:          # readyGHM's start hook runs GithubMaster's own file by this PC's path: nowhere else
            return None, "runs a file by this PC's own path: " + here[0][:120]
        if not hooks:
            return None, "adds no hook"
        return hooks, None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def plugins() -> list:
    return sorted(p.name for p in HERE.iterdir() if (p / "pieces.txt").is_file())


ABOUT_LINE = "# About: "         # a plugin made by from-stack says what it is here: its stack's own top comment


def about(plugin: str) -> str:
    """What a plugin is: its line in ABOUT, else the `# About:` line of its pieces.txt, else its name."""
    listing = HERE / plugin / "pieces.txt"
    said = [ln[len(ABOUT_LINE):].strip() for ln in (listing.read_text(encoding="utf-8").splitlines()
                                                    if listing.is_file() else []) if ln.startswith(ABOUT_LINE)]
    return ABOUT.get(plugin) or (said[0] if said else plugin)


# What Claude Code loads from a plugin's root by itself, whatever its marketplace entry says. Every ghm-* plugin's
# root is this repo, so each of these at the repo root would ship in all of them. Seen 2026-12-03 in a scratch HOME:
# a server in the root .mcp.json, a root agents/, commands/ and skills/ all came up in `claude plugin details
# ghm-lean`, and "mcpServers": {}, "agents": [], "commands": [], "skills": [] in its entry stopped none of them.
AUTOLOADED = (".mcp.json", ".lsp.json", "settings.json", "hooks/hooks.json", "agents", "commands", "skills",
              "output-styles", "monitors", "bin")


def root_loads(root: Path) -> list:
    """What a plugin whose source is `root` would load besides its own entry: one line for each thing found."""
    found = []
    for rel in AUTOLOADED:
        path = root / rel
        if path.is_dir():
            files = sorted(p.relative_to(root).as_posix() for p in path.rglob("*") if p.is_file())
            found += [f"{rel}/ holds {', '.join(files[:3])}" + (" ..." if len(files) > 3 else "")] * bool(files)
        elif path.is_file() and rel in (".mcp.json", ".lsp.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig") or "{}")
            except ValueError:
                found.append(f"{rel} is not JSON; Claude Code may still read it")
                continue
            data = data if isinstance(data, dict) else {"?": data}
            servers = {**(data.get("mcpServers") or {}), **{k: v for k, v in data.items() if k != "mcpServers"}}
            found += [f"{rel} names servers: {', '.join(sorted(servers))}"] * bool(servers)
        elif path.is_file():
            found.append(f"{rel} is there")
    return found


def refuse_root() -> list:
    """Why build and check must stop: the repo root holds what would load into every plugin."""
    found = root_loads(ROOT)
    return [f"REFUSED: every plugin here has this repo's root as its source, so Claude Code would load these into "
            f"each of them: {'; '.join(found)}. Take them out of the root. A server only this PC's sessions need: "
            "`claude mcp add --scope local`."] if found else []


def from_stack(stack: str, plugin: str | None = None, plan: bool = False, say=print) -> int:
    """Make (or bring up to date) loadout/plugins/<plugin>/ from a stack: the pieces kept, those left out and why."""
    apply = settings_merge_tool("applyGHM")
    plugin = plugin or f"ghm-{stack}"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", plugin):
        say(f"REFUSED: {plugin!r} is not a plugin name (lowercase letters, digits, dashes)")
        return 2
    pieces = apply.read_stack(stack)          # SystemExit with the stacks there are, for a name that is not one
    made = f"# Made from stack {stack} by `pluginGHM.py from-stack {stack}`; run it again after the stack changes."
    listing = HERE / plugin / "pieces.txt"
    if listing.is_file() and made not in listing.read_text(encoding="utf-8"):
        say(f"REFUSED: {listing.relative_to(ROOT).as_posix()} was not made from stack {stack}; give another --name")
        return 2
    owners = {ln.split()[0]: other for other in plugins() if other != plugin
              for ln in lines(HERE / other / "pieces.txt")}
    kept, left, seen = [], [], set()
    for piece, args in pieces:
        line = " ".join([piece] + [shlex.quote(a) for a in args])
        if piece in seen:
            continue
        seen.add(piece)
        if piece in owners:
            why = f"carried by {owners[piece]}: install that plugin too"
        else:
            hooks, why = take(line)
        say(f"  {'left out' if why else 'kept':9} {line}" + (f"   ({why})" if why else ""))
        (left.append(f"# left out: {line}   ({why})") if why else kept.append(line))
    say(f"{plugin}: {len(kept)} kept, {len(left)} left out of stack {stack}'s {len(seen)} pieces")
    if not kept:
        say("REFUSED: no piece of this stack can be a plugin hook; nothing written")
        return 1
    if plan:
        return 0
    stop = refuse_root()
    if stop:
        say(stop[0])
        return 1
    listing.parent.mkdir(parents=True, exist_ok=True)
    listing.write_text("\n".join([made, ABOUT_LINE + (apply.meant_for(stack) or f"stack {stack} as a plugin"),
                                   "# One piece per line, as a stack names it. Left out: a plugin carries hooks only.",
                                   *kept, *left]) + "\n", encoding="utf-8")
    for path, text in pages(plugin, say=lambda *_: None).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    say(f"wrote {listing.parent.relative_to(ROOT).as_posix()}/ and its entry in .claude-plugin/marketplace.json. "
        f"To use it: claude plugin marketplace add <this repo>, then claude plugin install {plugin}@githubmaster")
    return 0


@functools.lru_cache(maxsize=None)        # one module a run, so a selftest can stand in for its parts
def settings_merge_tool(name: str):
    """A GithubMaster tool imported by path (loadout/<name>.py), as one installer imports another."""
    sys.path.insert(0, str(LOADOUT))
    import settings_merge
    return settings_merge.piece(LOADOUT / f"{name}.py")


def shared(listed: dict) -> list:
    """Each piece {plugin: [lines]} names in two plugins: two plugins that both ran it would run it twice."""
    owner, out = {}, []
    for plugin, pieces in listed.items():
        for line in pieces:
            name = line.split()[0]
            if name in owner:
                out.append(f"{name} is in {owner[name]} and {plugin}: one plugin each")
            owner.setdefault(name, plugin)
    return out


def pages(only: str | None = None, say=print) -> dict:
    """Every file build writes: {path: text}."""
    out, entries = {}, []
    twice = shared({plugin: lines(HERE / plugin / "pieces.txt") for plugin in plugins()})
    if twice:
        raise SystemExit("; ".join(twice))
    for plugin in plugins():
        folder = HERE / plugin
        merged = {}
        if only not in (None, plugin) and (folder / "hooks.json").is_file():     # built before: keep what it holds
            merged = json.loads((folder / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        else:
            for line in lines(folder / "pieces.txt"):
                hooks, why = take(line)
                say(f"  {'kept' if hooks else 'left out':9} {line}" + (f"   ({why})" if why else ""))
                for event, groups in (hooks or {}).items():
                    merged.setdefault(event, []).extend(groups)
            merged.setdefault("SessionStart", []).insert(0, CHECK)     # no Python: the owner is told how to get it
            out[folder / "public" / "README.md"] = readme(plugin, merged)   # the public copy's README, kept current
            out[folder / "hooks.json"] = json.dumps({"description": about(plugin), "hooks": merged},
                                                    indent=1) + "\n"
        entry = {"name": plugin, "source": "./", "description": about(plugin), "version": "1.0.0",
                 "author": {"name": OWNER}, "category": "productivity",
                 "homepage": f"https://github.com/{OWNER}/GithubMaster", "keywords": KEYWORDS.get(plugin),
                 "strict": False, "hooks": merged or None,
                 "skills": lines(folder / "skills.txt") or None, "mcpServers": servers(folder)}
        entries.append({k: v for k, v in entry.items() if v is not None})
    # The marketplace also lists plugins that live in apps/: only this file's own entries are written, in place
    market_file = ROOT / ".claude-plugin" / "marketplace.json"
    market = json.loads(market_file.read_text(encoding="utf-8")) if market_file.is_file() else \
        {"name": "githubmaster", "owner": {"name": OWNER}, "plugins": []}
    ours = {e["name"]: e for e in entries}
    gone = {p["name"] for p in market.get("plugins", []) if p.get("source") == "./"} - set(plugins())
    for name in sorted(gone):       # a plugin folder taken away takes its entry with it; apps/ entries are not ours
        say(f"  removed   {name}   (no loadout/plugins/{name}/pieces.txt)")
    kept = [ours.pop(p["name"], p) for p in market.get("plugins", []) if p["name"] not in gone]
    market["plugins"] = kept + list(ours.values())
    out[market_file] = json.dumps(market, indent=2, ensure_ascii=False) + "\n"
    return out


PRIVATE = [(re.compile(r"\bMax's\b"), "the owner's"), (re.compile(r"\bMax\b"), "the owner")]
SECRET = re.compile(r"[\w.+-]+@gmail\.com|[A-Za-z]:[/\\]Users[/\\]\w{2,}|[A-Za-z]:[/\\]GithubMaster", re.I)   # C:\\Users\\x: an example


EVENT = {"PreToolUse": "before a tool", "PostToolUse": "after a tool", "PostToolUseFailure": "after a failed tool",
         "UserPromptSubmit": "at each prompt", "SessionStart": "at start", "SessionEnd": "at end", "Stop": "at stop",
         "PreCompact": "before a compaction", "SubagentStart": "at a subagent's start",
         "PreModelSwitch": "before a /model switch"}


def ported(plugin: str, hooks: dict | None = None) -> list:
    """The plugin's hooks that native/ holds in C++ (GHM_HOOK(<script stem>)): what runs fast for it. `hooks` are the
    ones being built; without them, those its hooks.json holds (none yet for a plugin never built)."""
    held = set(re.findall(r"^GHM_HOOK\((\w+)\)", "".join(f.read_text(encoding="utf-8") for f in
                                                          sorted((HERE / "native").glob("*.cpp"))), re.M))
    built = HERE / plugin / "hooks.json"
    text = json.dumps(hooks) if hooks is not None else built.read_text(encoding="utf-8") if built.is_file() else ""
    return sorted(held & set(re.findall(r"/(\w+)\.py", text)))


def readme(plugin: str, built: dict | None = None) -> str:
    """A public README from the pieces' own first docstring lines. build writes it to <plugin>/public/README.md.
    `built`: the hooks being written now, so the native count is this build's, not the last one's."""
    rows = []
    for line in lines(HERE / plugin / "pieces.txt"):
        hooks, _ = take(line)
        if not hooks:
            continue
        doc = (LOADOUT / line.split()[0] / "install.py").read_text(encoding="utf-8").split('"""')[1].strip()
        what = re.sub(r"^Installs? [^:]*:\s*", "", doc.splitlines()[0]).rstrip(".")
        what = what[:1].upper() + what[1:]                     # one style for every row: a sentence
        for pattern, plain in PRIVATE:
            what = pattern.sub(plain, what)
        when = ", ".join(dict.fromkeys(EVENT.get(e, e) for e in hooks))
        rows.append(f"| {line.split()[0].rsplit('/', 1)[-1]} | {when} | {what.replace('|', '/')} |")
    return (f"# {plugin}\n\n[![ci](https://github.com/{OWNER}/{plugin}/actions/workflows/ci.yml/badge.svg)]"
            f"(https://github.com/{OWNER}/{plugin}/actions/workflows/ci.yml) ![license: MIT](https://img.shields.io/"
            f"badge/license-MIT-blue.svg)\n\n{about(plugin)}\n\nNo fixed context cost: every part is a "
            "hook, run by Claude Code on your machine; a hook adds text to the session only when it has something to "
            "say. Standard-library Python 3 only; no network.\n\n## Install\n\nIn Claude Code, type these two "
            "commands, one after the other:\n\n"
            f"    /plugin marketplace add {OWNER}/{plugin}\n    /plugin install {plugin}@{plugin}\n\n"
            "Then start a new session: the hooks are on.\n\n"
            "Needs Python 3.9 or newer (found as `python3`, `python` or `py -3`; the Windows Store stub is skipped) "
            "and `git`. Works on Windows (in Git Bash, which Claude Code runs hooks in), macOS and Linux. With no "
            "working Python, the first session says how to install it, and the hooks stay off.\n\n"
            "## What it does\n\n| Hook | When | What |\n|---|---|---|\n" + "\n".join(rows) + "\n\n"
            "Each script's docstring is its documentation; each runs `python <script> --selftest`.\n\n"
            + (f"## Fast mode (automatic)\n\nWhen your machine has a C++ compiler (`c++`, `g++` or `clang++`), the "
            f"first session builds `ghm`, a native program, in the background. {len(ported(plugin, built))} of these hooks "
            "are in it; each then runs in about 6 ms in "
            "place of about 45 ms for Python, with the same answers: `loadout/plugins/native/parity.py` proves it, "
            "in CI on Linux, macOS and Windows. With no compiler, or until the build is done, every hook runs as "
            "Python. `sh loadout/plugins/run.sh --native` shows what is native; `GHM_NATIVE=0` turns it off. See "
            "`loadout/plugins/native/README.md`.\n\n" if ported(plugin, built) else "")
            + "## Data\n\nThe hooks read the event Claude Code gives them, the repo and, for some, the session's "
            "transcript. They keep small state files in the repo's git folder (`.git/`) or the system's temp folder, "
            "and the native program in `~/.cache/ghm` (or the plugin's data folder). Nothing leaves your machine: no "
            "hook uses the network.\n\n## License\n\nMIT. See `LICENSE`.\n")


def public_files(plugin: str, tested: list) -> dict:
    """The public repo's own files: line ends kept LF (sh fails on CRLF), its CI, its changelog."""
    selftests = "\n".join(f"          python -S -B {rel} --selftest" for rel in tested)
    native = """      - name: the native program gives the same answers as the Python hooks
        run: |
          case "$RUNNER_OS" in
            Windows) g++ -O2 -std=c++17 -Wall -Wextra -Werror -static -o ghm.exe loadout/plugins/native/*.cpp ;;
            *) c++ -O2 -std=c++17 -Wall -Wextra -Werror -o ghm loadout/plugins/native/*.cpp ;;
          esac
          python -B loadout/plugins/native/parity.py --exe "$PWD/ghm$([ "$RUNNER_OS" = Windows ] && echo .exe)"
""" if ported(plugin) else ""
    ci = f"""# {plugin}'s proof on every push, on Linux, macOS and Windows (Git Bash, which Claude Code runs hooks in):
# each hook's selftest{", then the native program built and checked against the Python hooks" if native else ""}.
name: ci
on: [push, pull_request, workflow_dispatch]
permissions:
  contents: read
jobs:
  test:
    runs-on: ${{{{ matrix.os }}}}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
        python: ["3.9", "3.13"]
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: ${{{{ matrix.python }}}}
      - name: git identity for the selftests that commit
        run: |
          git config --global user.name ci
          git config --global user.email ci@example.invalid
          git config --global init.defaultBranch main
      - name: every hook's selftest
        run: |
          set -e
{selftests}
{native}"""
    changelog = (f"# Changelog\n\n## 1.0.0\n\nFirst public release of {plugin}, exported from GithubMaster.\n\n"
                 "- Every hook as a standard-library Python 3.9+ script, with its own selftest.\n"
                 "- `run.sh` finds a working Python on Windows, macOS and Linux, and says how to install one when "
                 "there is none.\n" + ("- Fast mode: a C++ build of the hooks, made in the background when a "
                 "compiler is there, checked against the Python hooks by `parity.py`.\n" if native else ""))
    return {".gitattributes": "* text=auto eol=lf\n*.png binary\n", ".github/workflows/ci.yml": ci,
            "CHANGELOG.md": changelog}


def export(plugin: str, dest: Path, say=print) -> list:
    """A standalone copy of one plugin for the public directory: only the files its hooks run, the owner's name
    taken out, its LICENSE, icon and README, every script's --selftest run where it now lies. Returns problems.
    `dest` must be outside GithubMaster: a copy inside would be a twin of every file it holds."""
    folder, dest = HERE / plugin, Path(dest).resolve()
    if dest == ROOT or ROOT in dest.parents:
        return [f"{dest} is inside GithubMaster; export somewhere else"]
    if dest.exists() and any(dest.iterdir()):
        return [f"{dest} is not empty; give a new or empty folder"]
    hooks = json.loads((folder / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    for groups in hooks.values():          # outside GithubMaster nothing is installed by hand: no skip test
        for group in groups:
            for hook in group["hooks"]:
                hook["command"] = re.sub(r'^\[ -f "[^"]+" \] \|\| ', "", hook["command"])
    used = sorted({m for groups in hooks.values() for group in groups for hook in group["hooks"]
                   for m in re.findall(r"PLUGIN_ROOT\}/([^\"]+)", hook["command"]) if not m.endswith("run.sh")})
    files = {LOADOUT / "kits" / "hookkit.py", HERE / "run.sh"}
    if ported(plugin):                     # a plugin with no hook in C++ yet ships no native/ at all
        files |= {p for p in (HERE / "native").glob("*") if p.suffix in (".cpp", ".hpp") or p.name in ("README.md",
                                                                                                        "parity.py")
                  or (p.name.startswith("cases_") and p.suffix == ".py")}
    for rel in used:
        files |= {p for p in (ROOT / rel).parent.iterdir() if p.is_file() and p.name != "install.py"
                  and p.suffix == ".py"}
    todo = [f for f in files if f.suffix == ".py"]
    while todo:         # a script that imports another piece's module (again.py: price_tag) gets that folder too
        src = todo.pop()
        for mod in re.findall(r"^\s*(?:import|from) (\w+)", src.read_text(encoding="utf-8"), re.M):
            found = None if mod in sys.stdlib_module_names else source(src.parent, mod + ".py")
            for p in (found.parent.glob("*.py") if found else ()):
                if p.name != "install.py" and p not in files:
                    files.add(p)
                    todo.append(p)
    problems = []
    for src in sorted(files):
        text = src.read_text(encoding="utf-8")
        for pattern, plain in PRIVATE:
            text = pattern.sub(plain, text)
        problems += [f"{src.relative_to(ROOT)} still names a private path or address"] * bool(SECRET.search(text))
        target = dest / src.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (dest / "hooks").mkdir(parents=True, exist_ok=True)
    (dest / "hooks" / "hooks.json").write_text(json.dumps({"description": about(plugin), "hooks": hooks},
                                                          indent=1) + "\n", encoding="utf-8")
    (dest / ".claude-plugin").mkdir(exist_ok=True)
    for name, where in (("LICENSE", "LICENSE"), ("README.md", "README.md"), ("icon.png", ".claude-plugin/icon.png")):
        own, shared = folder / "public" / name, HERE / "ghm-lean" / "public" / name     # one LICENSE and icon
        if own.is_file() or (name != "README.md" and shared.is_file()):
            shutil.copyfile(own if own.is_file() else shared, dest / where)
        elif name == "README.md":
            (dest / where).write_text(readme(plugin), encoding="utf-8")
        else:
            problems.append(f"{plugin}/public/{name} is missing")
    manifest = {"name": plugin, "version": "1.0.0", "description": about(plugin),
                "author": {"name": OWNER}, "license": "MIT", "keywords": KEYWORDS.get(plugin, ["hooks"]),
                "homepage": f"https://github.com/{OWNER}/{plugin}", "repository": f"https://github.com/{OWNER}/{plugin}",
                "network": {"hosts": []}}       # no hook reaches the network
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    (dest / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
        {"name": plugin, "owner": {"name": OWNER}, "metadata": {"description": about(plugin)},
         "plugins": [{"name": plugin, "source": "./", "description": about(plugin)}]}, indent=1) + "\n",
        encoding="utf-8")
    tested = [rel for rel in used if "--selftest" in (dest / rel).read_text(encoding="utf-8")]
    for name, text in public_files(plugin, tested).items():
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        (dest / name).write_text(text, encoding="utf-8")
    for rel in used:
        script = dest / rel
        if rel in tested:
            run = subprocess.run([sys.executable, "-S", "-B", str(script), "--selftest"], capture_output=True,
                                 text=True, timeout=300, cwd=str(dest))
            say(f"  {'ok' if run.returncode == 0 else 'FAILED':7} {rel}")
            problems += [f"{rel}: selftest fails in the export: {run.stdout.strip()[-200:]}"] * bool(run.returncode)
    return problems


THREADS = ("moments/wake.py", "hooks/keel.py", "hooks/trim_pointer.py")     # the hooks of an installed keel a thread can use
THREAD_RULES = ("Find with tools", "Stop as soon as", "Reply: ")            # the lines of keel's own start text that hold there
# GithubMaster's hooks from the repo's settings are at work here: this is no project thread, and its GHM_OWNER is set.
# A thread applies neither the hooks nor the env of a repo's settings, so a hook FILE in the repo proves nothing there.
THREAD_ASIDE = ('[ -n "$GHM_OWNER" ] && [ "$CLAUDE_CODE_PROJECTS_SESSION" != 1 ] && '
                '[ "$CLAUDE_CODE_ENTRYPOINT" != remote_projects ] || ')
# The packed copy of moments.py finds its scripts in the plugin, not in the repo; counts the plugin's own hooks as the ones
# at work; and never rewrites a command (auto mode's reviewer refuses a call a hook changed). keel.py does not speak of a
# Stop hook that is not there. The originals stay as they are.
THREAD_PATCHES = (
    ("hooks/keel.py", """Your own open todo holds your stop.""", ""),
    ("moments/moments.py", """page = next((p for p in (top / ".claude" / "moments" / TABLE, HERE / TABLE) if p.is_file()), None)
    return json.loads(page.read_text(encoding="utf-8")) if page else {"rows": []}""",
     """text, packed = (HERE / TABLE).read_text(encoding="utf-8"), HERE.parent.as_posix()
    for kind in ("moments", "hooks"):
        text = text.replace(f"$CLAUDE_PROJECT_DIR/.claude/{kind}/", f"{packed}/{kind}/").replace(f" .claude/{kind}/", f" {packed}/{kind}/")
    return json.loads(text)"""),
    ("moments/moments.py", """return "\\n".join(h["command"] for h in kit.hooks_in_force(top) if "/moments/wake.py" not in h["command"])""",
     """return (HERE.parents[1] / "hooks" / "hooks.json").read_text(encoding="utf-8")"""),
    ("moments/moments.py", """"permissionDecisionReason", "updatedToolOutput")})""",
     """"permissionDecisionReason", "updatedToolOutput", "updatedInput")})"""),
)
# A setting a thread does not read -> the environment variable that does the same
THREAD_ENV = {"autoCompactWindow": "CLAUDE_CODE_AUTO_COMPACT_WINDOW", "promptCacheTtl": "CLAUDE_CODE_PROMPT_CACHE_TTL"}
THREAD_SKILLS = "4000"           # characters of skill descriptions a thread's start may hold (Claude Code: 1% of the window)


def keel_installed(repo: Path) -> dict:
    """keel put on the empty folder `repo` by its own tool; its settings, the local file's laid over the shared one's."""
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    run = subprocess.run([sys.executable, "-B", str(LOADOUT / "presets" / "presetGHM.py"), "apply", "keel", str(repo)],
                         capture_output=True, text=True, timeout=600)
    if run.returncode:
        raise RuntimeError("keel did not install: " + (run.stderr or run.stdout).strip()[-300:])
    both = [json.loads((repo / ".claude" / name).read_text(encoding="utf-8-sig"))
            for name in ("settings.json", "settings.local.json") if (repo / ".claude" / name).is_file()]
    whole = {key: value for page in both for key, value in page.items()}
    whole["env"] = {key: value for page in both for key, value in page.get("env", {}).items()}
    whole["hooks"] = both[0]["hooks"]
    return whole


def thread_env(settings: dict) -> dict:
    """keel's settings as the variables to put in the project's cloud environment: a thread reads no repo's settings."""
    env = {key: value for key, value in settings["env"].items() if key != "GHM_OWNER"}
    env.update({name: str(settings[key]) for key, name in THREAD_ENV.items() if key in settings})
    if settings.get("awaySummaryEnabled") is False:
        env["CLAUDE_CODE_ENABLE_AWAY_SUMMARY"] = "0"
    return {**env, "SLASH_COMMAND_TOOL_CHAR_BUDGET": THREAD_SKILLS}


def thread_hooks(settings: dict) -> dict:
    """The installed hooks of THREADS, run from the plugin. No Stop: a thread answers through a tool, not in its last
    text, so a hook that holds a stop would send it round again and pay for the turn."""
    hooks: dict = {}
    for event, groups in settings["hooks"].items():
        for group in groups:
            for hook in group["hooks"]:
                script = re.search(r'"\$CLAUDE_PROJECT_DIR/\.claude/([^"]+)"', hook["command"])
                if event in ("Stop", "SubagentStop") or not script or script[1] not in THREADS:
                    continue
                command = hook["command"].replace(script[0], f'"${{CLAUDE_PLUGIN_ROOT}}/pack/{script[1]}"')
                command = THREAD_ASIDE + RUN + command.removeprefix("python ")
                group = {**group, "hooks": [{**hook, "command": command}]}
                if event == "SessionStart" and script[1] == "hooks/keel.py":
                    group["matcher"] = "resume|clear|compact"      # a fresh thread's folder is a fresh clone: nothing to recall
                hooks.setdefault(event, []).append(group)
    start = {"type": "command", "command": THREAD_ASIDE + 'cat "${CLAUDE_PLUGIN_ROOT}/pack/start.md"'}
    hooks.setdefault("SessionStart", []).append({"matcher": "startup|clear|compact", "hooks": [start]})
    return hooks


def threads(dest: Path) -> tuple:
    """The plugin `ghm-threads` as a zip for claude.ai's Add > Upload plugin. Returns (problems, environment variables).

    A project's cloud thread runs no hooks from a repo's .claude/settings.json and applies none of its env, but does load
    the plugins of the owner's claude.ai account. This repo cannot be such a plugin's source: an account plugin holds at
    most 5,000 files. So keel is installed in an empty folder, and the files it put there are the plugin. Permission rules
    cannot travel: a plugin has none. Do not also turn ghm-lean on: both carry trim.pointer."""
    dest = Path(dest).resolve()
    if dest.suffix != ".zip" or dest == ROOT or ROOT in dest.parents:
        return [f"{dest}: give a .zip outside GithubMaster"], {}
    with tempfile.TemporaryDirectory(prefix="threads-keel-") as tmp:
        try:
            settings = keel_installed(Path(tmp))
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as wrong:
            return [str(wrong)], {}
        packed = {f"pack/{f.relative_to(Path(tmp) / '.claude').as_posix()}": f.read_text(encoding="utf-8")
                  for kind in ("hooks", "moments") for f in sorted((Path(tmp) / ".claude" / kind).rglob("*"))
                  if f.is_file() and "__pycache__" not in f.parts and f.name != ".gitignore"}
    hooks = thread_hooks(settings)
    text = json.dumps(hooks)
    problems = [f"keel no longer installs {name}" for name in THREADS if f"pack/{name}" not in text]
    for name, old, new in THREAD_PATCHES:
        page = packed.get(f"pack/{name}", "")
        problems += [f"{name} changed: {old[:60]!r} is there {page.count(old)} times, not once"] * (page.count(old) != 1)
        packed[f"pack/{name}"] = page.replace(old, new)
    workflow = json.loads((LOADOUT / "presets/experiments/keel/keel.json").read_text(encoding="utf-8"))["workflow"]
    rules = [line for line in workflow if line.startswith(THREAD_RULES)]
    problems += [f"keel's start text has {len(rules)} of the {len(THREAD_RULES)} lines a thread gets"] * (len(rules) != len(THREAD_RULES))
    said = ("GithubMaster's keel for Claude Code project threads: long outputs cut to head and tail, the owner's words and "
            "the checks kept through a compaction, and pieces that wake only at their moment.")
    pages_ = {".claude-plugin/plugin.json": json.dumps({"name": "ghm-threads", "version": "2.0.0", "description": said,
                                                        "author": {"name": OWNER}, "license": "MIT"}, indent=1) + "\n",
              "hooks/hooks.json": json.dumps({"description": said, "hooks": hooks}, indent=1) + "\n",
              "pack/start.md": "\n".join(rules) + "\n",
              "loadout/plugins/run.sh": (HERE / "run.sh").read_text(encoding="utf-8"), **packed}
    # To the owner's own account, never public: the example paths (C:/Users/...) in the pieces' tests may go, an address not
    problems += [f"{name} names an address" for name, page in pages_.items() if re.search(r"[\w.+-]+@gmail\.com", page, re.I)]
    if problems:
        return problems, {}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as out:
        for name, page in sorted(pages_.items()):
            out.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), page.encode("utf-8"), zipfile.ZIP_DEFLATED)
    return [], thread_env(settings)


def selftest_threads() -> list:
    """The zip, unpacked where nothing of GithubMaster is, works in a thread on a repo that has GithubMaster installed
    (its hook files lie there and do not run), and stands aside in a session where that repo's own hooks do run."""
    with tempfile.TemporaryDirectory(prefix="threads-") as tmp:
        home, repo = Path(tmp) / "plugin", Path(tmp) / "repo"
        (repo / ".claude" / "hooks").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
        for name in ("trim_pointer.py", "keel.py"):
            (repo / ".claude" / "hooks" / name).write_text("raise SystemExit('the repo copy ran')\n", encoding="utf-8")
        bad, env = threads(Path(tmp) / "t.zip")
        if bad:
            return bad
        zipfile.ZipFile(Path(tmp) / "t.zip").extractall(home)
        hooks = json.loads((home / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        bad += [f"threads: a {event} hook is in it" for event in ("Stop", "SubagentStop") if event in hooks]
        bad += ["threads: an owner's name is in the variables"] * ("GHM_OWNER" in env)
        bad += [f"threads: no {name} among the variables" for name in THREAD_ENV.values() if name not in env]
        marks = ("GHM_OWNER", "CLAUDE_CODE_PROJECTS_SESSION", "CLAUDE_CODE_ENTRYPOINT")
        plain = {k: v for k, v in os.environ.items() if k not in marks}

        def fire(event: str, more: dict, **session) -> str:
            told = {"hook_event_name": event, "session_id": "s1", "cwd": str(repo), **more}
            out, value = "", str(more.get("tool_name") or more.get("source") or "")
            for group in hooks.get(event, []):
                if group.get("matcher") and value and not re.fullmatch(group["matcher"], value):
                    continue
                for hook in group["hooks"]:
                    run = subprocess.run(["sh", "-c", hook["command"]], input=json.dumps(told), capture_output=True, text=True,
                                         timeout=60, cwd=str(repo), env={**plain, **session, "CLAUDE_PLUGIN_ROOT": home.as_posix(),
                                                                         "CLAUDE_PROJECT_DIR": repo.as_posix()})
                    bad.extend([f"threads: {event} exit {run.returncode}: {run.stderr[-200:]}"] * (run.returncode not in (0, 2)))
                    out += run.stdout + run.stderr
            return out

        def shell(text: str) -> dict:
            return {"tool_name": "Bash", "tool_use_id": f"t{len(text)}", "tool_input": {"command": "seq"},
                    "tool_response": {"stdout": text, "stderr": ""}}

        thread = {"CLAUDE_CODE_PROJECTS_SESSION": "1", "GHM_OWNER": "Zed"}     # the environment itself may name the owner
        for who, session, works in (("a thread", thread, True),
                                    ("a thread by its entrypoint", {"CLAUDE_CODE_ENTRYPOINT": "remote_projects", "GHM_OWNER": "Zed"}, True),
                                    ("a session with no GithubMaster", {}, True),
                                    ("a session whose repo's hooks run", {"GHM_OWNER": "Zed"}, False)):
            cut = "trim.pointer" in fire("PostToolUse", shell("x\n" * 9000), **session)
            bad += [f"threads: {who}: a long output {'was not cut' if works else 'was cut a second time'}"] * (cut != works)
        bad += ["threads: a short output was touched"] * ("trim.pointer" in fire("PostToolUse", shell("short\n"), **thread))
        began = fire("SessionStart", {"source": "startup"}, **thread)
        bad += [f"threads: the start text lacks {line!r}" for line in THREAD_RULES if line not in began]
        bad += ["threads: keel speaks in a fresh thread, which has nothing to recall"] * ("KEEL" in began)
        bad += ["threads: a session whose repo's hooks run got the start text"] * bool(fire("SessionStart", {"source": "startup"}, GHM_OWNER="Zed"))
        fire("UserPromptSubmit", {"prompt": "Totals use a decimal comma."}, **thread)
        again = fire("SessionStart", {"source": "compact"}, **thread)
        bad += ["threads: the owner's words did not survive a compaction"] * ("decimal comma" not in again)
        bad += ["threads: keel speaks of a Stop hook that is not there"] * ("holds your stop" in again)
        bad += ["threads: keel names a command that is not there"] * ("pack/hooks/keel.py" not in again)
        fire("UserPromptSubmit", {"prompt": "push it"}, **thread)
        refused = fire("PreToolUse", {"tool_name": "Bash", "tool_use_id": "p1",
                                      "tool_input": {"command": "git push --force origin main"}}, **thread)
        bad += [f"threads: no piece of moments woke at a forced push: {refused[:200]!r}"] * ("force" not in refused)
        bad += ["threads: a hook rewrites a command"] * ("updatedInput" in refused)
        left = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "-uall"], capture_output=True, text=True).stdout
        bad += [f"threads: left in the repo: {left}"] * any(".claude/hooks/" not in line for line in left.splitlines())
        return bad


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["export"] and len(argv) == 3:
        problems = export(argv[1], Path(argv[2]))
        for item in problems:
            print("  " + item)
        print(f"EXPORT FAILED ({len(problems)})" if problems else f"EXPORT OK: {argv[2]}")
        return 1 if problems else 0
    if argv[:1] == ["threads"] and len(argv) == 2:
        problems, env = threads(Path(argv[1]))
        print("\n".join(problems) or f"wrote {argv[1]}: upload it at claude.ai/customize/plugins, then start a new thread.\n"
              "Variables for the project's cloud environment (they reach every session in it):\n"
              + "\n".join(f"{name}={value}" for name, value in sorted(env.items())))
        return 1 if problems else 0
    if argv[:1] == ["from-stack"] and len(argv) >= 2:
        rest = argv[2:]
        name = rest[rest.index("--name") + 1] if "--name" in rest[:-1] else None
        return from_stack(argv[1], name, plan="--plan" in rest)
    if argv[:1] == ["smoke"]:
        named = [a for a in argv[1:] if not a.startswith("--")]
        return smoke(named[0] if named else None, exported="--export" in argv, native="--native" in argv)
    if argv[:1] not in (["build"], ["check"]):
        print(__doc__)
        return 2
    only = argv[1] if len(argv) > 1 else None
    for item in refuse_root():
        print(item)
        return 1
    changed = []
    for path, text in pages(only).items():
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            changed.append(path.relative_to(ROOT).as_posix())
            if argv[0] == "build":
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    stale = ROOT / ".claude-plugin" / "plugin.json"      # one root manifest could name one plugin only
    if stale.is_file():
        changed.append(stale.relative_to(ROOT).as_posix() + " (removed)")
        if argv[0] == "build":
            stale.unlink()
    print(("wrote " if argv[0] == "build" else "BEHIND: ") + ", ".join(changed) if changed else "plugins current")
    return 1 if changed and argv[0] == "check" else 0


def selftest_roots() -> list:
    """root_loads finds what a plugin would load from its root, and passes what it would not."""
    bad, top = [], Path(tempfile.mkdtemp(prefix="plugin-root-"))
    try:
        (top / ".mcp.json").write_text('{"mcpServers": {}}', encoding="utf-8")
        (top / "agents").mkdir()
        bad += [f"an empty .mcp.json or agents/ counted: {root_loads(top)}"] * bool(root_loads(top))
        (top / ".mcp.json").write_text('{"mcpServers": {"dummy": {"command": "true"}}}', encoding="utf-8")
        (top / "agents" / "a.md").write_text("x", encoding="utf-8")
        (top / "settings.json").write_text("{}", encoding="utf-8")
        found = " | ".join(root_loads(top))
        for want in (".mcp.json names servers: dummy", "agents/ holds agents/a.md", "settings.json is there"):
            bad += [f"root_loads missed {want!r}: {found}"] * (want not in found)
        (top / ".mcp.json").write_text("{not json", encoding="utf-8")
        bad += ["a broken .mcp.json passed"] * ("not JSON" not in " ".join(root_loads(top)))
    finally:
        shutil.rmtree(top, ignore_errors=True)
    bad += [f"this repo's root would load into every plugin: {root_loads(ROOT)}"] * bool(root_loads(ROOT))
    return bad


SMOKE_EVENTS = {
    "SessionStart": {"source": "startup"}, "UserPromptSubmit": {"prompt": "how do I add a test to this repo"},
    "PreToolUse": {"tool_name": "Bash", "tool_input": {"command": "ls -la"}},
    "PostToolUse": {"tool_name": "Bash", "tool_input": {"command": "ls -la"},
                    "tool_response": {"stdout": "a\nb", "stderr": "", "interrupted": False}},
    "PostToolUseFailure": {"tool_name": "Bash", "tool_input": {"command": "false"}, "error": "Exit code 1"},
    "Stop": {"stop_hook_active": False}, "PreCompact": {"trigger": "auto"}, "SessionEnd": {"reason": "exit"},
    "SubagentStart": {"agent_type": "Explore"}, "PreModelSwitch": {"model": "haiku"}}


def smoke_tools(repo: Path) -> dict:
    """One real call of each tool a matcher names: {tool: (tool_input, tool_response)}, on files in `repo`."""
    a, b = str(repo / "a.py"), str(repo / "b.py")
    edit = ({"file_path": a, "old_string": "x = 1", "new_string": "x = 2"}, {"filePath": a, "structuredPatch": []})
    return {"Bash": ({"command": "ls -la"}, {"stdout": "a.py", "stderr": "", "interrupted": False}),
            "PowerShell": ({"command": "Get-ChildItem"}, {"stdout": "a.py", "stderr": "", "interrupted": False}),
            "Edit": edit, "MultiEdit": ({"file_path": a, "edits": [edit[0]]}, edit[1]),
            "Write": ({"file_path": b, "content": "y = 2\n"}, {"type": "create", "filePath": b}),
            "NotebookEdit": ({"notebook_path": str(repo / "n.ipynb"), "new_source": "1"}, {}),
            "Read": ({"file_path": a}, {"type": "text", "file": {"filePath": a, "content": "x = 1\n"}}),
            "Glob": ({"pattern": "*.py"}, {"filenames": [a], "numFiles": 1}),
            "Grep": ({"pattern": "x"}, {"filenames": [a], "numFiles": 1})}


def smoke_events(event: str, matcher: str | None, repo: Path) -> list:
    """The events one hook group is run with: for a tool event, one per tool its matcher names (Bash with none);
    for SessionStart, the first source its matcher names."""
    base = SMOKE_EVENTS.get(event, {})
    names = [m for m in re.split(r"\|", matcher or "") if m]
    if event in ("PreToolUse", "PostToolUse", "PostToolUseFailure"):
        tools = smoke_tools(repo)
        out = []
        for tool in [n for n in names if n in tools] or ["Bash"]:
            given, answer = tools[tool]
            ev = {**base, "tool_name": tool, "tool_input": given}
            ev.update({"tool_response": answer} if event == "PostToolUse" else {})
            out.append(ev)
        return out
    if event == "SessionStart" and names:
        return [{**base, "source": names[0]}]
    return [base]


def spoke_wrong(event: str, out: str) -> str:
    """What is wrong with a hook's stdout as Claude Code reads it, or "": JSON that does not parse is dropped
    without a word, and a hookSpecificOutput naming another event is refused."""
    text = out.strip()
    if not text.startswith("{"):
        return ""
    try:
        said = json.loads(text)
    except ValueError:
        return "stdout starts like JSON and does not parse: " + text[:80]
    named = (said.get("hookSpecificOutput") or {}).get("hookEventName") if isinstance(said, dict) else None
    return f"hookSpecificOutput names {named}, not {event}" if named and named != event else ""


SLOW = 1.0         # seconds: a hook this slow is named; it is paid on every event it runs on


def smoke_hooks(plugin: str, hooks: dict, say=print, root: Path | None = None, native: bool = False) -> list:
    """Run one plugin's hooks as Claude Code runs them, against a sandbox repo. Returns what went wrong.
    `root`: an exported copy to run them from (its every file watched), in place of this repo. `native`: with the
    C++ program built first, as run.sh --check builds it at a session's start, so its hooks run native."""
    def stamps(root: Path) -> dict:
        return {p: p.stat().st_mtime for p in root.rglob("*") if p.is_file()} if root.is_dir() else {}

    git_dir = Path(subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, capture_output=True,
                                  text=True).stdout.strip() or ROOT / ".git")
    top = Path(tempfile.mkdtemp(prefix=f"smoke-{plugin}-"))
    repo, home, problems = top / "repo", top / "home", []
    bash = settings_merge_tool("settings_merge").git_bash() or "bash"      # on Windows the bare name is System32's Linux launcher
    try:
        home.mkdir()
        repo.mkdir()
        (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
        for step in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "first"]):
            subprocess.run(["git", "-c", "user.name=smoke", "-c", "user.email=smoke@example.invalid", *step], cwd=repo,
                           capture_output=True)
        transcript = repo / ".git" / "smoke.jsonl"
        transcript.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": "hi"}}) + "\n",
                              encoding="utf-8")
        watched = [Path(root)] if root else [LOADOUT, git_dir]
        before, started = {k: v for w in watched for k, v in stamps(w).items()}, time.time() - 1
        env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(root or ROOT), "CLAUDE_PROJECT_DIR": str(repo), "HOME": str(home),
               "USERPROFILE": str(home), "GHM_NATIVE": "1" if native else "0", "CLAUDE_PLUGIN_DATA": str(top / "data")}
        if native:
            run_sh = Path(root or ROOT) / "loadout" / "plugins" / "run.sh"
            subprocess.run(["sh", str(run_sh), "--check"], cwd=repo, env=env, capture_output=True, timeout=60)
            for _ in range(240):        # the build runs in the background, as at a real start
                if (top / "data" / "native" / "current").is_file():
                    break
                time.sleep(0.5)
            using = subprocess.run(["sh", str(run_sh), "--native"], cwd=repo, env=env, capture_output=True,
                                   text=True).stdout.strip()
            if not using:
                return [f"{plugin}: the native program was not built in 2 minutes; nothing run"]
            say(f"  native  {using[:150]}")
        for event, groups in hooks.items():
            for group in groups:
                for hook in group.get("hooks", []):
                    for given in smoke_events(event, group.get("matcher"), repo):
                        ev = {"session_id": "smoke", "cwd": str(repo), "hook_event_name": event,
                              "transcript_path": str(transcript), **given}
                        began = time.time()
                        run = subprocess.run([bash, "-c", hook["command"]], input=json.dumps(ev), cwd=repo,
                                             env=env, capture_output=True, text=True, encoding="utf-8",
                                             errors="replace", timeout=hook.get("timeout", 120))
                        took = time.time() - began
                        name = re.findall(r"/([\w.-]+\.(?:py|sh))", hook["command"])
                        what = f"{plugin} {event} {given.get('tool_name', '')} {name[-1] if name else hook['command'][:60]}"
                        if "Traceback" in run.stderr or run.returncode not in (0, 2):
                            last = (run.stderr.strip().splitlines() or [""])[-1][:160]
                            problems.append(f"{what}: exit {run.returncode} {last}")
                        wrong = spoke_wrong(event, run.stdout)
                        problems += [f"{what}: {wrong}"] * bool(wrong)
                        if took > SLOW:
                            say(f"  slow    {what}: {took:.1f} s")
        after = {k: v for w in watched for k, v in stamps(w).items()}
        problems += [f"{plugin}: a hook wrote {p} in {'the export' if root else 'GithubMaster'}, not in the session's repo"
                     for p in sorted(after) if p not in before or after[p] > max(before[p], started)][:10]
    finally:
        shutil.rmtree(top, ignore_errors=True)
    say(f"  {'ok' if not problems else 'FAILED':7} {plugin}")
    return problems


def smoke(only: str | None = None, say=print, exported: bool = False, native: bool = False) -> int:
    """Every built plugin's hooks run as a plugin; with `exported`, from a fresh `export` of each, as the public
    copy runs them, so a file the export left out shows as a crash."""
    problems = []
    for plugin in plugins():
        built = HERE / plugin / "hooks.json"
        if only not in (None, plugin) or not built.is_file():
            continue
        if not exported:
            problems += smoke_hooks(plugin, json.loads(built.read_text(encoding="utf-8"))["hooks"], say, native=native)
            continue
        dest = Path(tempfile.mkdtemp(prefix=f"export-{plugin}-")) / plugin
        try:
            made = export(plugin, dest, say=lambda *_: None)
            problems += [f"{plugin} export: {m}" for m in made]
            hooks = json.loads((dest / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
            problems += smoke_hooks(plugin, hooks, say, root=dest, native=native)
        finally:
            shutil.rmtree(dest.parent, ignore_errors=True)
    for item in problems:
        say("  " + item)
    say(f"SMOKE FAILED ({len(problems)})" if problems else "SMOKE OK")
    return 1 if problems else 0


def selftest_smoke() -> list:
    """smoke_hooks sees a hook that raises and one that writes into GithubMaster; a quiet hook passes.
    The write goes to a stand-in for loadout/: in the real one it was there for a moment, and `ghm play`, asked beside this
    selftest whether anything leaked, named it and failed the surface proof (2026-12-31)."""
    global LOADOUT
    quiet = {"Stop": [{"hooks": [{"type": "command", "command": f'"{sys.executable}" -c "pass"'}]}]}
    got = smoke_hooks("t", quiet, say=lambda *_: None)
    bad = [f"a quiet hook failed: {got}"] * bool(got)
    loud = {"Stop": [{"hooks": [{"type": "command", "command": f'"{sys.executable}" -c "raise SystemExit(5)"'}]},
                     {"hooks": [{"type": "command",
                                 "command": f'"{sys.executable}" -c "open(r\'{{probe}}\', \'w\')"'}]}]}
    real = LOADOUT
    with tempfile.TemporaryDirectory(prefix="smoke-loadout-") as stand_in:
        write = loud["Stop"][1]["hooks"][0]
        write["command"] = write["command"].replace("{probe}", str(Path(stand_in, ".smoke-probe")))
        LOADOUT = Path(stand_in)
        try:
            found = " | ".join(smoke_hooks("t", loud, say=lambda *_: None))
        finally:
            LOADOUT = real
    bad += [f"a hook exiting 5 was not caught: {found}"] * ("exit 5" not in found)
    bad += [f"a write into loadout/ was not caught: {found}"] * (".smoke-probe in GithubMaster" not in found)
    bad += ["bad JSON on stdout passed"] * (not spoke_wrong("Stop", '{"decision": '))
    bad += ["a wrong hookEventName passed"] * (not spoke_wrong("Stop", '{"hookSpecificOutput": {"hookEventName": "PreToolUse"}}'))
    bad += ["plain text or a right event was refused"] * bool(spoke_wrong("Stop", "hello") or spoke_wrong(
        "Stop", '{"hookSpecificOutput": {"hookEventName": "Stop"}}'))
    tools = [e["tool_name"] for e in smoke_events("PreToolUse", "Write|Edit|Nope", Path("/r"))]
    bad += [f"a matcher's tools were not each sent: {tools}"] * (tools != ["Write", "Edit"])
    bad += ["a SessionStart matcher's source was not sent"] * (smoke_events("SessionStart", "compact|clear",
                                                                              Path("/r"))[0]["source"] != "compact")
    return bad


def selftest_probe() -> list:
    """roots_in_session tells a ROOT found from __file__ from one taken from the session; a script without one passes."""
    top = Path(tempfile.mkdtemp(prefix="plugin-probe-"))
    try:
        repo = top / "repo"
        repo.mkdir()
        cases = {"own.py": ("from pathlib import Path\nROOT = Path(__file__).resolve().parent\n", False),
                 "session.py": ("import os\nfrom pathlib import Path\nROOT = Path(os.environ['CLAUDE_PROJECT_DIR'])\n", True),
                 "none.py": ("X = 1\n", True)}
        bad = []
        for name, (text, ok) in cases.items():
            (top / name).write_text(text, encoding="utf-8")
            bad += [f"roots_in_session got {name} wrong"] * (roots_in_session(top / name, repo) != ok)
        fixed = LOADOUT / "guards/rules/rules.base/rule_guard.py"
        bad += ["rule_guard roots on its own folder again"] * (not roots_in_session(fixed, repo))
    finally:
        shutil.rmtree(top, ignore_errors=True)
    return bad


def selftest_gone() -> list:
    """A marketplace entry of ours with no plugin folder is dropped; an apps/ entry and our live ones are kept."""
    global ROOT
    real, top = ROOT, Path(tempfile.mkdtemp(prefix="plugin-gone-"))
    try:
        (top / ".claude-plugin").mkdir()
        (top / ".claude-plugin" / "marketplace.json").write_text(json.dumps({"name": "m", "plugins": [
            {"name": "ghm-old", "source": "./"}, {"name": "app", "source": "./apps/app"}]}), encoding="utf-8")
        ROOT, said = top, []
        out = pages("-", say=said.append)          # "-": no plugin rebuilt, each read from its hooks.json
        names = [p["name"] for p in json.loads(out[top / ".claude-plugin" / "marketplace.json"])["plugins"]]
        bad = [f"a gone plugin's entry was kept: {names}"] * ("ghm-old" in names)
        bad += [f"an apps/ entry was dropped: {names}"] * ("app" not in names)
        bad += [f"a live plugin's entry is missing: {names}"] * (not set(plugins()) <= set(names))
        bad += ["the removal was not said"] * (not any("removed   ghm-old" in s for s in said))
    finally:
        ROOT = real
        shutil.rmtree(top, ignore_errors=True)
    return bad


def selftest_from_stack() -> list:
    """from-stack on stack top5 with --plan: kept, left out with the reason, another plugin's piece not taken twice."""
    global take
    real, bad, said = take, [], []
    owned = next(iter(lines(HERE / "ghm-lean" / "pieces.txt")), "").split()[:1]
    fake = {"kits/limit/tools/tools.unused": (None, "sets permissions")}
    take = lambda line: fake.get(line.split()[0], ({"SessionStart": []}, None))  # noqa: E731
    try:
        apply = settings_merge_tool("applyGHM")
        stack = [(p, a) for p, a in apply.read_stack("top5")]
        code = from_stack("top5", plan=True, say=said.append)
        text = "\n".join(said)
        bad += [f"from-stack --plan failed: {text[-300:]}"] * (code != 0)
        bad += ["the deny-rule piece was not said left out with its reason"] * (
            "left out  kits/limit/tools/tools.unused   (sets permissions)" not in text)
        bad += ["a piece with hooks was not kept"] * ("kept      kits/limit/cache/cache.lint" not in text)
        bad += ["the count is wrong"] * (f"of stack top5's {len(stack)} pieces" not in text)
        bad += ["--plan wrote a plugin"] * (HERE / "ghm-top5").exists()
        said.clear()
        bad += ["a bad plugin name passed"] * (from_stack("top5", "Bad Name", plan=True, say=said.append) != 2)
        said.clear()
        bad += ["another stack's list could be rewritten"] * (from_stack("top5", "ghm-lean", plan=True,
                                                                         say=said.append) != 2)
        if owned:       # a piece ghm-lean carries, put in a stack's place: said as carried there, not taken again
            apply_read, apply.read_stack = apply.read_stack, lambda name: [(owned[0], [])]
            said.clear()
            from_stack("x", "ghm-x", plan=True, say=said.append)
            apply.read_stack = apply_read
            bad += ["a piece another plugin carries was taken again"] * ("(carried by ghm-lean" not in "\n".join(said))
    finally:
        take = real
    return bad


def selftest_one_warning() -> list:
    """Four plugins installed and no Python: the owner is told once a session, not once a plugin."""
    run_sh = Path(__file__).resolve().parent / "run.sh"
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / "bin"
        bare.mkdir()
        for tool in ("sh", "uname", "mkdir", "sed", "cat", "dirname", "cksum", "cut", "rm"):
            found = shutil.which(tool)
            if found:
                (bare / tool).symlink_to(found)
        env = {"PATH": str(bare), "HOME": tmp, "TMPDIR": tmp, "GHM_NATIVE": "0"}
        said = []
        for session in ("s-one", "s-one", "s-one", "s-one", "s-two"):
            done = subprocess.run([str(bare / "sh"), str(run_sh), "--check"], input='{"session_id":"%s"}' % session,
                                  env=env, capture_output=True, text=True, timeout=60)
            said.append(done.stdout.count("systemMessage"))
    if not shutil.which("sh"):
        return []
    return [f"no-Python warnings a plugin, a session: {said} (want [1, 0, 0, 0, 1])"] * (said != [1, 0, 0, 0, 1])


def selftest_servers() -> list:
    """A plugin's mcp.json reaches its marketplace entry; a server file that is not in GithubMaster is refused."""
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        bad += ["a plugin without mcp.json got servers"] * (servers(folder) is not None)
        (folder / "mcp.json").write_text(json.dumps({"mcpServers": {"ghm": {"command": "python", "args": [
            "-B", "${CLAUDE_PLUGIN_ROOT}/apps/mcp/ghm_mcp.py"]}}}), encoding="utf-8")
        bad += ["mcp.json servers not read"] * ("ghm" not in (servers(folder) or {}))
        (folder / "mcp.json").write_text(json.dumps({"mcpServers": {"x": {"command": "python", "args": [
            "${CLAUDE_PLUGIN_ROOT}/apps/mcp/none.py"]}}}), encoding="utf-8")
        try:
            servers(folder)
            bad.append("a server file not in GithubMaster passed")
        except SystemExit:
            pass
    lean = servers(HERE / "ghm-lean") or {}
    bad += ["ghm-lean registers no ghm MCP server"] * ("ghm" not in lean)
    return bad


def selftest() -> int:
    bad = []
    ok, why = take("kits/watch/watch/watch.selfmood")
    command = json.dumps(ok)
    bad += [f"watch.selfmood left out: {why}"] * (ok is None)
    bad += ["path not made a plugin path"] * ("${CLAUDE_PLUGIN_ROOT}/loadout/kits/watch/watch/watch.selfmood/"
                                             "watch_selfmood.py" not in command)
    bad += ["no skip for a repo that has the piece"] * ('[ -f \\"$CLAUDE_PROJECT_DIR/.claude/hooks/watch_selfmood.py'
                                                       '\\" ] || sh \\"${CLAUDE_PLUGIN_ROOT}/loadout/plugins/run.sh\\" -S -B'
                                                       not in command)
    bad += ["a .claude/hooks path is run"] * (command.count(".claude/hooks/") != 1)
    none, why = take("kits/nothing/here")
    bad += ["a missing piece was kept"] * (none is not None or why != "no such piece")
    bad += selftest_servers()
    bad += selftest_roots() + selftest_from_stack() + selftest_gone() + selftest_probe() + selftest_smoke() + selftest_one_warning()
    bad += selftest_threads()
    deny, why = take("kits/limit/deny/deny.base")
    bad += [f"a piece with deny rules was kept: {why}"] * (deny is not None)
    bad += ["a piece in two plugins passed"] * (shared({"a": ["kits/x/y"], "b": ["kits/x/y --z"]}) == [])
    bad += ["distinct pieces refused"] * (shared({"a": ["kits/x/y"], "b": ["kits/x/z"]}) != [])
    page = readme("ghm-guard")
    bad += ["readme has no row for a piece"] * ("| mainpush.refuse | before a tool |" not in page)
    bad += ["readme names the owner"] * bool(re.search(r"\bMax\b", page))
    bad += ["readme says what Python it needs"] * ("Python 3.9" not in page)
    for name in ("hookkit.py", "watch_selfmood.py"):
        bad += [f"no source for {name}"] * (source(LOADOUT / "kits/watch/watch/watch.selfmood", name) is None)
    for item in bad:
        print("  " + item)
    print("PLUGINGHM FAILED" if bad else "PLUGINGHM OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
