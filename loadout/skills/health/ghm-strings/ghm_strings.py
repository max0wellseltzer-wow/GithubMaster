"""ghm_strings.py: the seven code strings of IDEAS.md #65-#71, each runnable from any workspace, standard library only.
Cost: not measured. Reads only, except `deadend` (appends one line through .claude/hooks/rejected.py) and
`compile --save` (saves a button through ghm).

    python -B ghm_strings.py hookbytes [REPO]     #65 bytes each .claude/hooks/*.py prints when fed {}, largest first
    python -B ghm_strings.py unbenched            #66 pieces in PIECES.md with no bench case
    python -B ghm_strings.py events [REPO]        #67 hook commands per event: settings, switchboard slots, start list
    python -B ghm_strings.py decknever [DAYS]     #68 Deck features never used (deck lace uptake), as a to-do list
    python -B ghm_strings.py doctorall            #69 ghm doctor on every tracked workspace (ghm, or python -B loadout/ghmGHM.py)
    python -B ghm_strings.py morning [--save]     #70 compile the daily-loop button
    python -B ghm_strings.py deadend IDEA WHY     #71 record a dead end with rejected.py
    python -B ghm_strings.py --selftest
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

GM = Path(__file__).resolve().parents[4]
MORNING = "morning: check health, then what did I spend, then show the last sessions"


def ghm() -> list[str]:
    """`ghm` when on PATH, else this clone's door (cloud sessions have no `ghm`)."""
    return [shutil.which("ghm")] if shutil.which("ghm") else [sys.executable, "-B", str(GM / "loadout" / "ghmGHM.py")]


def hookbytes(repo: Path) -> list[str]:
    rows = []
    for h in sorted((repo / ".claude" / "hooks").glob("*.py")):
        try:
            out = subprocess.run([sys.executable, str(h)], input="{}", capture_output=True, text=True, timeout=30,
                                 cwd=repo).stdout
        except subprocess.TimeoutExpired:
            out = ""
        rows.append((len(out.encode()), h.relative_to(repo).as_posix()))
    return [f"{n:6d} {p}" for n, p in sorted(rows, reverse=True)[:10]]


def unbenched(pieces_md: Path) -> int:
    return sum("not benched yet" in line for line in pieces_md.read_text(encoding="utf-8").splitlines())


def events(settings: Path) -> list[str]:
    hooks = json.loads(settings.read_text(encoding="utf-8")).get("hooks", {})
    counts = {ev: sum(len(g.get("hooks", [])) for g in groups) for ev, groups in hooks.items()}
    kits = next((p / "kits" for p in Path(__file__).resolve().parents if p.name == "loadout"), None)
    if kits and settings.name == "settings.json" and settings.resolve().parent.name == ".claude":
        # hooks that run, not lines in the file: slots and startpack.txt lines counted, the line that runs them not
        sys.path[:0] = [p for p in [str(kits)] if p not in sys.path]
        import hookkit
        rows = [r for r in hookkit.hooks_in_force(settings.resolve().parent.parent)
                if not r["runner"] and r["source"] != "settings.local.json"]
        counts = {ev: sum(r["event"] == ev for r in rows) for ev in dict.fromkeys(r["event"] for r in rows)}
    return [f"{n} {ev}" for ev, n in sorted(counts.items(), key=lambda kv: -kv[1])]


def decknever(days: str) -> list[str]:
    if not shutil.which("deck"):
        return ["deck: not on PATH"]
    out = subprocess.run(["deck", "lace", "uptake", "--days", days], capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line.startswith("never used")]


def tracked() -> list[str]:
    out = subprocess.run(ghm() + ["list"], capture_output=True, text=True).stdout
    return [line.split()[1] for line in out.splitlines() if line.startswith("ok") and len(line.split()) > 1]


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude" / "hooks").mkdir(parents=True)
        (repo / ".claude" / "hooks" / "loud.py").write_text("print('x' * 99)")
        (repo / ".claude" / "hooks" / "quiet.py").write_text("")
        rows = hookbytes(repo)
        assert rows[0].split() == ["100", ".claude/hooks/loud.py"] and rows[1].split()[0] == "0", rows
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
            "Stop": [{"hooks": [{"command": "a"}]}], "SessionStart": [{"hooks": [{"command": "b"}, {"command": "c"}]}]}}))
        assert events(repo / ".claude" / "settings.json") == ["2 SessionStart", "1 Stop"]
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
            "Stop": [{"hooks": [{"command": "python switchboard.py run Stop"}]}], "SessionStart": [{"hooks": [{"command": "b"}]}]}}))
        (repo / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"event": "Stop", "command": c, "matcher": "", "mode": m} for c, m in (("x", "on"), ("y", "quiet"), ("z", "off"))]}))
        assert events(repo / ".claude" / "settings.json") == ["2 Stop", "1 SessionStart"], "a switchboard's live slots are counted"
        (repo / ".claude" / "switchboard.json").unlink()
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"command": "a"}]}], "SessionStart": [
            {"hooks": [{"command": "python switchboard.py run SessionStart"}, {"command": "python cache_startpack.py --hook"}]}]}}))
        (repo / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"event": "SessionStart", "command": "b"}, {"event": "SessionStart", "command": "c", "mode": "off"}]}))
        (repo / ".claude" / "startpack.txt").write_text("# list\nfirst d\ne\n")
        assert events(repo / ".claude" / "settings.json") == ["3 SessionStart", "1 Stop"], "slots and start-list lines are the hooks"
        (repo / "bare").mkdir()
        assert main(["events", str(repo / "bare")]) == 0, "a repo with no settings.json is told so, not a traceback"
        (repo / "P.md").write_text("| a | not benched yet |\n| b | |\n| c | not benched yet |\n")
        assert unbenched(repo / "P.md") == 2
    assert ghm()[-1].endswith(("ghm", "ghmGHM.py"))
    print("ghm_strings selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    repo = Path(rest[0]) if rest and not rest[0].startswith("-") else Path.cwd()
    if cmd == "--selftest":
        return selftest()
    if cmd == "hookbytes":
        print("\n".join(hookbytes(repo)) or "no .claude/hooks/*.py here")
    elif cmd == "unbenched":
        sys.path[:0] = [p for p in [str(GM / "workshop" / "bench")] if p not in sys.path]
        import mapGHM      # PIECES.md is generated, not committed: written first when missing
        mapGHM.text(GM)
        print(unbenched(mapGHM.path(GM)))
    elif cmd == "events":
        settings = repo / ".claude" / "settings.json"
        print("\n".join(events(settings)) or "no hooks in .claude/settings.json" if settings.is_file() else "no .claude/settings.json here")
    elif cmd == "decknever":
        print("\n".join(decknever(rest[0] if rest else "30")) or "nothing never used")
    elif cmd == "doctorall":
        repos = tracked()
        if not repos:
            print("no tracked workspace: ghm list is empty (ghm track <repo>)")
            return 0
        return subprocess.run(ghm() + ["doctor"] + repos).returncode
    elif cmd == "morning":
        return subprocess.run(ghm() + ["compile", MORNING] + (["--save"] if "--save" in rest else [])).returncode
    elif cmd == "deadend":
        if len(rest) != 2:
            print("deadend needs IDEA WHY")
            return 2
        hook = Path.cwd() / ".claude" / "hooks" / "rejected.py"
        hook = hook if hook.is_file() else GM / ".claude" / "hooks" / "rejected.py"
        return subprocess.run([sys.executable, str(hook), "add", *rest]).returncode
    else:
        print(f"unknown: {cmd}\n{__doc__}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
