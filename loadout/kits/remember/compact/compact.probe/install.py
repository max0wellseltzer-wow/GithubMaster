"""Measure what a session cannot recall after a summary: codes planted in real files, read early, asked after.

    python <GithubMaster>/loadout/kits/remember/compact/compact.probe/install.py <repo>
    python install.py --selftest
    python .claude/hooks/recall_probe.py --from <repo> --out <new folder> --arm control=none --arm bare=compact \\
        --arm base=compact+<GithubMaster>/loadout/kits/remember/compact/compact.base/install.py [--files 20] [--may-read]

Copies recall_probe.py to <repo>/.claude/hooks/; no hook is wired. One reading session, then each arm forks it:
compacts it with the arm's pieces in force, or clears it, or leaves it (the control), and asks for every code
(recall_probe.py's docstring). The arms differ only in what came after the reading, so a difference is the arm's.
Why: Max: "measured by what a session can and can not recall post summary". Every compaction piece (compact.base,
compact.indra, compact.window, compact.seal) is judged by this number.
Cost every session: nothing; it runs only when asked. A run costs its calls: 2026-11-24, haiku, 20 files, about
$0.014 to read and $0.03 to $0.06 an arm.
Quality floor: none, it is the measure. Kill test: scores do not differ between any two settings.
Seen on real data, 2026-11-24, haiku, 20 files of this repo drawn by seed 79 (66,877 to 67,347 tokens when
compacted), one run an arm: the control 20 of 20; /compact 5 of 20 in each of two readings, and where the probe
named them they were the last 5 read (16 to 20); with compact.base 5 of 20 in both (the same 16 to 20); with
compact.indra (branch sleepy-volta, one reading) 7 of 20; a /clear with packet.handbrief installed 0 of 20, but
that arm was given packet.state's packet, not the handbrief (see below). Measured with the handbrief itself
2026-12-31, haiku, 20 files, seeds 79 to 81: control 20 of 20 in all three; /clear with packet.state and /clear
with packet.handbrief both 0 of 20 in all three, every miss said "unknown" (a packet brings back no code read).
In the 2026-11-24 readings every miss was said "unknown", none was a wrong code. So the scores differ between
settings: the kill test did not fire. Not seen: whether compact.base and compact.indra differ beyond one run's
noise (5 against 7, n = 1), and any model but haiku. A first build asked the control on the reading session itself,
which then held the codes for every arm after it; the control now asks a fork. Safe to run again.
Fixed after a check, 2026-11-24: ended() ran the arm's Stop hooks without the settings' env block, so a piece set
by env (packet.handbrief's GHM_PACKET=brief, compact.seal's GHM_SEAL_AT, budget.cap) ran as if not set: the
handbrief arms of probe2 to probe4 got '# State packet' at the start. Now the env is applied (packet.state with
packet.handbrief, ended() writes '# Handbrief'). Those runs were not made again (no paid calls here). The selftest
now runs the three arms with a fake claude (forks, resumes, the hook's env) and refuses a repo with too few files
to draw from instead of crashing.
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402,F401  (every installer resolves the one library; this piece wires no setting)


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "recall_probe.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "recall_probe.py", dest)
    return dest


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    dest = install(repo)
    install(repo)
    bad += ["the probe was not copied"] * (dest.read_bytes() != (HERE / "recall_probe.py").read_bytes())
    bad += ["a setting was written: the probe wires nothing"] * (repo / ".claude" / "settings.json").exists()
    bad += ["the probe's own test fails"] * subprocess.run(
        [sys.executable, "-B", str(HERE / "recall_probe.py"), "--selftest"], capture_output=True).returncode
    for item in bad:
        print("  " + item)
    print("COMPACT PROBE INSTALL FAILED" if bad else "COMPACT PROBE INSTALL OK (copied, nothing wired)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("compact.probe installed")
