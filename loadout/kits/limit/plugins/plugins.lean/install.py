"""Switch off, for one repo, the plugins it has no use for, so its sessions stop loading their skill lists.

    python <GithubMaster>/loadout/kits/limit/plugins/plugins.lean/install.py <repo> [--off <plugin@marketplace> ...] [--fit]
    python install.py --selftest

Every installed plugin's skills are listed to every session, used or not. A repo's own
.claude/settings.json can switch a plugin off for that repo only; the user's settings are not touched.
Without --off it switches off WEB, the web and mobile plugins a Python or data repo never needs.
A switch the repo already has is kept, so a plugin Max switched back on stays on.

--fit is for a default that lands in every folder (preset keel). It switches off only the plugins in COSTLY, the ones
measured to add text to every session even where the Skill tool is denied, and leaves one alone where the folder needs
it: its files say so (a vercel.json, a package.json that names @vercel/... or expo), or `config/plugins-kept.txt` in that
folder names it, one plugin@marketplace a line. A plugin needed here and installed on this machine is switched on. A
plugin that is not in COSTLY is not touched, nor one the folder's own settings.json has a switch for. presetGHM's local
apply installs into an empty stage and names the real folder in GHM_APPLY_FOR; everywhereGHM applies the preset again
when the answer for a folder changes.

Measured 2027-01-01 off the wire (wire_stub, Claude Code 2.1.358, 16 plugins, no tokens), bytes added to a session's
first request. In an empty folder: all sixteen +31,258; alone, vercel
+21,922, caveman +8,830, expo +7,972, superpowers +7,032. With keel, whose denied Skill tool already drops the skill
lists: all sixteen +7,745; alone, superpowers +3,568, caveman +2,980, vercel +1,009, context7 +1,004, expo +991, each of
the other eleven under 130. The three MCP servers could not be reached from that machine, so their plugins may add more
where they can be. A Next.js folder is no reason for vercel: there its start hooks added 14,342 bytes (keel, 2027-01-01), a guide
to Vercel that most Next.js work never uses, so only signs of Vercel itself count.

The rule of 2026-11-17 was that a plugin's token cost is never by itself a reason to switch it off. Max replaced it on
2027-01-01: a default preset leaves on only the plugins the task needs.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

WEB = ["vercel@claude-plugins-official", "expo@claude-plugins-official", "frontend-design@claude-plugins-official"]
# plugin -> what in a folder shows its work needs it: file names, and packages a package.json names. Empty: only KEPT can.
COSTLY = {
    "superpowers@superpowers-dev": {}, "superpowers@superpowers-marketplace": {}, "superpowers@claude-plugins-official": {},
    "caveman@caveman": {},
    "context7@claude-plugins-official": {},
    "vercel@claude-plugins-official": {"files": ("vercel.json", ".vercel/project.json"),
                                       "packages": ("vercel", "@vercel/")},
    "expo@claude-plugins-official": {"packages": ("expo",)},
}
KEPT = "config/plugins-kept.txt"
BUILT = {"node_modules", "dist", "build", "vendor"}
MOST = 200                                # folders looked into: this runs at a session's start


def places(folder: Path) -> list:
    """The folder and two levels below it (apps/web in a monorepo), no hidden or built ones, MOST at the most."""
    found, level = [folder], [folder]
    for _ in range(2):
        below = []
        for parent in level:
            try:
                below += sorted(Path(entry.path) for entry in os.scandir(parent)
                                if entry.is_dir(follow_symlinks=False) and entry.name[0] != "." and entry.name not in BUILT)
            except OSError:
                continue
            if len(found) + len(below) >= MOST:
                break
        found, level = found + below, below
        if len(found) >= MOST:
            break
    return found[:MOST]


def read(path: Path) -> dict:
    try:
        page = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return page if isinstance(page, dict) else {}


def needed(folder: Path) -> set:
    """The plugins of COSTLY this folder's files call for, and every plugin its KEPT names."""
    files, packages = set(), set()
    watched = {name for spec in COSTLY.values() for name in spec.get("files", ())}
    for place in places(Path(folder)):
        files |= {name for name in watched if (place / name).is_file()}
        page = read(place / "package.json")
        for part in ("dependencies", "devDependencies"):
            packages |= set(page[part]) if isinstance(page.get(part), dict) else set()
    found = {plugin for plugin, spec in COSTLY.items()
             if files & set(spec.get("files", ()))
             or any(name == want or (want.endswith("/") and name.startswith(want))
                    for want in spec.get("packages", ()) for name in packages)}
    try:
        lines = (Path(folder) / KEPT).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError):
        lines = []
    return found | {line.split("#")[0].strip() for line in lines if "@" in line.split("#")[0]}


def installed() -> set:
    return settings_merge.piece(Path(__file__).resolve().parents[1] / "plugins.on" / "install.py").installed()


def fit(folder: Path, have: set | None = None) -> dict:
    """plugin -> on or off for this folder. One that is needed but not installed here gets no switch."""
    want = needed(folder)
    have = (installed() if have is None else have) if want else set()
    own = read(Path(folder) / ".claude" / "settings.json").get("enabledPlugins") or {}    # settings.local.json would beat it
    switches = {**{name: False for name in COSTLY if name not in want}, **{name: True for name in sorted(want & have)}}
    return {name: on for name, on in switches.items() if name not in own}


def install(repo: Path, off: list | None = None, fitted: bool = False) -> None:
    switches = {name: False for name in off or ([] if fitted else WEB)}
    if fitted:
        switches = {**fit(Path(os.environ.get("GHM_APPLY_FOR") or repo)), **switches}
    settings_merge.plugins(Path(repo).resolve(), switches)


def fit_selftest(tmp: Path) -> list:
    """--fit: what a folder needs stays, the rest of COSTLY goes off, and a stage is fitted to the real folder."""
    import subprocess
    vercel, expo = "vercel@claude-plugins-official", "expo@claude-plugins-official"
    context7, bad = "context7@claude-plugins-official", []
    plain = tmp / "plain"
    (plain / "config").mkdir(parents=True)
    (plain / "package.json").write_text("[not an object", encoding="utf-8")
    bad += ["a folder that needs none kept one on"] * (fit(plain, {vercel}) != {name: False for name in COSTLY})
    (plain / KEPT).write_text(f"# mine\n{context7}  # docs\nother@m\n", encoding="utf-8")
    got = fit(plain, {"other@m"})
    bad += [f"{KEPT} was not followed: {got}"] * (context7 in got or got.get("other@m") is not True)
    (plain / "node_modules" / "x").mkdir(parents=True)
    (plain / "node_modules" / "x" / "vercel.json").write_text("{}", encoding="utf-8")
    bad += ["node_modules was read"] * (vercel in needed(plain))
    (plain / ".claude").mkdir()
    (plain / ".claude" / "settings.json").write_text(json.dumps({"enabledPlugins": {expo: True}}), encoding="utf-8")
    bad += ["a switch of the folder's own settings.json was overruled"] * (expo in fit(plain, set()))
    app = tmp / "mono" / "apps" / "web"
    app.mkdir(parents=True)
    (app / "package.json").write_text('{"dependencies": {"@vercel/og": "1", "next": "1", "expo-blur": "1"}}', encoding="utf-8")
    got = fit(tmp / "mono", {vercel})
    bad += [f"a vercel app two levels down: {got}"] * (got.get(vercel) is not True or got.get(expo) is not False)
    stage = tmp / "stage"
    subprocess.run(["git", "init", "-q", str(stage)], check=True)
    before = os.environ.get("GHM_APPLY_FOR")
    os.environ["GHM_APPLY_FOR"] = str(tmp / "mono")
    try:
        install(stage, fitted=True)
    finally:
        os.environ.pop("GHM_APPLY_FOR") if before is None else os.environ.update(GHM_APPLY_FOR=before)
    have = read(stage / ".claude" / "settings.json")["enabledPlugins"]
    return bad + [f"--fit in a stage did not look at the real folder: {have}"] * (
        have.get(vercel) is False or have.get("caveman@caveman") is not False)


def selftest() -> int:
    """Installed into throwaway git repos: without --off the WEB plugins are switched off, with --off only the one
    named, a plugin the repo already switched on stays on, nothing else is written, a second install changes nothing."""
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / ".claude").mkdir()
        (repo / ".claude/settings.json").write_text(json.dumps({"enabledPlugins": {WEB[0]: True}}), encoding="utf-8")
        install(repo)
        have = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["enabledPlugins"]
        bad += ["a plugin the repo switched on was switched off"] * (have.get(WEB[0]) is not True)
        bad += ["the WEB plugins were not switched off"] * any(have.get(name) is not False for name in WEB[1:])
        bad += ["a file besides the settings was written"] * (set(tree(repo)) != {".claude/settings.json"})
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        named = Path(tmp) / "named"
        subprocess.run(["git", "init", "-q", str(named)], check=True)
        install(named, ["x@market"])
        have = json.loads((named / ".claude/settings.json").read_text(encoding="utf-8"))["enabledPlugins"]
        bad += [f"--off x@market switched {have}"] * (have != {"x@market": False})
        bad += fit_selftest(Path(tmp))
    for item in bad:
        print("  " + item)
    print("PLUGINS.LEAN FAILED" if bad else "PLUGINS.LEAN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--off", action="append", default=[], help="a plugin to switch off, as name@marketplace")
    ap.add_argument("--fit", action="store_true", help="switch off the costly plugins this folder does not need")
    a = ap.parse_args()
    install(a.repo, a.off, a.fit)
    print("plugins.lean installed")
