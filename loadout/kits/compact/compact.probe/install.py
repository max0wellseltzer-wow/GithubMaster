"""Measure what a session cannot recall after a summary: codes planted in real files, read early, asked after.

    python <GithubMaster>/loadout/kits/compact/compact.probe/install.py <repo>
    python install.py --selftest
    python .claude/hooks/recall_probe.py --from <repo> --out <new folder> --arm control=none --arm bare=compact \\
        --arm base=compact+<GithubMaster>/loadout/kits/compact/compact.base/install.py [--files 20] [--may-read]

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
compact.indra (branch sleepy-volta, one reading) 7 of 20; a /clear with packet.handbrief 0 of 20. Every miss was said "unknown", none was a wrong code. So the scores differ between
settings: the kill test did not fire. Not seen: whether compact.base and compact.indra differ beyond one run's
noise (5 against 7, n = 1), and any model but haiku. A first build asked the control on the reading session itself,
which then held the codes for every arm after it; the control now asks a fork. Safe to run again.
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402,F401  (every installer resolves the one library; this piece wires no setting)


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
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
