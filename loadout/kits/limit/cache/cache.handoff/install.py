"""Have a session write its handoff before the prompt cache is lost, and at the size where it would be compacted.

    python <GithubMaster>/loadout/kits/limit/cache/cache.handoff/install.py <repo> [--handoffs <folder>]
    python install.py --selftest

Copies idle_handoff.py to .claude/hooks/ and adds it to Stop: once to run at once (the size check), and, only where
GHM_HANDOFF_WAKE=1 (the workspace's settings env or the installer's shell), once more as an async hook that may wake
the idle session (the 50-minute timer). Without it the timer exits at once (off since 2026-12-19), so it is not wired,
and an install takes out a timer an earlier install wired: one process started and ended at every stop for nothing. Its docstring says when it speaks, what it
asks for and what was measured. --handoffs names the folder the handoffs go to, such as a folder of an Obsidian
vault; without it the hook uses the repo's own handoff folder. It adds no tokens until it speaks; each stop starts
one small process that sleeps. Seen live 2026-11-24, both: the size check held a headless session's stop and the
note came back whole; and with the timer set to 2 minutes, an interactive session Max started was woken 2 minutes
2 seconds after it stopped and finished its note 74 seconds later (4,877 bytes, no section empty). The 50 minutes
themselves have not been waited out. The timer's own time limit is an hour (settings_merge.LONGER). Stacks on
anything; with packet.state the next session is given the handoff's path after /clear. Safe to run again.
Also copies card.py, run by hand: a session's card (cards/ format) or a handoff's Done/Left/Watch lines, facts by
code and one hookkit.ask call for the judged parts (systems ticket 03, 2026-12-14).
Measured (ticket 22 wave 9, idlebig: sonnet, a 65-minute pause at 110k-126k, 3 v 3, 12/12): handoff -30% against
going on in the same session. Under its floor (idle, ~25k) a forced handoff cost +74%. In lean-long and lean-short.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/idle_handoff.py"'
WAIT = 'idle_handoff.py" --wait'          # the timer's line, as settings_merge.LONGER names it


def shared_timer(repo: Path) -> bool:
    """Whether the timer sits in one Stop group with another hook, as installs before 2026-12-31 wired it."""
    import json
    try:
        stops = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8-sig"))["hooks"]["Stop"]
        return any(len(g["hooks"]) > 1 and any(WAIT in h.get("command", "") for h in g["hooks"]) for g in stops)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


HOME: Path | None = None          # the user's home folder, where ~/.claude/settings.json is; the selftest sets its own


def wake(repo: Path, home: Path | None = None) -> bool:
    """Whether the idle timer is on for this workspace: GHM_HANDOFF_WAKE=1 in the env of the first settings file
    that sets it, in the order Claude Code reads them (.claude/settings.local.json, .claude/settings.json, the
    user's ~/.claude/settings.json), else in this shell. Claude Code hands the hook the env of all three, so one
    read from settings.json alone took out a timer its owner had turned on in settings.local.json (2027-01-01);
    presetGHM.apply runs this installer with the preset's env in its shell, as it is written after the installers."""
    import json
    import os
    home = home or HOME or Path.home()
    for path in (repo / ".claude" / "settings.local.json", repo / ".claude" / "settings.json", home / ".claude" / "settings.json"):
        try:
            held = json.loads(path.read_text(encoding="utf-8-sig")).get("env", {})
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(held, dict) and "GHM_HANDOFF_WAKE" in held:
            return str(held["GHM_HANDOFF_WAKE"]) == "1"
    return os.environ.get("GHM_HANDOFF_WAKE", "") == "1"


def install(repo: Path, handoffs: str = "") -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "idle_handoff.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "idle_handoff.py", dest)
    shutil.copyfile(HERE / "card.py", dest.with_name("card.py"))   # by hand: a session's card or its handoff's three lines
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its shell-write reader
    timer = {"type": "command", "command": HOOK + " --wait", "async": True, "asyncRewake": True}   # an hour: settings_merge.LONGER
    on = wake(repo)
    if not on or shared_timer(repo):         # its own hook only: the size check, once in the same group, stays
        settings_merge.unhook_scripts(repo, WAIT)
        if not on and (repo / ".claude" / "switchboard.json").is_file():
            settings_merge.switchboard().unhook(repo, WAIT, None)
    # two groups, so each is found again by itself (settings_merge.script) whether the timer is wired or not
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}] + ([{"hooks": [timer]}] if on else [])})
    if handoffs:
        settings_merge.env(repo, {"GHM_HANDOFF_DIR": Path(handoffs).as_posix()}, replace=True)


def selftest() -> int:
    import json
    import tempfile

    kits = settings_merge.LOADOUT / "kits"
    expect = ['card.py', 'idle_handoff.py', 'hookkit.py']
    events = {'Stop': 'idle_handoff.py'}
    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as home:
        globals()["HOME"] = Path(home)           # the wake this PC's user settings hold is not the test's
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(x.name for x in hooks.iterdir()) == sorted(expect), sorted(x.name for x in hooks.iterdir())
        for name in expect:                      # each copy is the piece's own file, byte for byte
            src = (kits if name == "hookkit.py" else HERE if (HERE / name).is_file() else next(kits.rglob(name)).parent) / name
            assert (hooks / name).read_bytes() == src.read_bytes(), name
        settings = repo / ".claude" / "settings.json"
        if events:
            conf = json.loads(settings.read_text(encoding="utf-8"))["hooks"]
            assert set(conf) == set(events), set(conf)
            for event, script in events.items():
                cmds = [h["command"] for g in conf[event] for h in g["hooks"]]
                assert any(c.endswith("/.claude/hooks/" + script + '"') or script in c for c in cmds), (event, cmds)
        else:
            assert not settings.exists()         # this piece wires nothing
        before = sorted(x.relative_to(repo).as_posix() for x in repo.rglob("*"))
        text = settings.read_text(encoding="utf-8") if events else ""
        install(repo)                            # again: same files, same settings, no second hook
        assert sorted(x.relative_to(repo).as_posix() for x in repo.rglob("*")) == before
        assert (settings.read_text(encoding="utf-8") if events else "") == text
        timer_hook = lambda: {"type": "command", "command": HOOK + " --wait", "async": True, "asyncRewake": True}  # noqa: E731
        timers = lambda: [h for g in json.loads(settings.read_text(encoding="utf-8"))["hooks"]["Stop"]  # noqa: E731
                          for h in g["hooks"] if h["command"].endswith("--wait")]
        assert not timers(), "the idle timer was wired with GHM_HANDOFF_WAKE off"
        settings_merge.env(repo, {"GHM_HANDOFF_WAKE": "1"})
        install(repo)
        assert [t.get("timeout") for t in timers()] == [3600], timers()
        conf = json.loads(settings.read_text(encoding="utf-8"))
        conf["env"].pop("GHM_HANDOFF_WAKE")
        settings.write_text(json.dumps(conf), encoding="utf-8")
        install(repo)                            # the wake turned off: the timer goes, the size check stays, once
        stops = [h["command"] for g in json.loads(settings.read_text(encoding="utf-8"))["hooks"]["Stop"] for h in g["hooks"]]
        assert stops == [HOOK], stops
        settings.write_text(text, encoding="utf-8")
        both = {"hooks": [{"type": "command", "command": HOOK}, {**timer_hook(), "timeout": settings_merge.limit("Stop", timer_hook())}]}
        settings.write_text(json.dumps({"hooks": {"Stop": [both]}}), encoding="utf-8")
        install(repo)                            # an older install's one group, wake off: the timer goes, nothing doubles
        stops = [h["command"] for g in json.loads(settings.read_text(encoding="utf-8"))["hooks"]["Stop"] for h in g["hooks"]]
        assert stops == [HOOK], stops
        settings.write_text(json.dumps({"env": {"GHM_HANDOFF_WAKE": "1"}, "hooks": {"Stop": [both]}}), encoding="utf-8")
        install(repo)                            # wake on: still one size check and one timer
        stops = [h["command"] for g in json.loads(settings.read_text(encoding="utf-8"))["hooks"]["Stop"] for h in g["hooks"]]
        assert stops == [HOOK, HOOK + " --wait"], stops
        local = repo / ".claude" / "settings.local.json"
        local.write_text(json.dumps({"env": {"GHM_HANDOFF_WAKE": "1"}}), encoding="utf-8")
        install(repo)                            # on in settings.local.json only: the timer is wired and stays
        install(repo)
        assert [t.get("timeout") for t in timers()] == [3600], timers()
        local.unlink()
        (Path(home) / ".claude").mkdir()
        (Path(home) / ".claude" / "settings.json").write_text(json.dumps({"env": {"GHM_HANDOFF_WAKE": "1"}}), encoding="utf-8")
        install(repo)                            # on in the user's settings only: wired
        assert [t.get("timeout") for t in timers()] == [3600], timers()
        settings_merge.env(repo, {"GHM_HANDOFF_WAKE": "0"}, replace=True)
        install(repo)                            # off in the workspace: it wins over the user's, the timer goes
        assert not timers(), timers()
        (Path(home) / ".claude" / "settings.json").unlink()
        settings.write_text(text, encoding="utf-8")
        ghost = repo / "no-such-folder"
        try:
            install(ghost)
            raise AssertionError("a path that is no folder was not refused")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        assert not ghost.exists()
        assert sorted(x.relative_to(repo).as_posix() for x in repo.rglob("*")) == before
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: python -B install.py <repo> [--handoffs <folder>]   (or --selftest)\nnext: pass the workspace folder to install into.")
    where = args[args.index("--handoffs") + 1] if "--handoffs" in args else ""
    install(Path(args[0]), where)
    print("cache.handoff installed")
