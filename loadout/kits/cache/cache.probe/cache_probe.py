"""How much of a session's start was read from a cache an earlier session wrote? Request 1 of each transcript.

    python cache_probe.py <transcript or folder> ...    one line a session, oldest first, then the share over all
    python cache_probe.py --rows <usage.txt>            the bench's rows that name a transcript still on disk: request
                                                        1 of each, the share by arm, and whether the transcript's input
                                                        side (read, written, fresh) equals the row's (exit 1 if not)

Request 1 is the first request of a transcript, a helper's too (a helper's transcript is a session of its own).
Its share is what it read from cache over all it sent (read, written and fresh input). A share near 1 means an
earlier session, in any folder, had written the same start within the cache's life; 0 means this one
paid to write it all. The sums use bill.py (budget.bill), so the probe and the bill cannot disagree on a transcript.
Output is not compared: a bench transcript is `stream-json`, whose assistant events carry the output count of a
message's start, not its end.
Standard library only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent / "budget" / "budget.bill")]   # installed: beside it. Here: its piece
import bill  # noqa: E402

PARTS = ("cache_read_input_tokens", "cache_creation_input_tokens", "input_tokens")


def opening(path: Path) -> tuple[str, dict] | None:
    """(when, the three counts) of the transcript's first request, or None when it holds none."""
    with Path(path).open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            if '"usage"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            used = (event.get("message") or {}).get("usage")
            if event.get("type") == "assistant" and used:
                return str(event.get("timestamp") or ""), {part: int(used.get(part) or 0) for part in PARTS}
    return None


def share(counts: dict) -> float:
    return counts[PARTS[0]] / max(1, sum(counts.values()))


def probe(paths: list[Path]) -> list[str]:
    found = sorted((got[0], path, got[1]) for path in paths if (got := opening(path)))
    lines = [f"{when[:19] or '?':19} {share(c):6.1%} read  {c[PARTS[0]]:>9,} read {c[PARTS[1]]:>9,} written  {path}"
             for when, path, c in found]
    read, sent = sum(c[PARTS[0]] for *_, c in found), sum(sum(c.values()) for *_, c in found)
    lines.append(f"{len(found)} starts: {read:,} of {sent:,} tokens read from cache ({read / max(1, sent):.1%})")
    return lines


def rows(usage: Path) -> tuple[list[str], int]:
    """Request 1 of every row whose transcript is on disk, by arm; and each row's counts against its transcript's."""
    lines, arms, differ = [], {}, 0
    for text in Path(usage).read_text(encoding="utf-8").splitlines():
        row = json.loads(text)
        path = Path(str(row.get("transcript") or ""))
        got = opening(path) if path.is_file() else None
        if not got:
            continue
        arms.setdefault(row.get("arm"), []).append(share(got[1]))
        kept = bill.read(path)
        total = {kind: sum(turn[kind] for turn in [*kept["turns"], kept["helpers"]]) for kind in bill.KINDS}
        mine = {"cache_read": total["read"], "cache_write": total["write_1h"] + total["write_5m"], "in": total["input"]}
        off = {name: (mine[name], row.get(name)) for name in mine if mine[name] != row.get(name)}
        differ += bool(off)
        lines.append(f"{row.get('arm')} {row.get('q')}: request 1 {share(got[1]):.1%} read; "
                     + (f"DIFFERS from the row (transcript, row): {off}" if off else "its input side equals the row's"))
    lines += [f"arm {arm}: {len(s)} rows, request 1 read {sum(s) / len(s):.1%} on average" for arm, s in arms.items()]
    return lines or ["no row names a transcript that is on disk"], differ


if __name__ == "__main__":
    if sys.argv[1:2] == ["--rows"] and len(sys.argv) == 3:
        out, bad = rows(Path(sys.argv[2]))
        print("\n".join(out))
        sys.exit(1 if bad else 0)
    given = [Path(arg) for arg in sys.argv[1:]]
    if not given:
        sys.exit(__doc__)
    print("\n".join(probe([p for arg in given for p in (sorted(arg.rglob("*.jsonl")) if arg.is_dir() else [arg])])))
