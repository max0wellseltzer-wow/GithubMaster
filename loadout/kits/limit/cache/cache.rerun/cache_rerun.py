"""cache.rerun: does each SessionStart hook print the same bytes twice running? Names the ones that do not.

    python cache_rerun.py            runs each allowed SessionStart hook twice, hashes stdout, prints the hooks that differ
    python cache_rerun.py --selftest

Card 148, bred from cache.freeze (compares two sessions) x twice.diff (run it twice, compare). Finds unstable start output in
seconds instead of across two sessions. Core only: front end over cache.clock, whose hooks(), allowed() and run_hook() it
imports; so only hooks on cache.clock's allow list are ever run (read-only commands and lines of .claude/cache-clock.allow),
the rest are listed as skipped. Read only; 0 tokens at start. Measured: not measured. Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cache.clock")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import cache_clock  # noqa: E402
import hookkit as kit  # noqa: E402


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def rerun(top: Path) -> tuple[list[str], list[str], list[str]]:
    """(unstable, stable, skipped) hook commands."""
    unstable, stable, skipped = [], [], []
    for cmd in cache_clock.hooks(top):
        if not cache_clock.allowed(cmd, top):
            skipped.append(cmd)
        elif sha(cache_clock.run_hook(cmd, top)) != sha(cache_clock.run_hook(cmd, top)):
            unstable.append(cmd)
        else:
            stable.append(cmd)
    return unstable, stable, skipped


def main(argv: list[str]) -> int:
    unstable, stable, skipped = rerun(Path.cwd())
    for cmd in unstable:
        print(f"differs between two runs: {cmd[:80]}")
    for cmd in skipped:
        print(f"skipped (not on the allow list): {cmd[:80]}")
    print(f"{len(unstable)} differ, {len(stable)} same, {len(skipped)} skipped")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir()
    moving, steady, writer = "date +%s%N", "echo steady text", f"echo x > {top}/side.txt"
    if os.name == "nt":                                    # no date +%s%N in cmd: a python one-liner, allowed by name
        moving = f'"{sys.executable}" -c "import time;print(time.time_ns())"'
        (top / ".claude" / "cache-clock.allow").write_text(sys.executable + "\n", encoding="utf-8")
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
        {"hooks": [{"type": "command", "command": c} for c in (moving, steady, writer)]}]}}))
    unstable, stable, skipped = rerun(top)
    bad = ["moving not found"] * (unstable != [moving])
    bad += ["steady not stable"] * (stable != [steady])
    bad += ["writer not skipped"] * (skipped != [writer] or (top / "side.txt").exists())
    return kit.report("cache.rerun", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
