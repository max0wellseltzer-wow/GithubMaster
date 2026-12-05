"""Stop a long conversation from being sent whole again: compact it near 300,000 tokens, and while it sits idle.

    python <GithubMaster>/loadout/kits/remember/compact/compact.window/install.py <repo>
    python install.py --selftest

Every request reads the whole conversation back, and a conversation left for an hour has lost its prompt cache, so
the next message writes all of it again at the 1-hour write price. Measured 2026-11-23 over every transcript on
Max's PC (2026-10-04 to 2026-11-23; a token weighed by its list-price multiplier): 294 returns
after an hour or more wrote 91,760,705 tokens again, 10.4% of all cost and 25.5% of the last 14 days. His user
settings had `autoCompactEnabled` and `idleCompaction` off. This piece turns both on for the repo and sets:
  autoCompactWindow 333000                     compaction fires 33,000 under it: (window - 20,000) - 13,000 = 300,000
                                               (Max, 2026-11-30: 333,000, for quality; the reasons below are for
                                               300,000, where it fires at 267,000)
  CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS 100000   the smallest conversation idle compaction will shrink (the floor)
Where it fires: with the window at 150,000, 203 real automatic compactions fired at a median of 118,064 tokens
(117,018 to 129,561 for the middle 80%), each 21.5 requests after the last. Why 300,000: the same main sessions
replayed with a compaction priced as measured on the real ones (a cached read; a summary of 5,358 tokens, median
of 265; 56.5% of the next prompt written again; 1.91 files read again). Firing at 250,000 or 275,000 is within 1.1
points of the best in every view tried: all sessions (33.0% and 32.5% of all cost saved), the last 14 days, opus-5-5
alone, fable-5-2 alone, files read again counted at nothing and at three times. Firing at 200,000 is up to 7.6
points worse (fable-5-2, whose cached reads cost half), 160,000 up to 10.9, 400,000 up to 4.5. That is a simulation.
Seen live 2026-11-23, one opus session with Max's user settings loaded and this piece in the folder: it compacted
once, at 271,080 tokens, and then listed 60 of 60 codes it had been told to keep, 39 of them from before the
compaction. Idle compaction is not seen: no headless run can show it. Read in the 2.1.331 binary (not seen): it needs
the 1-hour prompt cache and fires at minute 54 of it, it is skipped when the plan's usage limit is nearly used up,
and its default floor is 200,000 (this piece sets 100,000, the lowest it takes). A `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`
in the repo's own settings lowers the point to (window - 20,000) x that percent where that is lower (70 makes a
300,000 window (300,000 - 20,000) x 0.70 = 196,000, seen live). Claude Code ignores a window under 100,000 without a
word (its minimum; round 1 of the compaction exam, 2026-11-30, set 80,000 and no arm compacted). A value the repo
already set is kept. Safe to run again.
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

KEYS = {"autoCompactEnabled": True, "idleCompaction": True, "autoCompactWindow": 333000}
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
    print("COMPACT WINDOW FAILED" if bad else f"COMPACT WINDOW OK (window {KEYS['autoCompactWindow']}, idle floor {FLOOR['CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS']})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("compact.window installed")
