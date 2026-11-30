"""Builds GithubMaster's Claude Code plugins from pieces, so a piece runs in any repo with no install step.

    python loadout/plugins/pluginGHM.py build [plugin]    write each plugin's hooks.json and the manifests
    python loadout/plugins/pluginGHM.py check [plugin]    write nothing; exit 1 if build would change a file
    python loadout/plugins/pluginGHM.py export <plugin> <folder>   a standalone copy for the public directory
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
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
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
        if not hooks:
            return None, "adds no hook"
        return hooks, None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def plugins() -> list:
    return sorted(p.name for p in HERE.iterdir() if (p / "pieces.txt").is_file())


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
            out[folder / "public" / "README.md"] = readme(plugin)     # the public copy's README, kept current here
            out[folder / "hooks.json"] = json.dumps({"description": ABOUT.get(plugin, plugin), "hooks": merged},
                                                    indent=1) + "\n"
        entry = {"name": plugin, "source": "./", "description": ABOUT.get(plugin, plugin), "version": "1.0.0",
                 "author": {"name": OWNER}, "category": "productivity",
                 "homepage": f"https://github.com/{OWNER}/GithubMaster", "keywords": KEYWORDS.get(plugin),
                 "strict": False, "hooks": merged or None,
                 "skills": lines(folder / "skills.txt") or None}
        entries.append({k: v for k, v in entry.items() if v is not None})
    # The marketplace also lists plugins that live in apps/: only this file's own entries are written, in place
    market_file = ROOT / ".claude-plugin" / "marketplace.json"
    market = json.loads(market_file.read_text(encoding="utf-8")) if market_file.is_file() else \
        {"name": "githubmaster", "owner": {"name": OWNER}, "plugins": []}
    ours = {e["name"]: e for e in entries}
    kept = [ours.pop(p["name"], p) for p in market.get("plugins", [])]
    market["plugins"] = kept + list(ours.values())
    out[market_file] = json.dumps(market, indent=2, ensure_ascii=False) + "\n"
    return out


PRIVATE = [(re.compile(r"\bMax's\b"), "the owner's"), (re.compile(r"\bMax\b"), "the owner")]
SECRET = re.compile(r"max0wellseltzer@|[A-Za-z]:[/\\]Users[/\\]\w{2,}|[A-Za-z]:[/\\]GithubMaster", re.I)   # C:\\Users\\x: an example


EVENT = {"PreToolUse": "before a tool", "PostToolUse": "after a tool", "PostToolUseFailure": "after a failed tool",
         "UserPromptSubmit": "at each prompt", "SessionStart": "at start", "SessionEnd": "at end", "Stop": "at stop",
         "PreCompact": "before a compaction", "SubagentStart": "at a subagent's start",
         "PreModelSwitch": "before a /model switch"}


def ported(plugin: str) -> list:
    """The plugin's hooks that native/ holds in C++ (GHM_HOOK(<script stem>)): what runs fast for it."""
    held = set(re.findall(r"^GHM_HOOK\((\w+)\)", "".join(f.read_text(encoding="utf-8") for f in
                                                          sorted((HERE / "native").glob("*.cpp"))), re.M))
    return sorted(held & set(re.findall(r"/(\w+)\.py", (HERE / plugin / "hooks.json").read_text(encoding="utf-8"))))


def readme(plugin: str) -> str:
    """A public README from the pieces' own first docstring lines. build writes it to <plugin>/public/README.md."""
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
            f"badge/license-MIT-blue.svg)\n\n{ABOUT.get(plugin, plugin)}\n\nNo fixed context cost: every part is a "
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
            f"first session builds `ghm`, a native program, in the background. {len(ported(plugin))} of these hooks "
            "are in it; each then runs in about 6 ms in "
            "place of about 45 ms for Python, with the same answers: `loadout/plugins/native/parity.py` proves it, "
            "in CI on Linux, macOS and Windows. With no compiler, or until the build is done, every hook runs as "
            "Python. `sh loadout/plugins/run.sh --native` shows what is native; `GHM_NATIVE=0` turns it off. See "
            "`loadout/plugins/native/README.md`.\n\n" if ported(plugin) else "")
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
    (dest / "hooks" / "hooks.json").write_text(json.dumps({"description": ABOUT.get(plugin, plugin), "hooks": hooks},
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
    manifest = {"name": plugin, "version": "1.0.0", "description": ABOUT.get(plugin, plugin),
                "author": {"name": OWNER}, "license": "MIT", "keywords": KEYWORDS.get(plugin, ["hooks"]),
                "homepage": f"https://github.com/{OWNER}/{plugin}", "repository": f"https://github.com/{OWNER}/{plugin}",
                "network": {"hosts": []}}       # no hook reaches the network
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    (dest / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
        {"name": plugin, "owner": {"name": OWNER}, "metadata": {"description": ABOUT.get(plugin, plugin)},
         "plugins": [{"name": plugin, "source": "./", "description": ABOUT.get(plugin, plugin)}]}, indent=1) + "\n",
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


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["export"] and len(argv) == 3:
        problems = export(argv[1], Path(argv[2]))
        for item in problems:
            print("  " + item)
        print(f"EXPORT FAILED ({len(problems)})" if problems else f"EXPORT OK: {argv[2]}")
        return 1 if problems else 0
    if argv[:1] not in (["build"], ["check"]):
        print(__doc__)
        return 2
    only = argv[1] if len(argv) > 1 else None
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
