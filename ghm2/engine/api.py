"""`ghm api <name>`: one JSON document for the apps (desktop, dashboard, VS Code). Every fault is raised as Misuse,
so the door prints {"error", "usage"} and nothing else."""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from engine import catalog, ledger, place, programs, tools

NAMES = ("status", "stacks", "presets", "pieces", "programs", "plan", "usage", "chains")
SERVED = {"apply", "plan", "doctor", "ready", "new", "track", "untrack", "usage", "update", "chain", "clinic", "compile"}
CLINIC_QUICK = "acupuncturist,coroner,somnologist"
CLINIC_WAIT = 20
MANAGERS = (("apt-get", ["install", "-y"]), ("dnf", ["install", "-y"]), ("pacman", ["-S", "--noconfirm"]),
            ("zypper", ["install", "-y"]), ("apk", ["add"]))


class Misuse(Exception):
    def __init__(self, error: str, usage: str):
        super().__init__(error)
        self.usage = usage


class _Args(argparse.ArgumentParser):
    def error(self, message: str):
        raise Misuse(message.replace("the following arguments are required:", "missing:"), self.usage)


def unknown(name: str) -> Misuse:
    listed = ", ".join(NAMES)
    return Misuse(f"REFUSED: there is no api {name!r}. They are: {listed}", f"ghm api <{'|'.join(NAMES)}> [args]")


def presets() -> dict:
    merge = place.sdk("settings_merge")
    return merge.piece(place.loadout() / "presets" / "presetGHM.py").presets()


def install_command(name: str) -> list[str]:
    words = shlex.split(programs.programs()[name][0] or "")
    if words[:1] == ["pkg"]:
        manager = next(((tool, flags) for tool, flags in MANAGERS if shutil.which(tool)), None)
        if not manager:
            return []
        root = not hasattr(os, "geteuid") or os.geteuid() == 0
        words = (["sudo"] if not root and shutil.which("sudo") else []) + [manager[0], *manager[1], *words[1:]]
    return words + ["--accept-source-agreements", "--accept-package-agreements"] if words[:1] == ["winget"] else words


def needlecount(repo: Path) -> int | None:
    try:
        said = subprocess.run([sys.executable, "-B", str(place.GHM2 / "ghm.py"), "clinic", str(repo), "--only", CLINIC_QUICK],
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=CLINIC_WAIT).stdout
        return sum("needle:" in line for line in said.splitlines())
    except (Exception, SystemExit):
        return None


def cardof(repo: Path) -> dict:
    repo = Path(repo).resolve()
    state = {"path": repo.as_posix(), "name": repo.name, "exists": repo.is_dir(), "stacks": [], "preset": None,
             "faults": [], "missing": {}, "alive": False}
    if not repo.is_dir():
        state["faults"] = ["the folder is not there"]
        return state
    chosen = repo / ".claude" / "preset.txt"
    state["preset"] = (chosen.read_text(encoding="utf-8").split() or [None])[0] if chosen.is_file() else None
    try:
        from engine import health
        state["stacks"] = catalog.Record.read(repo).stacks
        state["faults"] = health.faults(repo)
        state["missing"] = programs.missing(tools.pieceset(repo))
    except (Exception, SystemExit) as error:
        state["faults"].append(f"could not examine: {type(error).__name__}: {error}")
    state["alive"] = not state["faults"] and not state["missing"]
    state["clinic_findings"] = needlecount(repo)
    return state


def answer(name: str, args: list) -> object:
    if name == "status":
        repos = [Path(arg) for arg in args] or ledger.known()
        return {"version": place.VERSION, "home": place.home().as_posix(), "owner": ledger.owner(),
                "platform": sys.platform, "workspaces": [cardof(repo) for repo in repos]}
    if name == "stacks":
        return [{"name": s, "for": catalog.purpose(s), "pieces": [row.piece for row in catalog.lineup([s])]}
                for s in catalog.stacks()]
    if name == "presets":
        return [{"name": key, "for": value.get("for", ""), "pieces": [p.split()[0] for p in value.get("pieces", [])]}
                for key, value in presets().items()]
    if name == "pieces":
        return [{"name": p.rsplit("/", 1)[-1], "kind": p.split("/")[0], "path": f"loadout/{p}",
                 "says": catalog.describe(p), "needs": list(programs.needs([p]))} for p in catalog.every_piece()]
    if name == "programs":
        wanted = programs.needs(tools.pieceset(Path(args[0]).resolve())) if args else {k: [] for k in programs.programs()}
        return [{"name": key, "what": programs.programs()[key][1], "there": programs.there(key),
                 "command": shlex.join(install_command(key)) or None, "needed_by": users} for key, users in wanted.items()]
    if name == "plan":
        parser = _Args(prog="ghm api plan", add_help=False, usage="ghm api plan <repo> <stack> [--with X] [--without Y]")
        parser.add_argument("repo", type=Path)
        parser.add_argument("stack")
        parser.add_argument("--with", dest="extra", action="append", default=[])
        parser.add_argument("--without", action="append", default=[])
        given = parser.parse_args(args)
        extra = {catalog.typed(w[0]): w[1:] for w in map(shlex.split, given.extra) if w}
        rows = catalog.lineup([given.stack], extra, [catalog.typed(w) for w in given.without])
        return {"lines": catalog.plan_lines(rows, given.repo.name)}
    if name == "usage":
        from engine import ledgerbook
        rows = ledgerbook.sittings(Path(args[0]).resolve()) if args else []
        plain = lambda row: {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()}  # noqa: E731
        spent = lambda row: sum(int(row.get(k) or 0) for k in ("in", "write", "read", "out"))  # noqa: E731
        return {"sessions": [plain(r) | {"start": plain(r)["began"], "tokens": spent(r)} for r in rows],
                "weeks": [{"week": r["label"], "tokens": spent(r), "sessions": r.get("count", 0)} for r in ledgerbook.weekly(rows)],
                "scoreboard": ledgerbook.scoreboard(rows) if rows else []}
    if name == "chains":
        from engine import buttons
        return buttons.described(place.data()) | {"served": sorted(SERVED)}
    raise unknown(name)
