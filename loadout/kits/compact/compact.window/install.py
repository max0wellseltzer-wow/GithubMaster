"""Stop a long conversation from being sent whole again: compact it at 200,000 tokens, and while it sits idle.

    python <GithubMaster>/loadout/kits/compact/compact.window/install.py <repo>
    python install.py --selftest

Every request reads the whole conversation back, and a conversation left for an hour has lost its prompt cache, so
the next message writes all of it again at the 1-hour write price. Measured 2026-11-23 over every transcript on
Max's PC (2026-10-04 to 2026-11-23; a token weighed by its list-price multiplier): 294 returns
after an hour or more wrote 91,760,705 tokens again, 10.4% of all cost and 25.5% of the last 14 days. His user
settings had `autoCompactEnabled` and `idleCompaction` off. This piece turns both on for the repo and sets:
  autoCompactWindow 200000                     compact when the conversation reaches it
  CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS 100000   the smallest conversation idle compaction will shrink (the floor)
Why 200,000 and not lower: the 207 real compactions that fired under 200,000 (median 118,033 tokens before, 74,114
after) came 21.5 requests apart, each one a summary and a rewrite. Replayed on the same main sessions with a
compaction priced as a cached read, about 23,400 output tokens and a 72,200-token rewrite, a window of 100,000 saves
13.3% of all cost, 150,000 29.9%, 200,000 31.0%, 300,000 27.6%; 200,000 with the idle cut 32.4%. Simulated, not
seen live, and what a summary loses is not priced. A value the repo already set is kept. Safe to run again.
"""

import json
import sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

KEYS = {"autoCompactEnabled": True, "idleCompaction": True, "autoCompactWindow": 200000}
FLOOR = {"CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS": "100000"}


def install(repo: Path) -> dict:
    repo = Path(repo).resolve()
    settings_merge.env(repo, FLOOR)
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    settings.update({key: value for key, value in KEYS.items() if key not in settings})
    settings_merge.save(target, settings)
    return settings


def selftest() -> int:
    import tempfile
    bad, fresh, own = [], Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    install(fresh)
    got = install(fresh)
    bad += [f"{key} is not {value}" for key, value in KEYS.items() if got.get(key) != value]
    bad += ["the idle floor is missing"] * (got.get("env", {}).get("CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS") != "100000")
    (own / ".claude").mkdir()
    (own / ".claude" / "settings.json").write_text(json.dumps({"autoCompactWindow": 400000}), encoding="utf-8")
    bad += ["a window the repo set itself was overwritten"] * (install(own).get("autoCompactWindow") != 400000)
    for item in bad:
        print("  " + item)
    print("COMPACT WINDOW FAILED" if bad else "COMPACT WINDOW OK (window 200000, idle floor 100000)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("compact.window installed")
