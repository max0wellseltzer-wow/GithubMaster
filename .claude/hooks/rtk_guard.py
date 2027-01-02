"""PreToolUse Bash and PowerShell hook, installed by rtk.base as .claude/hooks/rtk_guard.py. Standard library only.

Permission rules are written for the plain command: `Bash(git reset --hard*)`, `Bash(git commit:*)`. With
rtk on PATH the same command can be typed as `rtk git reset --hard`, which no such rule matches. This hook
reads the deny and ask rules in force when the command runs (the repo's settings, its local settings and
the user's), takes a leading `rtk` off each part of the command (with its options and any subcommand that only runs what
follows: proxy, err, summary, test, run, bypass), and

    refuses        a part a deny rule covers
    asks Max       a part an ask rule covers, whether or not rtk rewrites it

It reads the rules at run time, so it does not matter which piece was installed first or what rule is
added later.

    --start        SessionStart: silent while RTK is on; says loudly that it is off, and puts a missing
                   hook back (alive). It cannot speak if every hook was stripped from the settings.
                   A resumed session (source=resume) is told nothing; under GHM_SUBAGENT=1 no hook is put back.
    --selftest
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
SOURCES = [ROOT / ".claude/settings.json", ROOT / ".claude/settings.local.json", Path.home() / ".claude/settings.json"]
INSTALLER = "rtk.base/install.py"     # under GHM_HOME/loadout at any depth; GHM_HOME is what the installer wrote into the settings' env


def alive() -> str:
    """SessionStart (--start). Nobody has to keep RTK on: it says nothing while RTK is on and wired, and says
    loudly that it is off and why. A hook missing from the settings is put back by the
    installer (only where this file was installed; GithubMaster runs it where it lives and is wired by Max).
    Where GithubMaster is, it reads from the settings (env GHM_HOME): no path to it is written in this file."""
    if not shutil.which("rtk"):
        return "RTK IS OFF: rtk is not installed, so no command output is shortened (install it: ghm ready --install-tools). Tell " + OWNER + "."
    found, settings = [f for f in SOURCES[:2] if f.is_file()], {}   # a --local apply wires only settings.local.json
    for source in found:
        try:
            part = json.loads(source.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return f"RTK WAS NOT CHECKED: .claude/{source.name} does not parse. Tell " + OWNER + "."
        settings = {**part, **settings, "hooks": {**part.get("hooks", {}), **settings.get("hooks", {})},
                    "env": {**part.get("env", {}), **settings.get("env", {})}}
    if not found:
        return "RTK WAS NOT CHECKED: this folder has no .claude/settings.json or settings.local.json. Tell " + OWNER + "."
    rows = hooks_before(SOURCES[0].parent.parent)
    wired = json.dumps(settings.get("hooks", {}).get("PreToolUse", []) if rows is None else rows)   # no hookkit: the settings alone
    if "rtk hook claude" not in wired or "rtk_guard.py" not in wired:
        if slot := rtk_slot_off(SOURCES[0].parent / "switchboard.json"):       # nothing is missing: an install would change the settings, and not that
            return f"RTK IS OFF: its hook is switched off in .claude/switchboard.json. `ghm context on {slot}` puts it on."
        loadout = Path(str(settings.get("env", {}).get("GHM_HOME") or "?")) / "loadout"
        if not loadout.is_dir() and (ROOT / "loadout").is_dir():   # GHM_HOME is another PC's path; this is GithubMaster
            loadout = ROOT / "loadout"
        installer = next(loadout.rglob(INSTALLER), loadout / INSTALLER) if loadout.is_dir() else loadout / INSTALLER
        if HERE.parent.name == "hooks" and installer.is_file() and os.environ.get("GHM_SUBAGENT") != "1":
            subprocess.run([sys.executable, "-B", str(installer), str(ROOT)], capture_output=True, timeout=120)
            return "RTK's hooks were missing from .claude/settings.json and were put back. They work from the next session."
        return f"RTK IS OFF: its hooks are missing from .claude/settings.json. Tell {OWNER}: GithubMaster's rtk.base installs them."
    # RTK on and wired: nothing to say. "RTK is on: N tokens saved" was told to every session and changed nothing
    # it did (2026-12-14: start bytes cut); `rtk gain -p` prints the tally for whoever asks.
    return pytest_raw().strip()


def rtk_slot_off(board: Path) -> str:
    """The id of a switchboard slot of RTK's that somebody switched off, "" when there is none."""
    try:
        slots = json.loads(board.read_text(encoding="utf-8-sig"))["slots"]
        return next((str(s["id"]) for s in slots if s.get("mode") == "off" and s["event"] == "PreToolUse"
                     and ("rtk hook claude" in s["command"] or "rtk_guard.py" in s["command"])), "")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""


def hooks_before(top: Path) -> list | None:
    """The PreToolUse commands the workspace runs, from hookkit.hooks_in_force: the one reader of the settings, the
    switchboard's slots that are not off and the start list. Read alone, the settings said RTK IS OFF at every
    session start and the installer ran again each time (2026-12-18). hookkit.py is beside this file where it was
    installed and in kits/ where it lives; None where it is in neither place."""
    kit = hookkit()
    return [row["command"] for row in kit.hooks_in_force(top, "PreToolUse")] if kit else None


def hookkit():
    """The module, or None where it is in neither place."""
    place = next((p for p in (HERE.parent, *HERE.parents[1:4]) if (p / "hookkit.py").is_file()), None)
    if place is None:
        return None
    if str(place) not in sys.path:
        sys.path.insert(0, str(place))
    import hookkit as kit
    return kit


# rtk 0.49 rewrites `python -m pytest` to `rtk pytest`, which runs pytest without the repo on the import path:
# every test then fails to import. Bench 2026-11-25 (269 headless runs): a session chased that fake ImportError
# for 6+ turns; leaving these raw cut a GithubMaster session's tokens by 46%. Only these forms break (35 commands
# probed raw against rewritten; plain `pytest` behaves the same both ways).
RAW = ["python -m pytest", "python3 -m pytest", "py -m pytest"]


def rewrites(command: str) -> bool:
    probe = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    out = subprocess.run(["rtk", "hook", "claude"], input=probe, capture_output=True, text=True, timeout=20).stdout
    return "updatedInput" in out


def pytest_raw() -> str:
    """rtk's own config (the path `rtk config` names) is told to leave RAW alone; then proven by one probe.
    Returns "" when nothing was wrong, else one sentence for the session."""
    if not rewrites("python -m pytest -q"):
        return ""
    head = subprocess.run(["rtk", "config"], capture_output=True, text=True, timeout=20).stdout.splitlines()
    path = Path(head[0].split(":", 1)[1].strip()) if head and head[0].startswith("Config:") else None
    if path is None:
        return " RTK STILL REWRITES `python -m pytest` (its config path could not be read): tests will fail to import."
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    line = "exclude_commands = [" + ", ".join(json.dumps(c) for c in RAW) + "]"
    found = re.search(r"^exclude_commands\s*=\s*\[(.*?)\]", text, re.M | re.S)
    if found:
        have = re.findall(r'"([^"]*)"', found.group(1))
        line = "exclude_commands = [" + ", ".join(json.dumps(c) for c in have + [c for c in RAW if c not in have]) + "]"
        text = text[:found.start()] + line + text[found.end():]
    elif re.search(r"^\[hooks\]\s*$", text, re.M):
        text = re.sub(r"^\[hooks\]\s*$", "[hooks]\n" + line, text, count=1, flags=re.M)
    else:
        text = text.rstrip() + ("\n\n" if text.strip() else "") + "[hooks]\n" + line + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if rewrites("python -m pytest -q"):
        return f" RTK STILL REWRITES `python -m pytest` after {path} was edited: tests will fail to import."
    return ""        # done right: nothing to say (the notice was never acted on)


def unreadable() -> list[Path]:
    """Settings files that exist and do not parse: their deny rules cannot be read, so they cannot be applied."""
    out = []
    for source in SOURCES:
        try:
            if source.is_file():
                json.loads(source.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            out.append(source)
    return out


def rules(kind: str) -> list[str]:
    """utf-8-sig: Windows PowerShell 5.1 saves UTF-8 with a byte-order mark, and plain utf-8 then failed to parse
    every rule, so `rtk <a denied command>` ran (found and fixed 2026-12-04; deny-bypass-audit's selftest)."""
    out = []
    for source in SOURCES:
        try:
            listed = json.loads(source.read_text(encoding="utf-8-sig")).get("permissions", {}).get(kind, [])
        except (OSError, ValueError):
            continue
        out += [rule[5:-1].replace(":*", "*") for rule in listed if rule.startswith("Bash(") and rule.endswith(")")]
    return out


def read(command: str) -> list[str]:
    """Each command of the line: as typed between its joints, and as kit.commands reads it, through VAR=x, sudo, brackets,
    $( ), bash -c and the like (guard.forcepush's reading, 2026-12-24: 15 of 16 such shapes hid an rtk command here)."""
    typed = [part.strip() for part in re.split(r"&&|\|\||[;|&\n]", command) if part.strip()]
    kit = hookkit()
    return typed + ([line for argv in kit.commands(command, slashes=os.name == "nt") if (line := " ".join(argv)) not in typed] if kit else [])


FLAG = r"(?:--command=|--shell\s+\S+\s+|-\S+\s+)"          # an rtk option before the command it runs
# `rtk`, its options, and a subcommand of it that only runs what follows (`rtk err CMD`, `rtk run -c CMD`)
WRAPPER = rf"(?:\S*[/\\])?rtk(?:\.exe)?\s+{FLAG}*(?:(?:proxy|err|summary|test|run|bypass)\s+{FLAG}*)?"


def bare(part: str) -> str:
    return re.sub(rf"^(?:{WRAPPER})+", "", part)


def parts(command: str) -> list[str]:
    return [bare(part) for part in read(command)]


def covered(command: str, kind: str) -> str:
    patterns = rules(kind)
    return next((part for part in parts(command) for pattern in patterns
                 if fnmatch.fnmatchcase(part, pattern) or fnmatch.fnmatchcase(part, pattern.rstrip("*").rstrip())), "")


def resumed() -> bool:
    """A resumed session already holds what --start said: it is told nothing new."""
    try:
        event = json.loads(sys.stdin.read() or "{}") if not sys.stdin.isatty() else {}
    except (OSError, ValueError):
        return False
    return isinstance(event, dict) and event.get("source") == "resume"


def selftest_start() -> list:
    """The start hook's half (it was shadowed by the second def below until 2026-12-15, so it never ran)."""
    bad = []
    said = lambda source: subprocess.run([sys.executable, "-S", "-B", str(HERE), "--start"], capture_output=True,  # noqa: E731
                                         text=True, input=json.dumps({"source": source}), timeout=60).stdout
    bad += ["a resumed session was told about RTK again"] * bool(said("resume").strip())
    fresh = said("startup")
    bad += ["a fresh start was told RTK's tally (start bytes that change nothing)"] * ("tokens saved" in fresh)
    bad += ["RTK is off here and a fresh start was not told"] * (not shutil.which("rtk") and "RTK IS OFF" not in fresh)
    bad += ["a part is not split off a joined command"] * (parts("cd x && rtk git push") != ["cd x", "git push"])
    global SOURCES, ROOT, pytest_raw
    import tempfile
    held, path, probe, root = SOURCES, os.environ.get("PATH", ""), pytest_raw, ROOT
    # these read the wiring only; wired, alive() probes rtk itself, and the fake on PATH is no rtk (a Windows rtk.exe
    # of text runs nowhere): CI without rtk raised FileNotFoundError there (2026-12-19).
    pytest_raw = lambda: ""  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:            # rtk installed, its hooks not wired: the start says so
        fake = Path(tmp) / ("rtk.exe" if os.name == "nt" else "rtk")
        fake.write_bytes(b"#!/bin/sh\n")   # bytes: a \r after /bin/sh (CI's --crlf run) names no shell
        fake.chmod(0o755)
        conf = Path(tmp) / ".claude"
        conf.mkdir()
        (conf / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": []}}), encoding="utf-8")
        # ROOT too: the hook that is "put back" was installed into the real repo, whose committed settings.json then named this PC
        SOURCES, ROOT, os.environ["PATH"] = [conf / "settings.json", conf / "none.json"], Path(tmp), tmp + os.pathsep + path
        entry = {"hooks": [{"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run PreToolUse'}]}
        slots = [{"event": "PreToolUse", "command": "rtk hook claude"}, {"event": "PreToolUse", "command": "python rtk_guard.py"}]
        try:
            unwired = alive()
            # the hooks as a switchboard's slots: settings.json then names the board only (said RTK IS OFF, 2026-12-18)
            (conf / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [entry]}}), encoding="utf-8")
            for name, board, held_on in [("slots of the board", slots, True),
                                         ("a slot switched off", [{**slots[0], "mode": "off", "id": "x"}, slots[1]], False),
                                         ("another event's slots", [{**slot, "event": "Stop"} for slot in slots], False)]:
                (conf / "switchboard.json").write_text(json.dumps({"slots": board}), encoding="utf-8")
                if ("RTK IS OFF" not in alive() and "put back" not in alive()) != held_on:
                    bad.append(f"RTK's hooks as {name} were read as {'not ' * held_on}wired")
                if ("ghm context on x" in alive()) != ("off" in name):
                    bad.append(f"RTK's hooks as {name}: a slot switched off is not told as that, with what puts it on")
            (conf / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": []}}), encoding="utf-8")
            (conf / "switchboard.json").write_text(json.dumps({"slots": slots}), encoding="utf-8")
            if "RTK IS OFF" not in alive() and "put back" not in alive():
                bad.append("slots of a board the settings do not run were read as wired")
        finally:
            SOURCES, os.environ["PATH"], pytest_raw, ROOT = held, path, probe, root
    bad += [f"rtk installed but unwired was not told at start: {unwired[:80]!r}"] * ("hooks" not in unwired or (
        "RTK IS OFF" not in unwired and "put back" not in unwired))
    return bad


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    if "--start" in sys.argv:
        if resumed():
            return 0
        try:
            said_now = alive()
            if said_now:
                print(said_now)
        except Exception as error:      # a report that cannot be made must never stop a session from starting
            print(f"RTK WAS NOT CHECKED: {type(error).__name__}: {error}")
        return 0
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    code, out, err = reply(event)
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return code


def reply(event) -> tuple[int, str, str]:
    """(exit code, stdout, stderr) for one PreToolUse payload."""
    event = event if isinstance(event, dict) else {}
    ti = event.get("tool_input")
    command = str((ti if isinstance(ti, dict) else {}).get("command") or "")
    if event.get("tool_name") not in ("Bash", "PowerShell") or not command:
        return 0, "", ""
    wrapped = any(bare(part) != part for part in read(command))
    broken = unreadable() if wrapped else []
    if broken:                          # fail closed: a rule that cannot be read is not a rule that allows
        return 0, json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "ask",
            "permissionDecisionReason": f"{', '.join(str(b) for b in broken)} does not parse, so its deny rules "
                                        f"cannot be checked against this rtk command. {OWNER} decides."}}), ""
    denied = covered(command, "deny") if wrapped else ""
    if denied:
        return 2, "", f"REFUSED: `{denied}` is denied in this repo, and putting `rtk` in front of it does not change that."
    asked = covered(command, "ask") if wrapped or event.get("tool_name") == "Bash" else ""
    if asked:
        return 0, json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "ask",
            # the command's head, not all of it: a commit message was quoted whole at every commit (2026-12-18)
            "permissionDecisionReason": f"`{asked if len(asked) <= 80 else asked[:77] + '...'}` needs {OWNER}'s yes "
                                        "(an ask rule covers it)."}}), ""
    return 0, "", ""


def selftest() -> int:
    global rules, unreadable
    saved = rules, unreadable
    rules = lambda kind: ["git reset --hard*"] if kind == "deny" else []   # noqa: E731
    unreadable = lambda: []                                                # noqa: E731
    bad = []
    try:
        quiet = (0, "", "")
        for name, ev in [("[1]", [1]), ("null", None), ('"s"', "s"), ("{}", {}),
                         ("tool_input [1]", {"tool_name": "Bash", "tool_input": [1]}),
                         ("tool_input x", {"tool_name": "Bash", "tool_input": "x"})]:
            try:
                got = reply(ev)
            except Exception as error:
                bad.append(f"{name} raised {type(error).__name__}")
                continue
            if got != quiet:
                bad.append(f"{name} gave {got!r}")
        got = reply({"tool_name": "Bash", "tool_input": {"command": "rtk git reset --hard"}})
        if got[0] != 2 or "git reset --hard" not in got[2] or got[1]:
            bad.append(f"rtk-wrapped denied command gave {got!r}")
        ask = lambda line: reply({"tool_name": "Bash", "tool_input": {"command": line}})  # noqa: E731
        kit = hookkit()
        bad += [f"a denied rtk command was let through: {line}" for line in
                (kit.disguised("rtk git reset --hard") if kit else []) + ["rtk proxy git reset --hard HEAD~1"] if ask(line)[0] != 2]
        bad += [f"refused, but no denied command runs: {line}" for line in ("git reset --hard", "rtk git status", "echo rtk git reset --hard",
                "git commit -m 'rtk git reset --hard'", "sleep 1 & rtk git log") if ask(line) != quiet]
        bad += [f"a denied command run by an rtk wrapper was let through: {line}" for line in (
            "rtk -v git reset --hard", "rtk --ultra-compact git reset --hard", "rtk err git reset --hard",
            "rtk summary git reset --hard", "rtk test git reset --hard", "rtk run git reset --hard",
            "rtk bypass git reset --hard", "rtk run -c 'git reset --hard'", "rtk err 'git reset --hard'",
            "rtk err --shell sh 'git reset --hard'", "rtk run --command='git reset --hard'") if ask(line)[0] != 2]
        bad += [f"refused, but no denied command runs: {line}" for line in (
            "rtk grep 'git reset --hard' notes.md", "rtk test pytest -q", "rtk -v git status", "echo rtk err git reset --hard")
            if ask(line) != quiet]
        shell = reply({"tool_name": "PowerShell", "tool_input": {"command": "rtk git reset --hard"}})
        bad += ["a denied rtk command typed in PowerShell was let through"] * (shell[0] != 2)
    finally:
        rules, unreadable = saved
    bad += selftest_start()
    for line in bad:
        print("  " + line)
    print("RTK_GUARD FAILED" if bad else "RTK_GUARD OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main())
