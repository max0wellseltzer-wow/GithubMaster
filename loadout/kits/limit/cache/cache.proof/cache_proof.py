"""cache.proof: a sha per start chunk and the session's cache-read figure, so a cache miss points at a chunk.

    SessionStart hook:  python -S -B .claude/hooks/cache_proof.py --hook     silent; appends start rows
    Stop hook:          python -S -B .claude/hooks/cache_proof.py --hook     silent; appends the cache-read row
    python cache_proof.py --why          the chunks whose sha differs between the last two starts
    python cache_proof.py --knee [proof.tsv]   the start size past which the cache read falls under half its best (30+ sessions)
    python cache_proof.py --selftest

Card 146, bred from cache.probe (measures the cache from the usage record) x prove-the-read. Rows of scratch/cache/proof.tsv,
tab separated: `start <time> <chunk> <sha256-12> <bytes>` for each start source (cache.blame's list, imported from it),
and `read <time> - <cache_read_input_tokens of the transcript's last usage line> -` at Stop. Prints nothing: 0 tokens at
start, two hook runs per session. Core only: a chunk is a whole start file; --why names the changed chunks of the last
two starts, it does not read the miss from the record. Measured: not measured.
Carries the knee (start size where the cache read falls under half its best, on 30+ logged sessions) from cache.knee (folded 2026-12-18).
Standard library only.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cache.blame")]
import cache_blame  # noqa: E402
import hookkit as kit  # noqa: E402

TSV = cache_blame.OUT / "proof.tsv"


def cache_read(transcript: str) -> int | None:
    """cache_read_input_tokens of the last usage line in a transcript, None when there is none."""
    got = None
    try:
        for line in Path(transcript).read_text(encoding="utf-8", errors="replace").splitlines():
            if "cache_read_input_tokens" in line:
                try:
                    use = (json.loads(line).get("message") or {}).get("usage") or {}
                except (ValueError, AttributeError):
                    continue
                got = use.get("cache_read_input_tokens", got)
    except OSError:
        return None
    return got


def reply(ev: dict) -> None:
    name, top = ev.get("hook_event_name"), kit.root(ev)
    now, rows = datetime.datetime.now().isoformat(timespec="seconds"), []
    if name == "SessionStart":
        for rel in cache_blame.sources(top):
            data = (top / rel).read_bytes()
            rows.append(f"start\t{now}\t{rel}\t{hashlib.sha256(data).hexdigest()[:12]}\t{len(data)}")
    elif name == "Stop" and (got := cache_read(str(ev.get("transcript_path") or ""))) is not None:
        rows.append(f"read\t{now}\t-\t{got}\t-")
    if rows:
        (top / TSV).parent.mkdir(parents=True, exist_ok=True)
        with (top / TSV).open("a", encoding="utf-8") as out:
            out.write("\n".join(rows) + "\n")
    return None


def why(top: Path) -> list[str]:
    """Chunks whose sha differs between the last two starts in proof.tsv (a chunk new or gone counts)."""
    try:
        rows = [r.split("\t") for r in (Path(top) / TSV).read_text(encoding="utf-8").splitlines()]
    except OSError:
        return []
    stamps = [r[1] for r in rows if r[0] == "start"]
    order = list(dict.fromkeys(stamps))
    if len(order) < 2:
        return []
    old, new = ({r[2]: r[3] for r in rows if r[0] == "start" and r[1] == s} for s in order[-2:])
    return sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))


MIN, BINS = 30, 5


def sessions(text: str) -> list:
    """(start bytes summed since the previous read row, cache read) per session of a proof.tsv text."""
    pairs, bytes_since = [], 0
    for row in (line.split("\t") for line in text.splitlines()):
        kind = row[0]
        if kind == "start" and len(row) >= 5 and row[4].isdigit():
            bytes_since += int(row[4])
        elif kind == "read" and len(row) >= 4 and row[3].isdigit():
            pairs.append((bytes_since, int(row[3])))
            bytes_since = 0
    return pairs


def knee(pairs: list):
    """The start size (bytes) of the first of five bins whose median cache read is under half the best bin's; None under 30 sessions."""
    import statistics
    if len(pairs) < MIN:
        return None
    pairs = sorted(pairs)
    size = len(pairs) // BINS
    bins = [pairs[i * size:(i + 1) * size] if i < BINS - 1 else pairs[i * size:] for i in range(BINS)]
    stats = [(statistics.median(s for s, _ in b), statistics.median(r for _, r in b)) for b in bins]
    best = max(r for _, r in stats)
    for size_bytes, reads in stats:
        if best and reads < best / 2:
            return int(size_bytes)
    return None


def knee_report(path: Path) -> str:
    """The knee line for a proof.tsv, '' when the log is missing."""
    try:
        pairs = sessions(Path(path).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return ""
    if len(pairs) < MIN:
        return f"{len(pairs)} logged sessions, under {MIN}: no knee"
    whole, half = knee(pairs), len(pairs) // 2
    first, second = knee(pairs[:half]), knee(pairs[half:])
    line = f"knee {whole} bytes over {len(pairs)} sessions (halves: {first}, {second})"
    if whole and first and second and abs(first - second) > 0.30 * whole:
        line += "; the knee moves over 30 percent between halves: not trusted"
    return line


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    (top / "CLAUDE.md").write_text("one\n")
    (top / ".claude").mkdir()
    (top / ".claude" / "CLAUDE.md").write_text("two\n")
    bad = ["spoke"] * (reply(ev("SessionStart")) is not None or reply(ev("UserPromptSubmit")) is not None)
    bad += ["rows wrong"] * (len((top / TSV).read_text().splitlines()) != 2)
    bad += ["no-usage stop wrote"] * (reply(ev("Stop", transcript_path=str(top / "none.jsonl"))) is not None or len((top / TSV).read_text().splitlines()) != 2)
    bad += ["same start blamed"] * bool(why(top))
    tr = top / "t.jsonl"
    tr.write_text(json.dumps({"message": {"usage": {"cache_read_input_tokens": 1000}}}) + "\n"
                  + json.dumps({"message": {"usage": {"cache_read_input_tokens": 4321}}}) + "\n")
    reply(ev("Stop", transcript_path=str(tr)))
    bad += ["read figure wrong"] * ("\t4321\t" not in (top / TSV).read_text())
    import time
    time.sleep(1.1)
    (top / ".claude" / "CLAUDE.md").write_text("two changed\n")
    reply(ev("SessionStart"))
    bad += ["wrong chunk"] * (why(top) != [".claude/CLAUDE.md"])
    # --knee folded in from cache.knee (2026-12-18)
    rows = []
    for n in range(40):
        size = 1000 * (n + 1)
        rows += [f"start\tt{n}\tCLAUDE.md\tabc\t{size}", f"read\tt{n}\t-\t{90000 if size < 20000 else 5000}\t-"]
    pairs = sessions("\n".join(rows) + "\n")
    got = knee(pairs)
    bad += [f"{len(pairs)} sessions read, not 40"] * (len(pairs) != 40)
    bad += [f"knee {got} is not in the 20000 to 24000 band"] * (got is None or not 20000 <= got <= 24000)
    bad += ["under 30 sessions printed a knee"] * (knee(pairs[:29]) is not None)
    bad += ["a log with no reads printed a knee"] * (knee(sessions("start\tt\tc\tx\t5000\n") * 40) is not None)
    log = top / "knee.tsv"
    log.write_text("\n".join(rows) + "\n", encoding="utf-8")
    bad += ["--knee printed no knee for a 40-session log"] * ("knee 2" not in knee_report(log))
    bad += ["a missing log is not silent"] * (knee_report(top / "none.tsv") != "")
    return kit.report("cache.proof", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif sys.argv[1:2] == ["--knee"]:
        print(knee_report(Path(sys.argv[2]) if sys.argv[2:] else Path.cwd() / TSV))
    elif sys.argv[1:2] == ["--why"]:
        print("\n".join(why(Path.cwd())) or "no chunk differs between the last two starts")
    else:
        kit.run(reply)
