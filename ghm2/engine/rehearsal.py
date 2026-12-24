"""Uninstall by rehearsal: what GithubMaster wrote into a workspace is learnt by applying the workspace's own record
(config/stack.txt, .claude/preset.txt) to an empty folder, never guessed. Then exactly that comes out: each file
still as written is deleted, each hook group, rule and setting it wrote is taken out of the settings, and a file
changed since is kept and named. Everything changed is first zipped under <data>/backups/.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from engine import ledger, place, programs

LISTS = ("config/checks.txt", "config/allowed-new.txt", "config/do-not-edit.txt")
SETTINGS = (".claude/settings.json", ".claude/settings.local.json")
GIT_TIMEOUT = 120
PRESET_TIMEOUT = 3600


def loadjson(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    except ValueError:
        return {}


def git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT).stdout.strip()


@contextlib.contextmanager
def dummies():
    """PATH with a do-nothing stand-in, last, for each program pieces run: an installer that only looks for its
    program must still write what it wrote, on a PC that has since lost the program."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp)
        for name in programs.programs():
            if name in ("python", "git"):
                continue
            (folder / name).write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
            (folder / name).chmod(0o755)
            (folder / f"{name}.bat").write_text("@exit /b 0\r\n", encoding="utf-8")
        old = os.environ.get("PATH", "")
        os.environ["PATH"] = old + os.pathsep + str(folder)
        try:
            yield
        finally:
            os.environ["PATH"] = old


@contextlib.contextmanager
def hushed():
    """stdout of this process and of every installer it starts, caught at the file descriptor; yields the text."""
    caught = {"text": ""}
    sys.stdout.flush()
    keep = os.dup(1)
    with tempfile.TemporaryFile(mode="w+b") as sink, contextlib.redirect_stdout(io.StringIO()) as mine:
        os.dup2(sink.fileno(), 1)
        try:
            yield caught
        finally:
            sys.stdout.flush()
            os.dup2(keep, 1)
            os.close(keep)
            sink.seek(0)
            caught["text"] = sink.read().decode("utf-8", "replace") + mine.getvalue()


def rehearse(repo: Path, folder: Path) -> str:
    """The record applied to `folder` (empty, git). Returns what a step that stopped said, '' when none did."""
    from verbs.fit import apply_to
    subprocess.run(["git", "init", "-q", str(folder)], capture_output=True, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
    said = []
    with dummies():
        if (repo / "config" / "stack.txt").is_file():
            (folder / "config").mkdir(parents=True, exist_ok=True)
            (folder / "config" / "stack.txt").write_bytes((repo / "config" / "stack.txt").read_bytes())
            with hushed() as out:
                try:
                    code, _ = apply_to(folder, None, [], [])
                except SystemExit as stop:
                    code = stop.code if isinstance(stop.code, int) else 1
                    print(stop.code if isinstance(stop.code, str) else "", file=sys.stderr)
            if code:
                said.append(out["text"][-400:])
        record = repo / ".claude" / "preset.txt"
        if record.is_file():
            name = (record.read_text(encoding="utf-8").split() or [""])[0]
            step = [sys.executable, "-B", str(place.loadout() / "presets" / "presetGHM.py"), "apply", name, str(folder)]
            try:
                done = subprocess.run(step, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                      stdin=subprocess.DEVNULL, timeout=PRESET_TIMEOUT)
                if done.returncode:
                    said.append((done.stdout + done.stderr)[-400:])
            except subprocess.TimeoutExpired:
                said.append(f"presetGHM.py was still running after {PRESET_TIMEOUT} seconds and was stopped")
    return "\n".join(said)


def unwire(settings: dict, written: dict) -> tuple[dict, int]:
    """settings less what the rehearsal wrote: its hook groups (respelled the same counts), its rules, and its env
    values and plugin switches that still hold the value it wrote."""
    respells = place.sdk("settings_merge").respells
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
    for section in ("hooks", "permissions", "env", "enabledPlugins"):
        if isinstance(settings.get(section), dict) and not any(settings[section].values()):
            del settings[section]
    return settings, taken


@dataclass
class Removal:
    repo: Path
    delete: list = field(default_factory=list)
    edit: dict = field(default_factory=dict)       # path -> new text
    changes: list = field(default_factory=list)
    kept: list = field(default_factory=list)
    hooks_path: str = ""
    trouble: str = ""

    def lines(self) -> list[str]:
        out = [f"{self.repo}:"]
        out += [f"  delete  {path.relative_to(self.repo).as_posix()}" for path in self.delete]
        out += [f"  edit    {line}" for line in self.changes]
        out += [f"  keep    {rel} (changed since GithubMaster wrote it: yours to look at)" for rel in self.kept]
        out += [f"  git     core.hooksPath ({self.hooks_path}) unset"] if self.hooks_path else []
        out += [f"  note    the rehearsal stopped early, so some pieces may be left: {self.trouble.strip()[:300]}"] if self.trouble else []
        return out


def survey(repo: Path) -> Removal:
    """What taking GithubMaster out of `repo` would do, worked out from a rehearsal. Changes nothing."""
    gone = Removal(repo)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp) / repo.name
        folder.mkdir()
        gone.trouble = rehearse(repo, folder)
        written = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*")
                   if p.is_file() and ".git" not in p.relative_to(folder).parts}
        settings_written = {name: loadjson(folder / name) for name in SETTINGS}
        mcp_written = loadjson(folder / ".mcp.json").get("mcpServers", {})
        gone.hooks_path = git(folder, "config", "--get", "core.hooksPath")
    for rel, content in sorted(written.items()):
        path = repo / rel
        if rel in settings_written or rel == ".mcp.json" or not path.is_file():
            continue
        if rel in ("config/stack.txt", ".claude/preset.txt") or path.read_bytes() == content:
            gone.delete.append(path)
        elif rel in LISTS:
            theirs = set(content.decode("utf-8", "replace").splitlines())
            lines = path.read_text(encoding="utf-8").splitlines()
            gone.edit[path] = "".join(line + "\n" for line in lines if line not in theirs or not line.strip())
            gone.changes.append(f"lines GithubMaster added taken out of {rel}")
        else:
            gone.kept.append(rel)
    for name, wrote in settings_written.items():
        path = repo / name
        if path.is_file() and wrote:
            settings, taken = unwire(loadjson(path), wrote)
            if taken:
                gone.edit[path] = json.dumps(settings, indent=2) + "\n"
                gone.changes.append(f"{taken} hook groups, rules and settings GithubMaster wrote taken out of {name}")
    if mcp_written and (repo / ".mcp.json").is_file():
        servers = loadjson(repo / ".mcp.json")
        out = [key for key in mcp_written if key in servers.get("mcpServers", {})]
        for key in out:
            del servers["mcpServers"][key]
        if out:
            gone.edit[repo / ".mcp.json"] = json.dumps(servers, indent=2) + "\n"
            gone.changes.append(f"MCP servers {', '.join(out)} taken out of .mcp.json")
    return gone


def backup(repo: Path, paths: list, why: str) -> Path | None:
    there = [path for path in paths if path.is_file()]
    if not there:
        return None
    folder = place.data() / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{Path(repo).name}-{time.strftime('%Y%m%d-%H%M%S')}-{why}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as kept:
        for path in there:
            kept.write(path, path.relative_to(repo).as_posix())
    return target


def carry_out(gone: Removal) -> Path | None:
    """Do what survey() found. Returns the backup zip."""
    repo = gone.repo
    saved = backup(repo, gone.delete + list(gone.edit), "uninstall")
    for path in gone.delete:
        path.unlink()
    for path, text in gone.edit.items():
        path.write_text(text, encoding="utf-8")
    if gone.hooks_path and git(repo, "config", "--get", "core.hooksPath") == gone.hooks_path:
        subprocess.run(["git", "-C", str(repo), "config", "--unset", "core.hooksPath"], stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT)
    for path in sorted({p.parent for p in gone.delete}, key=lambda p: len(p.parts), reverse=True):
        while path != repo and path.is_dir() and not any(path.iterdir()):
            path.rmdir()
            path = path.parent
    ledger.forget(repo)
    return saved


def excise(repo: Path, really: bool) -> int:
    if not ledger.is_workspace(repo):
        print(f"{repo}: GithubMaster recorded nothing here (no config/stack.txt, no .claude/preset.txt). Nothing to do.")
        return 0
    gone = survey(repo)
    print("\n".join(gone.lines()))
    if not really:
        print("WOULD DO the above. Nothing was changed: add --yes to do it.")
        return 0
    saved = carry_out(gone)
    print(f"UNINSTALLED from {repo}." + (f" Everything changed is saved in {saved}" if saved else ""))
    return 0
