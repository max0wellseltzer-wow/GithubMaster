"""Is Haiku worth its price as the tie-breaker? Every tie of replay.py's `held` half, put to Haiku once, graded by code.

    python -B ties.py            counts the ties and their price; asks nobody
    python -B ties.py --pay N    asks Haiku about N of them (real calls on this account: the owner's yes first)

Worth it when it names a right file in more ties than the free rule (the session's own next search) and stays quiet on ordinary requests.
"""
import random
import sys
import tempfile
from pathlib import Path

import replay

maps = replay.maps


def ties():
    out = []
    with tempfile.TemporaryDirectory() as folder:
        maps.store = lambda top: Path(folder) / "maps.db"
        maps.HISTORY = ["--until=2026-12-18"]
        maps.make(replay.ROOT)
        db = maps.connect(maps.store(replay.ROOT))
        db.execute("DELETE FROM words WHERE src IN (SELECT id FROM files WHERE path LIKE '%ASKED.md')")
        for kind, asked in (("commit", replay.commits("2026-12-18")), ("ordinary", replay.ordinary())):
            for words, files in asked:
                if replay.half(words) == "held":
                    session = replay.Session()
                    said = maps.on_task(db, replay.ROOT, session, {"prompt": words})
                    rows = maps.ranked(db, maps.PASTED.sub(" ", words)[:1500], 6)
                    if session.held["tie"] and not said:
                        out.append((kind, words, files, [f"{row[3]}: {row[4]}" for row in rows[:4] if row[4] and row[0] >= 0.7 * rows[0][0]]))
        db.close()
    return [tie for tie in out if tie[3]]


def main(argv: list) -> None:
    found = ties()
    commits = [tie for tie in found if tie[0] == "commit"]
    held = sum(any(o.split(":")[0] in files for o in options) for _, _, files, options in commits)
    size = sum(len(maps.tie(words, options)) + len(maps.JUDGE) for _, words, _, options in found) / max(1, len(found)) / 4
    print(f"{len(commits)} ties on later commits (a right file is among the choices in {held}), {len(found) - len(commits)} on ordinary requests; "
          f"about {size:.0f} tokens each before Claude Code's own part, one number back")
    if argv[:1] != ["--pay"]:
        return
    sys.path.insert(0, str(replay.ROOT / "loadout/kits/guide/chorus/chorus.five"))
    import chorus_five as chorus
    random.Random(1).shuffle(found)
    right = wrong = quiet = 0
    for kind, words, files, options in found[:int(argv[1])]:
        pick = maps.picked(chorus.call("maps", maps.tie(words, options), maps.JUDGE), options)
        quiet += not pick
        right += bool(pick) and pick.split(":")[0] in files
        wrong += bool(pick) and pick.split(":")[0] not in files
    print(f"Haiku: right {right}, wrong {wrong}, none {quiet}. What it cost: ghm haiku")


if __name__ == "__main__":
    main(sys.argv[1:])
