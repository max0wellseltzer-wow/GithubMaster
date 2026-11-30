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
pass its own --selftest where it lies. Each piece left out is printed with the reason. It writes
`loadout/plugins/<plugin>/hooks.json`, `.claude-plugin/plugin.json` (one plugin) and
`.claude-plugin/marketplace.json` (every plugin), so `claude plugin marketplace add <this repo>` finds them.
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
                     "the way back after a destructive command)."}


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


# Plugins built elsewhere that the marketplace lists beside the piece plugins: apps/claude-plugin brings ghm in as
# slash commands (/githubmaster:init, :doctor, ...); apps/caveman-plugin is the reply style (off in this repo). Build writes marketplace.json whole, so it must name them too.
APPS = [{"name": "githubmaster", "source": "./apps/claude-plugin",
         "description": "Set up, check, update and take out GithubMaster workspaces from inside Claude Code: /githubmaster:init, "
                        ":doctor, :apply, :ready, :usage, :update, :uninstall, :dashboard, :install.",
         "version": "0.1.0", "category": "productivity", "homepage": "https://github.com/max0wellseltzer-wow/GithubMaster"},
        {"name": "caveman", "source": "./apps/caveman-plugin",
         "description": "GithubMaster's reply style for Max: short, plain and exact, with full numbered steps whenever he must act. "
                        "/caveman:caveman, :off, :steps, :explain, :status.",
         "version": "1.0.0", "category": "productivity", "homepage": "https://github.com/max0wellseltzer-wow/GithubMaster"}]


def plugins() -> list:
    return sorted(p.name for p in HERE.iterdir() if (p / "pieces.txt").is_file())


def pages(only: str | None = None, say=print) -> dict:
    """Every file build writes: {path: text}."""
    out, entries = {}, []
    for plugin in plugins():
        folder = HERE / plugin
        merged = {}
        if only in (None, plugin):
            for line in lines(folder / "pieces.txt"):
                hooks, why = take(line)
                say(f"  {'kept' if hooks else 'left out':9} {line}" + (f"   ({why})" if why else ""))
                for event, groups in (hooks or {}).items():
                    merged.setdefault(event, []).extend(groups)
            merged.setdefault("SessionStart", []).insert(0, CHECK)     # no Python: the owner is told how to get it
            out[folder / "hooks.json"] = json.dumps({"description": ABOUT.get(plugin, plugin), "hooks": merged},
                                                    indent=1) + "\n"
        entries.append({"name": plugin, "source": "./", "description": ABOUT.get(plugin, plugin), "version": "1.0.0",
                        "category": "productivity", "homepage": f"https://github.com/{OWNER}/GithubMaster"})
    first = plugins()[0]
    manifest = {"name": first, "version": "1.0.0", "description": ABOUT.get(first, first),
                "author": {"name": OWNER}, "hooks": f"./loadout/plugins/{first}/hooks.json",
                "skills": lines(HERE / first / "skills.txt") or None}
    manifest = {k: v for k, v in manifest.items() if v}
    out[ROOT / ".claude-plugin" / "plugin.json"] = json.dumps(manifest, indent=1) + "\n"
    out[ROOT / ".claude-plugin" / "marketplace.json"] = json.dumps(
        {"name": "githubmaster", "owner": {"name": OWNER},
         "metadata": {"description": "GithubMaster's pieces as Claude Code plugins: hooks that save tokens and catch "
                                     "mistakes in any repo, with no install step; ghm itself as slash commands (githubmaster); "
                                     "and caveman, GithubMaster's reply style for Max, with its switches."},
         "plugins": entries + APPS}, indent=1) + "\n"
    return out


PRIVATE = [(re.compile(r"\bMax's\b"), "the owner's"), (re.compile(r"\bMax\b"), "the owner")]
SECRET = re.compile(r"max0wellseltzer@|C:[/\\]Users|[A-Za-z]:[/\\]GithubMaster", re.I)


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
    for rel in used:
        files |= {p for p in (ROOT / rel).parent.iterdir() if p.is_file() and p.name != "install.py"
                  and p.suffix == ".py"}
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
        if (folder / "public" / name).is_file():
            shutil.copyfile(folder / "public" / name, dest / where)
        else:
            problems.append(f"{plugin}/public/{name} is missing")
    manifest = {"name": plugin, "version": "1.0.0", "description": ABOUT.get(plugin, plugin),
                "author": {"name": OWNER}, "license": "MIT", "keywords": ["tokens", "context", "hooks", "checks"],
                "homepage": f"https://github.com/{OWNER}/{plugin}", "repository": f"https://github.com/{OWNER}/{plugin}",
                "network": {"hosts": []}}       # no hook reaches the network
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    (dest / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
        {"name": plugin, "owner": {"name": OWNER}, "metadata": {"description": ABOUT.get(plugin, plugin)},
         "plugins": [{"name": plugin, "source": "./", "description": ABOUT.get(plugin, plugin)}]}, indent=1) + "\n",
        encoding="utf-8")
    for rel in used:
        script = dest / rel
        if "--selftest" in script.read_text(encoding="utf-8"):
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
    for name in ("hookkit.py", "watch_selfmood.py"):
        bad += [f"no source for {name}"] * (source(LOADOUT / "kits/watch/watch/watch.selfmood", name) is None)
    for item in bad:
        print("  " + item)
    print("PLUGINGHM FAILED" if bad else "PLUGINGHM OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
