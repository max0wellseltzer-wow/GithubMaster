"""Run: python -m pytest -q .claude/skills/writer-pen/test_pen_history.py"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pen_history as P


def e(kind, minute, **body):
    return {"kind": kind, "time_utc": f"2026-10-13T10:{minute:02d}:00+00:00", "body": body}


CHAIN = [
    e("CLAIM", 0, label="a: land x"), e("RELEASE", 4),
    e("CLAIM", 10, label="b: wave 3"),
    e("OVERRIDE", 30, action="release", overrides="b: wave 3", by="c: pid dead"),     # the 04:37Z shape
    e("CLAIM", 35, label="c: land y"), e("RELEASE", 37),
    e("CLAIM", 40, label="d: long one"),
]
NOW = datetime.fromisoformat("2026-10-13T11:40:00+00:00")


def test_pairs_claims_with_their_ends():
    hs = P.holds(CHAIN)
    assert [(h.label, h.forced_end, h.end is None) for h in hs] == [
        ("a: land x", False, False), ("b: wave 3", True, False), ("c: land y", False, False), ("d: long one", False, True)]
    assert hs[0].length(NOW).total_seconds() == 240


def test_forced_claim_ends_previous_hold_by_force():
    hs = P.holds([e("CLAIM", 0, label="x"), e("OVERRIDE", 5, label="y")])
    assert hs[0].forced_end and hs[1].label == "y" and hs[1].end is None


def test_report_names_holder_long_hold_and_forced_release():
    out = "\n".join(P.report(P.holds(CHAIN), NOW, 3))
    assert "HELD   by 'd: long one' for 1 h 00 min" in out
    assert "LONG" in out and "do not force" in out          # 60 min vs median 4 min
    assert "FORCED 1 release(s) by override: 'b: wave 3'" in out


def test_free_pen_and_torn_tail(tmp_path):
    chain = tmp_path / "shared" / "writer.chain.jsonl"
    chain.parent.mkdir()
    chain.write_text("\n".join(json.dumps(x) for x in CHAIN[:2]) + '\n{"kind": "CLA', encoding="utf-8")
    assert P.main(["--repo", str(tmp_path), "--now", "2026-10-13T10:10:00+00:00"]) == 0
    assert P.report(P.holds(P.read_entries(chain)), NOW, 5)[0].startswith("FREE   for 1 h 36 min")


def test_reads_only(tmp_path):
    chain = tmp_path / "shared" / "writer.chain.jsonl"
    chain.parent.mkdir()
    chain.write_text("\n".join(json.dumps(x) for x in CHAIN) + "\n", encoding="utf-8")
    before = (chain.read_bytes(), chain.stat().st_mtime_ns)
    P.main(["--repo", str(tmp_path), "--now", NOW.isoformat()])
    assert (chain.read_bytes(), chain.stat().st_mtime_ns) == before


def test_missing_chain_is_exit_2(tmp_path):
    assert P.main(["--repo", str(tmp_path)]) == 2
