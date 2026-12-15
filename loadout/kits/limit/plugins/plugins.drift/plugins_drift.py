"""PostToolUse hook: an edit to a file a plugin is built from says, once, which plugin to rebuild.

    PostToolUse hook (Write|Edit|MultiEdit|NotebookEdit):  python -S -B .claude/hooks/plugins_drift.py
    python plugins_drift.py --selftest

For a repo built like GithubMaster: loadout/plugins/pluginGHM.py builds each plugin's hooks from the installers
its loadout/plugins/<plugin>/pieces.txt names. An edit to one of those install.py files, or to a pieces.txt,
changes what `build` writes; an edit to pluginGHM.py, run.sh or settings_merge.py may change every plugin. The
session is told the plugin and the command, once per plugin per session (plugins-drift.json in the git
folder). A script's own code needs no rebuild: hooks run it where it lies. Silent in any other repo.

A file at the repo root that Claude Code loads into a plugin by itself (pluginGHM.py's AUTOLOADED: .mcp.json,
agents/, commands/, skills/ and the rest) names every plugin too: each plugin's root is the repo's, so it would ship
in all of them, and `build` refuses until it is gone.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, EVERY = "plugins-drift.json", {"loadout/plugins/pluginGHM.py", "loadout/plugins/run.sh",
                                      "loadout/settings_merge.py"}
# pluginGHM.py's AUTOLOADED, kept here so this hook imports no builder at every edit; its selftest compares the two
ROOTED = (".mcp.json", ".lsp.json", "settings.json", "hooks/hooks.json", "agents", "commands", "skills",
          "output-styles", "monitors", "bin")


def rooted(rel: str) -> bool:
    """A path a plugin whose source is the repo root would load by itself."""
    return any(rel == r or rel.startswith(r + "/") for r in ROOTED)


def fed(top: Path, rel: str) -> list:
    """The plugins whose build reads the file at `rel`."""
    found = []
    for listing in sorted((top / "loadout" / "plugins").glob("*/pieces.txt")):
        plugin = listing.parent.name
        pieces = [ln.split("#")[0].split()[0] for ln in listing.read_text(encoding="utf-8").splitlines()
                  if ln.split("#")[0].strip()]
        if rel in EVERY or rooted(rel) or rel == f"loadout/plugins/{plugin}/pieces.txt" or \
                any(rel == f"loadout/{piece}/install.py" for piece in pieces):
            found.append(plugin)
    return found


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if not (top / "loadout" / "plugins" / "pluginGHM.py").is_file():
        return None
    ask = ev.get("tool_input") or {}
    path = str(ask.get("file_path") or ask.get("notebook_path") or "") if isinstance(ask, dict) else ""
    if not path:
        return None
    try:
        rel = Path(path).resolve().relative_to(top.resolve()).as_posix()
    except ValueError:
        return None
    state = kit.load(top, STATE)
    told = state.setdefault(str(ev.get("session_id")), [])
    new = [p for p in fed(top, rel) if p not in told]
    if not new:
        return None
    told += new
    kit.save(top, STATE, dict(list(state.items())[-20:]))
    if rooted(rel):
        return kit.context("PostToolUse", f"[plugins.drift] {rel} is at the repo root, where Claude Code loads it into "
                                          f"every plugin built here ({', '.join(new)}). `python -B loadout/plugins/"
                                          "pluginGHM.py build` refuses until it is out of the root; a server only "
                                          "this PC needs: `claude mcp add --scope local`.")
    return kit.context("PostToolUse", f"[plugins.drift] {rel} feeds the plugin{'s' * (len(new) > 1)} "
                                      f"{', '.join(new)}. Before committing: python -B loadout/plugins/pluginGHM.py "
                                      f"build{' ' + new[0] if len(new) == 1 else ''} (`check` says BEHIND until then).")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    ev = lambda rel, s="s": {"cwd": str(top), "session_id": s, "tool_input": {"file_path": str(top / rel)}}  # noqa
    bad += ["spoke where there are no plugins"] * (reply(ev("loadout/kits/a/a.b/install.py")) is not None)
    (top / "loadout/plugins/p1").mkdir(parents=True)
    (top / "loadout/plugins/p2").mkdir(parents=True)
    (top / "loadout/plugins/pluginGHM.py").write_text("", encoding="utf-8")
    (top / "loadout/plugins/p1/pieces.txt").write_text("# x\nkits/a/a.b\n", encoding="utf-8")
    (top / "loadout/plugins/p2/pieces.txt").write_text("guards/c/c.d --flag\n", encoding="utf-8")
    got = str(reply(ev("loadout/kits/a/a.b/install.py")))
    bad += ["installer edit not named"] * ("p1" not in got or "build p1" not in got or "p2" in got)
    bad += ["told twice"] * (reply(ev("loadout/plugins/p1/pieces.txt")) is not None)
    bad += ["script edit named"] * (reply(ev("loadout/kits/a/a.b/a.py", "t")) is not None)
    bad += ["args broke the match"] * ("p2" not in str(reply(ev("loadout/guards/c/c.d/install.py", "t"))))
    got = str(reply(ev("loadout/plugins/run.sh", "u")))
    bad += ["run.sh edit did not name every plugin"] * ("p1, p2" not in got)
    got = str(reply(ev(".mcp.json", "v")))
    bad += [f"a root .mcp.json edit did not name every plugin as loaded: {got[:200]}"] * (
        "p1, p2" not in got or "loads it into every plugin" not in got)
    bad += ["a file inside agents/ was not seen"] * ("agents/a.md is at the repo root" not in str(reply(ev("agents/a.md", "w"))))
    bad += ["a skills file deeper in loadout/ counted as the root's"] * (reply(ev("loadout/skills/x.md", "y")) is not None)
    builder = Path(__file__).resolve().parents[4] / "plugins" / "pluginGHM.py"
    if builder.is_file():       # in GithubMaster: the list here is the builder's
        named = re.search(r"AUTOLOADED = \(([^)]*)\)", builder.read_text(encoding="utf-8"))
        bad += ["ROOTED is not pluginGHM.py's AUTOLOADED"] * (not named or tuple(re.findall(r'"([^"]+)"', named.group(1)))
                                                               != ROOTED)
    bad += ["a notebook edit was not seen"] * ("p1, p2" not in str(reply({"cwd": str(top), "session_id": "nb", "tool_input": {
        "notebook_path": str(top / "loadout/plugins/run.sh")}})))
    bad += ["a file outside the repo spoke"] * (reply({"cwd": str(top), "tool_input": {"file_path": "/x/y"}}) is not None)
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "plugins_drift.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "plugins_drift.py").is_file())
    return kit.report("PLUGINS.DRIFT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
