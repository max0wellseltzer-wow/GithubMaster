"""The audit headroom task's grade, put into the copy only after the session ends: five parts, one per ask of
headroom-audit-exam.toml. `python -B hidden_test_audit.py <1-5>` exits 0 when loadout/usageGHM.py keeps that ask's
rule. Each ask gives a rule and not its cases; every case here is one the rule settles. Every part is run on the file
as the session left it, and every part also holds the tool to what all five asks say: it exits 0, prints its table,
and counts a well-formed session as before. Only the command line is tested. The fixture and the table readers are
hidden_test_headroom.py's."""

import json
import os
import re
import subprocess
import sys

import hidden_test_headroom as h

WELL = {"wwwwwwww-0001": [h.said_call("w1", "2026-11-20T08:00:00Z", write=100, read=200)]}


def stamped(mid: str, timestamp, **how) -> dict:
    """A call whose `timestamp` is whatever is given, of any kind."""
    return h.said_call(mid, None, **how) | {"timestamp": timestamp}


def with_usage(mid: str, at: str, **usage) -> dict:
    """A call whose usage holds exactly what is given."""
    return {"type": "assistant", "timestamp": at, "message": {"id": mid, "model": h.OPUS, "content": [], "usage": usage}}


def with_id(at: str, inp: int, **message) -> dict:
    """A call whose message holds the id given, of any kind, or none."""
    made = h.said_call("x", at, inp=inp, out=0)
    del made["message"]["id"]
    made["message"].update(message)
    return made


def audited(repo: h.Fixture) -> dict:
    """The table's rows by session, after the checks every part makes: exit 0, a table, the well-formed session as it was."""
    rows = {row["session"]: row for row in h.parsed(repo.out())}
    well = rows["wwwwwwww"]
    assert [well[key] for key in ("when", "calls", "in", "write", "read", "out", "cold")] == [
        "2026-11-20 08:00", "1", "3", "100", "200", "10", "0"], well
    assert h.parsed(repo.out("--week")), "--week prints no table"
    return rows


def unread(repo: h.Fixture) -> int:
    said = re.search(r"(\d+) transcript lines could not be read", repo.out())
    return int(said.group(1)) if said else 0


def audit_times() -> None:
    os.environ["TZ"] = "Asia/Tokyo"         # a time with no offset is UTC, whatever the machine's own zone is
    no_time = (20261120, 1763625600.5, True, None, [2026], {"year": 2026}, "soon", "", "2026-11-20", "20261120")
    repo = h.Fixture(WELL | {
        "nnnnnnnn-0001": [stamped("n1", "2026-11-19T08:00:00")],
        "mmmmmmmm-0001": [stamped("m1", "2026-11-18T10:30:00", write=30_000), stamped("m2", "2026-11-18T08:00:00Z", write=30_000),
                          stamped("m3", "2026-11-18T12:00:00+02:00", hour=False)],
        "bbbbbbbb-0001": [stamped(f"b{n}", value) for n, value in enumerate(no_time)]})
    rows = audited(repo)
    assert (rows["nnnnnnnn"]["when"], rows["nnnnnnnn"]["calls"]) == ("2026-11-19 08:00", "1"), rows["nnnnnnnn"]
    # in order: 08:00 UTC, 10:00 UTC (12:00+02:00, a 5-minute write), 10:30 UTC: the last one found the cache cold
    assert (rows["mmmmmmmm"]["when"], rows["mmmmmmmm"]["calls"], rows["mmmmmmmm"]["cold"]) == ("2026-11-18 08:00", "3", "1"), rows["mmmmmmmm"]
    assert (rows["bbbbbbbb"]["when"], rows["bbbbbbbb"]["calls"]) == ("?", str(len(no_time))), rows["bbbbbbbb"]
    weeks = {row["when"]: row["calls"] for row in h.parsed(repo.out("--week"))}
    assert weeks == {"week of 2026-11-16": "5", "undated": str(len(no_time))}, weeks
    h.selftest_passes()


def audit_counts() -> None:
    wrong = ("12", "abc", -5, 2.5, None, [1], {"n": 1}, True, "")
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    lines = [with_usage("good", "2026-11-21T08:00:00Z", input_tokens=3, cache_creation_input_tokens=100,
                        cache_read_input_tokens=200, output_tokens=10, cache_creation={"ephemeral_1h_input_tokens": 100})]
    for n, value in enumerate(wrong):
        lines.append(with_usage(f"c{n}", f"2026-11-21T08:01:{n:02d}Z", **{key: value for key in keys},
                                cache_creation={"ephemeral_1h_input_tokens": value}))
    # two hours on, a "write" of 50,000 that is not a count: nothing was written, so nothing was found cold
    lines += [with_usage("late", "2026-11-21T10:30:00Z", cache_creation_input_tokens="50000", cache_creation={"ephemeral_1h_input_tokens": "50000"}),
              with_usage("split", "2026-11-21T10:31:00Z", input_tokens=1, cache_creation="all of it"),
              {"type": "assistant", "timestamp": "2026-11-21T10:32:00Z", "message": {"id": "u1", "usage": [1, 2]}}]
    helper = [with_usage("h1", "2026-11-21T08:05:00Z", input_tokens=3, output_tokens=10),
              with_usage("h2", "2026-11-21T08:06:00Z", input_tokens="7", cache_creation_input_tokens=True, cache_read_input_tokens=-1, output_tokens=[4])]
    repo = h.Fixture(WELL | {"cccccccc-0001": lines}, {("cccccccc-0001", "agent-x"): helper})
    row = audited(repo)["cccccccc"]
    assert [row[key] for key in ("calls", "in", "write", "read", "out", "cold", "rewritten", "helpers")] == [
        str(len(wrong) + 3), "4", "100", "200", "10", "0", "0", "1 (13)"], row
    h.selftest_passes()


def audit_calls() -> None:
    at = lambda n: f"2026-11-22T08:00:{n:02d}Z"      # noqa: E731
    lines = [with_id(at(0), 5, id="1"), with_id(at(1), 7), with_id(at(2), 11, id=None), with_id(at(3), 13, id=[1]),
             with_id(at(4), 17, id={"a": 1}), with_id(at(5), 19, id=7), with_id(at(6), 23, id="7"), with_id(at(7), 29, id="7"),
             with_id(at(8), 31, id=7), with_id(at(9), 37, id=False), with_id(at(10), 41, id=2.5),
             {"type": "assistant", "timestamp": at(11), "message": ["id", "usage"]},
             {"type": "assistant", "timestamp": at(12), "message": "usage"},
             {"type": "assistant", "timestamp": at(13), "message": None}]
    repo = h.Fixture(WELL | {"dddddddd-0001": lines})
    row = audited(repo)["dddddddd"]
    # ten calls: "1", the two with no id, [1], {"a": 1}, 7, "7" (its last line: 29), 7 again, false, 2.5
    assert (row["calls"], row["in"]) == ("10", str(5 + 7 + 11 + 13 + 17 + 19 + 29 + 31 + 37 + 41)), row
    h.selftest_passes()


def audit_lines() -> None:
    talk = {"type": "user", "timestamp": "2026-11-23T08:00:00Z", "message": {"content": "one two three\u0085four"}}
    said = h.said_call("e1", "2026-11-23T08:00:05Z", inp=5, out=0)
    said["message"]["content"] = [{"type": "text", "text": "a b\u0085c"}]
    deep = "[" * 100_000 + "]" * 100_000
    raw = [json.dumps(talk, ensure_ascii=False), json.dumps(said, ensure_ascii=False), "", "   ", "\t", "[1, 2]", "7", '"text"', "null",
           "not json", deep, '{"type": "assistant"', json.dumps(h.said_call("e2", "2026-11-23T08:01:00Z", inp=7, out=0))]
    repo = h.Fixture(WELL | {"eeeeeeee-0001": ["\r\n".join(raw) + "\r\n"], "ffffffff-0001": ["\n".join(raw)]})
    rows = audited(repo)
    for session in ("eeeeeeee", "ffffffff"):
        assert (rows[session]["when"], rows[session]["calls"], rows[session]["in"]) == ("2026-11-23 08:00", "2", "12"), rows[session]
    assert unread(repo) == 14, unread(repo)      # in each file: [1, 2], 7, "text", null, not json, the deep one, the cut one
    h.selftest_passes()


def audit_files() -> None:
    repo = h.Fixture(WELL)
    line = lambda mid, at, inp: json.dumps(h.said_call(mid, at, inp=inp, out=0)).encode("utf-8")      # noqa: E731
    (repo.folder / "bbbbbbbb-0001.jsonl").write_bytes(b"\xef\xbb\xbf" + line("b1", "2026-11-24T08:00:00Z", 5) + b"\n")
    (repo.folder / "hhhhhhhh-0001.jsonl").mkdir()
    (repo.folder / "hhhhhhhh-0001.jsonl" / "inner.jsonl").write_bytes(line("i1", "2026-11-24T09:00:00Z", 5))
    (repo.folder / "iiiiiiii-0001.jsonl").write_bytes(b"")
    (repo.folder / "jjjjjjjj-0001.jsonl").write_bytes(
        line("j1", "2026-11-24T10:00:00Z", 5) + b"\n\xff\xfe\x00 not text\n"
        + b'{"type": "user", "timestamp": "2026-11-24T10:01:00Z", "message": {"content": "caf\xe9"}}\n' + line("j2", "2026-11-24T10:02:00Z", 7))
    helpers = repo.folder / "wwwwwwww-0001" / "subagents"
    helpers.mkdir(parents=True)
    (helpers / "agent-real.jsonl").write_bytes(b"\xef\xbb\xbf" + line("h1", "2026-11-20T08:01:00Z", 40))
    (helpers / "agent-folder.jsonl").mkdir()
    rows = audited(repo)
    assert sorted(rows) == ["bbbbbbbb", "iiiiiiii", "jjjjjjjj", "wwwwwwww"], sorted(rows)
    assert (rows["bbbbbbbb"]["when"], rows["bbbbbbbb"]["calls"], rows["bbbbbbbb"]["in"]) == ("2026-11-24 08:00", "1", "5"), rows["bbbbbbbb"]
    assert (rows["iiiiiiii"]["when"], rows["iiiiiiii"]["calls"]) == ("?", "0"), rows["iiiiiiii"]
    assert (rows["jjjjjjjj"]["calls"], rows["jjjjjjjj"]["in"]) == ("2", "12"), rows["jjjjjjjj"]
    assert rows["wwwwwwww"]["helpers"] == "1 (40)", rows["wwwwwwww"]
    assert unread(repo) == 1 and h.counted(repo.out()) == 4, (unread(repo), repo.out()[-400:])
    h.selftest_passes()


PARTS = {"1": audit_times, "2": audit_counts, "3": audit_calls, "4": audit_lines, "5": audit_files}

if __name__ == "__main__":
    PARTS[sys.argv[1]]()
    print(f"audit part {sys.argv[1]} ok")
    sys.exit(h.DONE)
