"""Have a session write its handoff before the prompt cache is lost, and at the size where it would be compacted.

    python <GithubMaster>/loadout/kits/limit/cache/cache.handoff/install.py <repo> [--handoffs <folder> | --handoffs vault]
                                                                        [--commands] [--return] [--hold] [--base]
    python install.py --selftest

Copies idle_handoff.py to .claude/hooks/ and wires it: Stop twice (at once, the closing and size checks; and as an
async hook that may wake the idle session, the 50-minute timer), PreCompact auto (the note by code before anything
is summarised away), SessionEnd (a cleared session's timer stays silent; the ledger) and SessionStart clear (the
note is marked offered and, without packet.state, named in one line). Its docstring says when it speaks, what it
asks for and what was measured.
--handoffs <folder> names the folder the handoffs go to (kept relative to the repo, or with ~); one outside the
repo is added to permissions.additionalDirectories so the note is written with no permission prompt. --handoffs
vault finds a 'vaults/... handoffs' folder the repo already has, else makes vaults/handoffs, and writes its VAULT.md;
where the folder is absent (a cloud clone) the hook writes into the repo's own folder. --base also writes a
Handoffs.base view there, not checked (no Obsidian here). --commands writes /handoff (start this session's note
now) and /resume (the newest finished note and its 'Start here' lines). --return wires the cold-return guard on
UserPromptSubmit and SessionStart resume|fork: off by default, in no preset (fork F6 is Max's). --hold makes an
automatic compaction wait for the note (GHM_HANDOFF_HOLD_COMPACT=1) and wires PostToolBatch to ask for it mid-turn.
Without an option it adds no tokens until it speaks; each stop starts one small process that sleeps. Seen live
2026-11-24: the size check held a headless session's stop and the note came back whole; with the timer at 2
minutes an interactive session was woken 2 minutes 2 seconds after it stopped. The timer's own time limit is an
hour (settings_merge.LONGER). Stacks on anything; with packet.state the next session is given the note after
/clear. Safe to run again.
"""

import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/idle_handoff.py"'
VAULT = """# Handoffs

Notes one Claude session leaves for the next, written by cache.handoff (GithubMaster). One note a file, named
YYYY-MM-DD_HHMMSS_<session>_handoff.md; INDEX.md lists the newest twelve and is rewritten whole by the hook.
The block 'By code' in each note is taken from the transcript and git; the rest the session wrote.
"""
BASE = """# Written by cache.handoff --base. Not checked: no Obsidian was at hand where it was made.
filters:
  and:
    - file.name.contains("_handoff")
views:
  - type: table
    name: Handoffs
    order:
      - file.name
      - status
      - branch
      - tokens
      - why
    sort:
      - property: file.name
        direction: DESC
"""
COMMANDS = {
    "handoff.md": """---
description: Write the handoff for this session now (cache.handoff)
allowed-tools: Bash(python -S -B .claude/hooks/idle_handoff.py start)
---
Run `python -S -B .claude/hooks/idle_handoff.py start` with the Bash tool, from the project's top folder. It starts this
session's handoff note by code and prints the instruction for filling it. Then do exactly what it prints.
""",
    "resume.md": """---
description: The newest finished handoff note and its 'Start here' lines (cache.handoff)
allowed-tools: Bash(python -S -B .claude/hooks/idle_handoff.py last)
---
Run `python -S -B .claude/hooks/idle_handoff.py last` with the Bash tool, from the project's top folder. It prints the path
of the newest finished handoff note of this repo and its 'Start here' lines. Read that note, then go on from it.
""",
}


def vault(repo: Path) -> Path:
    """The vault folder of `--handoffs vault`: a 'vaults/... handoffs' folder the repo has, else vaults/handoffs."""
    found = sorted(p for p in repo.glob("*/vaults/*handoffs") if p.is_dir()) + sorted(p for p in repo.glob("vaults/*handoffs") if p.is_dir())
    return found[0] if found else repo / "vaults" / "handoffs"


def stored(repo: Path, place: Path) -> str:
    """How the folder is written into the settings: relative to the repo, else with ~, else whole."""
    if place.is_relative_to(repo):
        return place.relative_to(repo).as_posix()
    home = Path.home().resolve()
    return "~/" + place.relative_to(home).as_posix() if place.is_relative_to(home) else place.as_posix()


def outside(repo: Path, place: Path) -> None:
    """A folder outside the repo goes into permissions.additionalDirectories, so writing there asks nothing."""
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    have = settings.setdefault("permissions", {}).setdefault("additionalDirectories", [])
    if place.as_posix() not in have:
        have.append(place.as_posix())
        settings_merge.save(target, settings)


def install(repo: Path, handoffs: str = "", commands: bool = False, cold: bool = False, hold: bool = False, base: bool = False) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "idle_handoff.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "idle_handoff.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its shell-write reader
    hooks = {"Stop": [{"hooks": [
                {"type": "command", "command": HOOK},
                {"type": "command", "command": HOOK + " --wait", "async": True, "asyncRewake": True}]}],   # an hour: settings_merge.LONGER
             "PreCompact": [{"matcher": "auto", "hooks": [{"type": "command", "command": HOOK + " --precompact"}]}],
             "SessionEnd": [{"hooks": [{"type": "command", "command": HOOK + " --end"}]}],
             "SessionStart": [{"matcher": "clear", "hooks": [{"type": "command", "command": HOOK + " --cleared"}]}]}
    if cold:
        hooks["UserPromptSubmit"] = [{"hooks": [{"type": "command", "command": HOOK + " --return"}]}]
        hooks["SessionStart"].append({"matcher": "resume|fork", "hooks": [{"type": "command", "command": HOOK + " --return"}]})
    if hold:
        hooks["PostToolBatch"] = [{"hooks": [{"type": "command", "command": HOOK + " --batch"}]}]
    settings_merge.merge(repo, hooks)
    if hold:
        settings_merge.env(repo, {"GHM_HANDOFF_HOLD_COMPACT": "1"}, replace=True)
    if handoffs:
        place = vault(repo) if handoffs == "vault" else Path(os.path.expanduser(handoffs))
        place = (place if place.is_absolute() else repo / place).resolve()
        place.mkdir(parents=True, exist_ok=True)
        if handoffs == "vault" and not (place / "VAULT.md").exists():
            (place / "VAULT.md").write_text(VAULT, encoding="utf-8", newline="\n")
        if base and not (place / "Handoffs.base").exists():
            (place / "Handoffs.base").write_text(BASE, encoding="utf-8", newline="\n")
        if not place.is_relative_to(repo):
            outside(repo, place)
        settings_merge.env(repo, {"GHM_HANDOFF_DIR": stored(repo, place)}, replace=True)
    if commands:
        (repo / ".claude" / "commands").mkdir(parents=True, exist_ok=True)
        for name, text in COMMANDS.items():
            (repo / ".claude" / "commands" / name).write_text(text, encoding="utf-8", newline="\n")


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp()).resolve()   # Windows: the 8.3 short name otherwise
    home = tmp / "home"
    home.mkdir()
    # Windows reads the home folder from USERPROFILE, never HOME (Path.home, expanduser): set both, or the
    # note goes to the real home and the test looks for it in vain (Windows CI, 2026-12-02).
    was = {name: os.environ.get(name) for name in ("HOME", "USERPROFILE")}
    os.environ.update(HOME=str(home), USERPROFILE=str(home))
    try:
        repo = tmp / "repo"
        repo.mkdir()
        install(repo)
        settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        hooks = settings.get("hooks", {})
        bad += ["the hook was not copied"] * (not (repo / ".claude" / "hooks" / "idle_handoff.py").is_file())
        bad += ["Stop does not run the checks and the async timer"] * (
            [h.get("async", False) for h in hooks.get("Stop", [{}])[0].get("hooks", [])] != [False, True])
        bad += ["the timer did not get its hour"] * (hooks["Stop"][0]["hooks"][1].get("timeout") != 3600)
        bad += ["PreCompact auto, SessionEnd or SessionStart clear is not wired"] * (
            hooks.get("PreCompact", [{}])[0].get("matcher") != "auto" or "--end" not in json.dumps(hooks.get("SessionEnd"))
            or hooks.get("SessionStart", [{}])[0].get("matcher") != "clear")
        bad += ["an option was wired without being asked for"] * bool(
            {"UserPromptSubmit", "PostToolBatch"} & set(hooks) or (repo / ".claude" / "commands").exists() or "env" in settings and "GHM_HANDOFF_DIR" in settings["env"])
        install(repo, "vault", commands=True, cold=True, hold=True)
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        install(repo, "vault", commands=True, cold=True, hold=True)
        bad += ["a second run changed the settings"] * ((repo / ".claude" / "settings.json").read_text(encoding="utf-8") != first)
        settings = json.loads(first)
        bad += ["the vault folder, its VAULT.md or its setting is not there"] * (
            not (repo / "vaults" / "handoffs" / "VAULT.md").is_file() or settings["env"].get("GHM_HANDOFF_DIR") != "vaults/handoffs")
        bad += ["the cold-return guard is not wired on both events"] * (
            "--return" not in json.dumps(settings["hooks"].get("UserPromptSubmit")) or settings["hooks"]["SessionStart"][-1].get("matcher") != "resume|fork")
        bad += ["the hold is not wired"] * ("--batch" not in json.dumps(settings["hooks"].get("PostToolBatch")) or settings["env"].get("GHM_HANDOFF_HOLD_COMPACT") != "1")
        bad += ["/handoff or /resume was not written"] * (not all((repo / ".claude" / "commands" / n).is_file() for n in COMMANDS))
        bad += ["a group was doubled"] * (len(settings["hooks"]["Stop"]) != 1 or len(settings["hooks"]["SessionStart"]) != 2)
        other = tmp / "other"
        other.mkdir()
        (other / "workshop" / "vaults" / "perm handoffs").mkdir(parents=True)
        install(other, "vault")
        bad += ["an existing 'vaults/... handoffs' folder was not found"] * (
            json.loads((other / ".claude" / "settings.json").read_text(encoding="utf-8"))["env"]["GHM_HANDOFF_DIR"] != "workshop/vaults/perm handoffs")
        install(other, "~/notes/handoffs", base=True)
        settings = json.loads((other / ".claude" / "settings.json").read_text(encoding="utf-8"))
        bad += ["a folder under home is not kept with ~, or not made"] * (
            settings["env"]["GHM_HANDOFF_DIR"] != "~/notes/handoffs" or not (home / "notes" / "handoffs").is_dir())
        bad += ["a folder outside the repo is not in additionalDirectories"] * (
            (home / "notes" / "handoffs").resolve().as_posix() not in settings.get("permissions", {}).get("additionalDirectories", []))
        bad += ["--base wrote no Handoffs.base, or did not say it is not checked"] * (
            "Not checked" not in (home / "notes" / "handoffs" / "Handoffs.base").read_text(encoding="utf-8"))
    finally:
        for name, value in was.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        shutil.rmtree(tmp, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("CACHE HANDOFF INSTALL FAILED" if bad else "CACHE HANDOFF INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    where = (args + [""])[args.index("--handoffs") + 1] if "--handoffs" in args else ""
    if "--handoffs" in args and (not where or where.startswith("--")):
        sys.exit("cache.handoff: --handoffs needs a folder, or the word vault")
    install(Path(args[0]), where, "--commands" in args, "--return" in args, "--hold" in args, "--base" in args)
    print("cache.handoff installed")
