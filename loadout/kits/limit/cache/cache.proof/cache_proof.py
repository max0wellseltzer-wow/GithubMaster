"""cache.proof: a sha per start chunk and the session's cache-read figure, so a cache miss points at a chunk.

    SessionStart hook:  python -S -B .claude/hooks/cache_proof.py --hook     silent; appends start rows
    Stop hook:          python -S -B .claude/hooks/cache_proof.py --hook     silent; appends the cache-read row
    python cache_proof.py --why          the chunks whose sha differs between the last two starts
    python cache_proof.py --selftest

Card 146, bred from cache.probe (measures the cache from the usage record) x prove-the-read. Rows of scratch/cache/proof.tsv,
tab separated: `start <time> <chunk> <sha256-12> <bytes>` for each start source (cache.blame's list, imported from it),
and `read <time> - <cache_read_input_tokens of the transcript's last usage line> -` at Stop. Prints nothing: 0 tokens at
start, two hook runs per session. Core only: a chunk is a whole start file; --why names the changed chunks of the last
two starts, it does not read the miss from the record. Measured: not measured.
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
    return kit.report("cache.proof", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif sys.argv[1:2] == ["--why"]:
        print("\n".join(why(Path.cwd())) or "no chunk differs between the last two starts")
    else:
        kit.run(reply)
