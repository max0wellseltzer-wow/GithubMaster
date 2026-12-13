"""breath.ship: one command for the save-and-ship cycle (gate, commit named files, sync base, push, draft PR, one look at CI) that stops only where a person or a real fix is needed.

    python <GithubMaster>/loadout/kits/limit/breath/breath.ship/install.py <repo>
    python install.py --selftest

Why: the session cards (workshop/vaults/sessions/cards, 192 sessions, mined 2026-12-13) show the same routine done
by hand with a large model again and again: run the gate before saying done (71 cards), watch CI and PRs (50),
commit and push after a Stop-hook nag (42), re-run failed jobs (17), merge master in to unstick CI (16), settle
conflicts in generated files (22). ship.py does it in code; a small model (hookkit.ask) is asked only for a commit
message when none is given and for whether a red job is a flake. It never merges a PR and never force-pushes.
What it adds: .claude/bin/ship.py and .claude/bin/hookkit.py (its helper). No hook, no settings, no rule.
Then, from the repo: python .claude/bin/ship.py all -m "<message>" <files...>. Settings: .claude/ship.json
(gate command, generated files and the command that remakes each, commit trailers), see ship.py's docstring.
Cost every session: 0 at start (nothing is read until it is run); 0 to 2 small-model calls per run.
Measured: not measured against a session doing the same by hand (wave 2 of the systems map).
Safe to run again: a ship.py already there with other text is kept and said.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILES = ((HERE / "ship.py", "ship.py"), (G / "kits" / "hookkit.py", "hookkit.py"))


def install(repo: Path) -> list:
    dest = Path(repo).resolve() / ".claude" / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    said = []
    for source, name in FILES:
        target = dest / name
        if name == "ship.py" and target.is_file() and target.read_text(encoding="utf-8") != source.read_text(encoding="utf-8"):
            said.append(f"kept       {target} (it differs from this piece's; not overwritten)")
            continue
        shutil.copyfile(source, target)
        said.append(f"command    {target}" if name == "ship.py" else f"helper     {target}")
    return said


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        bad += ["first install did not copy ship.py"] * (not install(repo)[0].startswith("command"))
        bad += ["second install was not the same"] * (not install(repo)[0].startswith("command"))
        bad += ["hookkit.py was not copied beside it"] * (not (repo / ".claude" / "bin" / "hookkit.py").is_file())
        (repo / ".claude" / "bin" / "ship.py").write_text("mine", encoding="utf-8")
        bad += ["an edited ship.py was overwritten"] * (not install(repo)[0].startswith("kept"))
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    sys.path.insert(0, str(HERE))
    import ship
    bad += ["ship.py's own selftest failed"] * bool(ship.selftest())
    for item in bad:
        print("  " + item)
    print("BREATH SHIP FAILED" if bad else "BREATH SHIP OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in install(settings_merge.repo_arg(sys.argv[1:], __doc__)):
        print(line)
