"""breath.preflight: one command run before work starts that says whether the task is already done (DONE, PARTLY or NEW), from master, PRs, session cards and UNDONE.md, with a small model judging only the matches.

    python <GithubMaster>/loadout/kits/limit/breath/breath.preflight/install.py <repo>
    python install.py --selftest

Why: 7+ of 192 session cards (workshop/vaults/sessions/cards, mined 2026-12-13) found their task already on master
(2026-11-29_iEnvLKeP: 2 of 8 "favorite tasks" were real); the fix queue of 2026-12-13 had to re-check every item by
hand. preflight.py searches in code (git log --grep on the base, the newest 200 PRs through gh, the cards' lines,
UNDONE.md, and with --files the already-done skill's file look) and keeps lines holding half the task's words.
No match: NEW with no model call. Matches: one hookkit.ask call (haiku) picks DONE, PARTLY or NEW with one line why.
What it adds: .claude/bin/preflight.py and .claude/bin/hookkit.py (its helper). No hook, no settings, no rule.
Then, from the repo: python .claude/bin/preflight.py "<task words>" [--files F ...].
Cost every session: 0 at start (nothing is read until it is run); 0 or 1 small-model call per run (~2,000 tokens).
Measured (systems ticket 04, 2026-12-15): 10 "Probably done" items of UNDONE.md, live: 7 agree with a hand check;
2 closed-unmerged PRs judged NEW where the task was moot; 1 item mislabelled by collect.py. No bench row yet.
Safe to run again: a preflight.py already there with other text is kept and said.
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

FILES = ((HERE / "preflight.py", "preflight.py"), (G / "kits" / "hookkit.py", "hookkit.py"))


def install(repo: Path) -> list:
    dest = Path(repo).resolve() / ".claude" / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    said = []
    for source, name in FILES:
        target = dest / name
        if name == "preflight.py" and target.is_file() and target.read_text(encoding="utf-8") != source.read_text(encoding="utf-8"):
            said.append(f"kept       {target} (it differs from this piece's; not overwritten)")
            continue
        shutil.copyfile(source, target)
        said.append(f"command    {target}" if name == "preflight.py" else f"helper     {target}")
    return said


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        bad += ["first install did not copy preflight.py"] * (not install(repo)[0].startswith("command"))
        bad += ["second install was not the same"] * (not install(repo)[0].startswith("command"))
        bad += ["hookkit.py was not copied beside it"] * (not (repo / ".claude" / "bin" / "hookkit.py").is_file())
        (repo / ".claude" / "bin" / "preflight.py").write_text("mine", encoding="utf-8")
        bad += ["an edited preflight.py was overwritten"] * (not install(repo)[0].startswith("kept"))
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    sys.path.insert(0, str(HERE))
    import preflight
    bad += ["preflight.py's own selftest failed"] * bool(preflight.selftest())
    for item in bad:
        print("  " + item)
    print("BREATH PREFLIGHT FAILED" if bad else "BREATH PREFLIGHT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in install(settings_merge.repo_arg(sys.argv[1:], __doc__)):
        print(line)
