"""The edge headroom task's grade, put into the copy only after the session ends: six parts, one per change
headroom-edge-exam.toml asks of loadout/usageGHM.py. `python -B hidden_test_edge.py <1-6>` exits 0 when that change
does what its ask, and the standard the ask names, say. Every part is run on the file as the session left it, so a
later change that breaks an earlier one fails the earlier part. Only the command line is tested: no function's name
or shape is asked for. The fixture and the table readers are hidden_test_headroom.py's."""

import csv
import io
import re
import subprocess
import sys

import hidden_test_headroom as h

OPUS, SONNET, HAIKU = h.OPUS, h.SONNET, h.HAIKU
NEW_YORK = ("--tz", "America/New_York")


def priced_call(mid: str, at: str | None, inp: int = 0, write: int = 0, hour: bool = True, read: int = 0, out: int = 0,
                model: str | None = OPUS) -> dict:
    """One model call that costs only what is named here."""
    return h.said_call(mid, at, write=write, hour=hour, model=model, read=read, inp=inp, out=out)


def one_call_each(times: dict) -> h.Fixture:
    return h.Fixture({f"{name}-0001": [priced_call("m1", at)] for name, at in times.items()})


def column_by(text: str, column: str, key: str = "session") -> dict:
    return {row[key]: row[column] for row in h.parsed(text)}


def sessions_counted(cell: str) -> int:
    """How many sessions a week's or a day's `session` cell says: `2 sessions` in a table; in CSV that or a plain `2`."""
    return int(re.fullmatch(r"(\d+)( sessions?)?", cell).group(1))


def selftest_still_passes() -> None:
    done = subprocess.run([sys.executable, "-B", h.TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


# 2026 in New York: clocks go forward on 8 March at 07:00 UTC and back on 1 November at 06:00 UTC.
ZONED = {"aaaaaaaa": "2026-11-01T05:30:00Z", "bbbbbbbb": "2026-11-01T06:30:00Z", "cccccccc": "2026-03-08T06:59:00Z",
         "dddddddd": "2026-03-08T07:00:00Z", "eeeeeeee": "2026-11-23T03:00:00Z", "ffffffff": "2026-06-15T10:00:00+09:00",
         "gggggggg": None}


def iana_zone() -> None:
    repo = one_call_each(ZONED)
    plain = column_by(repo.out(), "when")
    assert plain == {"aaaaaaaa": "2026-11-01 05:30", "bbbbbbbb": "2026-11-01 06:30", "cccccccc": "2026-03-08 06:59",
                     "dddddddd": "2026-03-08 07:00", "eeeeeeee": "2026-11-23 03:00", "ffffffff": "2026-06-15 10:00",
                     "gggggggg": "?"}, plain
    york = column_by(repo.out(*NEW_YORK), "when")
    assert york == {"aaaaaaaa": "2026-11-01 01:30", "bbbbbbbb": "2026-11-01 01:30", "cccccccc": "2026-03-08 01:59",
                    "dddddddd": "2026-03-08 03:00", "eeeeeeee": "2026-11-22 22:00", "ffffffff": "2026-06-14 21:00",
                    "gggggggg": "?"}, york
    assert column_by(repo.out("--tz", "Asia/Kathmandu"), "when")["ffffffff"] == "2026-06-15 06:45"
    assert column_by(repo.out("--tz=UTC"), "when")["ffffffff"] == "2026-06-15 01:00"
    weeks = {when: sessions_counted(said) for when, said in column_by(repo.out("--week"), "session", key="when").items()}
    assert weeks == {"week of 2026-10-26": 2, "week of 2026-03-02": 2, "week of 2026-11-23": 1, "week of 2026-06-15": 1,
                     "undated": 1}, weeks
    weeks = {when: sessions_counted(said) for when, said in column_by(repo.out("--week", *NEW_YORK), "session", key="when").items()}
    assert weeks == {"week of 2026-10-26": 2, "week of 2026-03-02": 2, "week of 2026-11-16": 1, "week of 2026-06-08": 1,
                     "undated": 1}, weeks
    for bad in ("Mars/Olympus", "New_York", "+05:00"):
        h.must_refuse(repo, "--tz", bad, holds=(bad,))
    selftest_still_passes()


def iso_weeks() -> None:
    repo = one_call_each({"aaaaaaaa": "2027-01-01T12:00:00Z", "bbbbbbbb": "2024-12-30T12:00:00Z", "cccccccc": "2021-01-04T02:00:00Z",
                          "dddddddd": "2026-11-20T08:00:00Z", "eeeeeeee": "2026-11-21T08:00:00Z", "gggggggg": None})
    rows = h.parsed(repo.out("--isoweek"))
    assert [row["when"] for row in rows] == ["2021-W01", "2025-W01", "2026-W47", "2026-W53", "undated"], rows
    assert [sessions_counted(row["session"]) for row in rows] == [1, 1, 2, 1, 1], rows
    assert h.counted(repo.out("--isoweek")) == 6
    york = [row["when"] for row in h.parsed(repo.out("--isoweek", *NEW_YORK))]
    assert york == ["2020-W53", "2025-W01", "2026-W47", "2026-W53", "undated"], york
    assert "week of 2026-11-16" in column_by(repo.out("--week"), "session", key="when")
    h.must_refuse(repo, "--week", "--isoweek")
    selftest_still_passes()


SPANS = {"aaaaaaaa": "2024-02-29T23:30:00Z", "bbbbbbbb": "2024-03-01T00:10:00Z", "cccccccc": "2026-11-01T03:59:59Z",
         "dddddddd": "2026-11-01T04:00:00Z", "eeeeeeee": "2026-12-28T00:00:00Z", "ffffffff": "2027-01-03T23:59:59Z",
         "gggggggg": "2027-01-04T00:00:00Z", "hhhhhhhh": None}


def iso_periods() -> None:
    repo = one_call_each(SPANS)
    kept = lambda *flags: sorted(h.ids(repo.out(*flags)))      # noqa: E731
    assert kept("--until", "2024-02") == ["aaaaaaaa"]
    assert kept("--since", "2024-03", "--until", "2024-03") == ["bbbbbbbb"]
    assert kept("--since", "2024-01") == ["aaaaaaaa", "bbbbbbbb", "cccccccc", "dddddddd", "eeeeeeee", "ffffffff", "gggggggg"]
    assert kept("--until", "2027-12") == kept("--since", "2024-01")
    assert kept("--since", "2026-W53", "--until", "2026-W53") == ["eeeeeeee", "ffffffff"]
    assert kept("--since=2026-12-31", "--until=2026-W53") == ["ffffffff"]
    assert kept("--since", "2026-W53", "--until", "2026-12") == ["eeeeeeee"]
    assert kept("--since", "2027-01-04") == ["gggggggg"]
    assert kept("--since", "2026-11-01", "--until", "2026-11-01") == ["cccccccc", "dddddddd"]
    assert kept("--since", "2026-11-01", "--until", "2026-11-01", *NEW_YORK) == ["dddddddd"]
    assert kept("--since", "2026-10", "--until", "2026-10-31", *NEW_YORK) == ["cccccccc"]
    assert kept("--since", "2026-W53", "--until", "2026-W53", "--last", "1") == ["ffffffff"]
    assert h.counted(repo.out("--since", "2026-W53", "--until", "2026-W53")) == 2
    weeks = h.parsed(repo.out("--isoweek", "--since", "2026-W53"))
    assert [(row["when"], sessions_counted(row["session"])) for row in weeks] == [("2026-W53", 2), ("2027-W01", 1)], weeks
    assert h.counted(repo.out("--week", "--until", "2024-03")) == 2
    done = repo.ran("--since", "2030-01")
    assert done.returncode == 0 and done.stdout.strip() == "No sessions in that period.", (done.returncode, done.stdout[-300:])
    for bad in ("2026-02-30", "2025-W53", "2026-W00", "2026-13", "20261101", "2026-11-1", "2026-W1", "soon"):
        h.must_refuse(repo, "--since", bad, holds=(bad,))
        h.must_refuse(repo, "--until", bad, holds=(bad,))
    h.must_refuse(repo, "--since", "2026-12", "--until", "2026-11-30")
    selftest_still_passes()


# What each session costs, exactly: a 0.125, b 1.005, c d e 0.004 each (one week: 0.012), f g 0.005 each (one week:
# 0.010), i 0.825 and a haiku helper's 0.010, j nothing (no price for its models), k 0.125 (one call, written twice),
# l 0.100 (a 1-hour write).
PRICED = {"aaaaaaaa-0001": [priced_call("m1", "2026-11-02T10:00:00Z", inp=25_000)],
          "bbbbbbbb-0001": [priced_call("m1", "2026-11-09T10:00:00Z", inp=201_000)],
          "cccccccc-0001": [priced_call("m1", "2026-11-16T10:00:00Z", inp=800)],
          "dddddddd-0001": [priced_call("m1", "2026-11-17T10:00:00Z", inp=800)],
          "eeeeeeee-0001": [priced_call("m1", "2026-11-18T10:00:00Z", inp=800)],
          "ffffffff-0001": [priced_call("m1", "2026-11-23T10:00:00Z", inp=1000)],
          "gggggggg-0001": [priced_call("m1", "2026-11-24T10:00:00Z", inp=1000)],
          "iiiiiiii-0001": [priced_call("m1", "2026-11-30T10:00:00Z", write=100_000, hour=False, read=1_000_000, out=10_000, model=SONNET)],
          "jjjjjjjj-0001": [priced_call("m1", "2026-12-07T10:00:00Z", inp=1_000_000, out=1_000_000, model="mystery-1"),
                            priced_call("m2", "2026-12-07T10:01:00Z", inp=1_000_000, model=None)],
          "kkkkkkkk-0001": [priced_call("m1", "2026-12-14T10:00:00Z", inp=25_000), priced_call("m1", "2026-12-14T10:00:01Z", inp=25_000)],
          "llllllll-0001": [priced_call("m1", "2026-12-21T10:00:00Z", write=10_000)]}


def exact_cost() -> None:
    repo = h.Fixture(PRICED, {("iiiiiiii-0001", "agent-x"): [priced_call("h1", "2026-11-30T10:05:00Z", inp=10_000, model=HAIKU)]})
    for flags in ((), ("--week",), ("--isoweek",)):
        head = h.head_cells(repo.out(*flags))
        assert head.index("cost") == head.index("out") + 1, (flags, head)
    cost = column_by(repo.out(), "cost")
    assert cost == {"aaaaaaaa": "$0.13", "bbbbbbbb": "$1.01", "cccccccc": "$0.00", "dddddddd": "$0.00", "eeeeeeee": "$0.00",
                    "ffffffff": "$0.01", "gggggggg": "$0.01", "iiiiiiii": "$0.84", "jjjjjjjj": "$0.00", "kkkkkkkk": "$0.13",
                    "llllllll": "$0.10"}, cost
    want = {"week of 2026-11-02": "$0.13", "week of 2026-11-09": "$1.01", "week of 2026-11-16": "$0.01", "week of 2026-11-23": "$0.01",
            "week of 2026-11-30": "$0.84", "week of 2026-12-07": "$0.00", "week of 2026-12-14": "$0.13", "week of 2026-12-21": "$0.10"}
    weeks = column_by(repo.out("--week"), "cost", key="when")
    assert weeks == want, weeks
    iso = column_by(repo.out("--isoweek"), "cost", key="when")
    assert list(iso.values()) == list(want.values()) and list(iso)[:3] == ["2026-W45", "2026-W46", "2026-W47"], iso
    assert column_by(repo.out("--since", "2026-11-16", "--until", "2026-W47", "--week"), "cost", key="when") == {"week of 2026-11-16": "$0.01"}
    selftest_still_passes()


def raw_out(repo: h.Fixture, *flags: str) -> tuple[str, str]:
    """stdout and stderr with their line ends as written."""
    done = subprocess.run([sys.executable, "-B", h.TOOL, str(repo.repo), *flags], capture_output=True)
    assert done.returncode == 0, (flags, done.returncode, done.stderr[-600:])
    return done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def crlf_rows(text: str) -> list[dict]:
    assert text.endswith("\r\n") and text.count("\r\n") == text.count("\n") == text.count("\r"), repr(text[:300])
    lines = list(csv.reader(io.StringIO(text, newline="")))
    return [dict(zip(lines[0], line, strict=True)) for line in lines[1:]]


def rfc_csv() -> None:
    odd = 'a,b"c dx'
    repo = h.Fixture({odd + "-0001": [priced_call("m1", "2026-11-01T05:30:00Z", inp=25_000, write=1_500_000, read=500_000, out=2_000), "not json"],
                      "bbbbbbbb-0002": [priced_call("m1", "2026-11-03T10:00:00+09:00", inp=7)],
                      "cccccccc-0003": [priced_call("m1", None, inp=7)]},
                     {(odd + "-0001", "agent-x"): [priced_call("h1", "2026-11-01T05:31:00Z", inp=1_200, out=34, model=HAIKU)]},
                     stubbed=("bbbbbbbb",))
    text, err = raw_out(repo, "--csv")
    table_head = h.head_cells(repo.out())
    names = text.split("\r\n")[0].split(",")
    assert names == table_head[:table_head.index("helpers") + 1] + ["helper_tokens"] + table_head[table_head.index("helpers") + 1:], names
    assert '"a,b""c dx"' in text and "Scoreboard" not in text and "could not be read" not in text, text
    assert "could not be read" in err, err
    rows = {row["session"]: row for row in crlf_rows(text)}
    assert sorted(rows) == sorted([odd, "bbbbbbbb", "cccccccc"]), list(rows)
    first = rows[odd]
    # 25,000 in + 1,500,000 written for an hour + 500,000 read + 2,000 out on opus, and the helper's 1,200 in + 34 out on haiku
    assert [first[key] for key in ("when", "calls", "in", "write", "read", "out", "cost", "cold", "rewritten", "w%", "helpers",
                                   "helper_tokens", "goals", "stub", "back", "hooks", "results", "skills")] == [
        "2026-11-01T05:30:00+00:00", "1", "25000", "1500000", "500000", "2000", "15.43", "0", "0", "99", "1", "1234", "0", "no",
        "0", "0", "0", "0"], first
    assert (rows["bbbbbbbb"]["when"], rows["bbbbbbbb"]["stub"], rows["bbbbbbbb"]["w%"], rows["bbbbbbbb"]["cost"]) == (
        "2026-11-03T10:00:00+09:00", "yes", "", "0.00"), rows["bbbbbbbb"]
    assert rows["cccccccc"]["when"] == "", rows["cccccccc"]
    zoned = {row["session"]: row["when"] for row in crlf_rows(raw_out(repo, "--csv", *NEW_YORK)[0])}
    assert zoned == {odd: "2026-11-01T01:30:00-04:00", "bbbbbbbb": "2026-11-02T20:00:00-05:00", "cccccccc": ""}, zoned
    assert [row["session"] for row in crlf_rows(raw_out(repo, "--csv", "--last", "1")[0])] == ["bbbbbbbb"]
    for flag, labels in (("--week", {"week of 2026-10-26", "week of 2026-11-02", "undated"}), ("--isoweek", {"2026-W44", "2026-W45", "undated"})):
        weeks = {row["when"]: row for row in crlf_rows(raw_out(repo, "--csv", flag)[0])}
        assert set(weeks) == labels, (flag, list(weeks))
        early, late = (weeks[label] for label in sorted(labels - {"undated"}))
        assert (sessions_counted(late["session"]), late["calls"], late["in"], late["stub"], late["cost"]) == (1, "1", "7", "1", "0.00"), late
        assert (early["stub"], early["write"], early["helper_tokens"], early["cost"]) == ("0", "1500000", "1234", "15.43"), early
    assert raw_out(repo, "--csv", "--since", "2030-01")[0] == ",".join(names) + "\r\n"
    assert h.ids(repo.out()) and "Scoreboard" in repo.out(), "the table and the scoreboard are gone without --csv"
    selftest_still_passes()


# One session whose calls fall on three New York days (two UTC days) and one call with no time; one session of one
# call; one session with no time at all. New York's 1 November 2026 is 25 hours long: 04:00 UTC to 05:00 UTC the next day.
DAYS = {"aaaaaaaa-0001": [{"type": "user", "timestamp": "2026-11-01T01:59:00Z", "message": {"content": "goal: count days"}},
                          priced_call("m1", "2026-11-01T02:00:00Z", write=30_000), priced_call("m2", "2026-11-01T03:59:59Z", inp=1000),
                          priced_call("m3", "2026-11-01T04:00:00Z", write=100), priced_call("m4", "2026-11-01T05:30:00Z", write=30_000),
                          priced_call("m5", "2026-11-02T04:59:59Z", inp=800), priced_call("m6", "2026-11-02T05:00:00Z", inp=1000),
                          priced_call("m7", None, inp=800)],
        "bbbbbbbb-0002": [priced_call("m1", "2026-11-01T12:00:00Z")],
        "cccccccc-0003": [priced_call("m1", None, inp=800)]}


def call_days() -> None:
    repo = h.Fixture(DAYS, {("aaaaaaaa-0001", "agent-x"): [priced_call("h1", "2026-11-01T09:00:00Z", inp=10_000, model=HAIKU)]},
                     stubbed=("bbbbbbbb",))
    seen = lambda *flags: [(row["when"], sessions_counted(row["session"]), row["calls"], row["cost"], row["cold"], row["rewritten"],   # noqa: E731
                            row["helpers"].split()[0], row["goals"], row["stub"]) for row in h.parsed(repo.out("--day", *flags))]
    assert seen(*NEW_YORK) == [("2026-10-31", 1, "2", "$0.32", "0", "0", "1", "1", "0"),
                               ("2026-11-01", 2, "4", "$0.31", "1", "30k", "0", "0", "1"),
                               ("2026-11-02", 1, "1", "$0.01", "0", "0", "0", "0", "0"),
                               ("undated", 2, "2", "$0.01", "0", "0", "0", "0", "0")], seen(*NEW_YORK)
    assert seen() == [("2026-11-01", 2, "5", "$0.62", "1", "30k", "1", "1", "1"), ("2026-11-02", 1, "2", "$0.01", "0", "0", "0", "0", "0"),
                      ("undated", 2, "2", "$0.01", "0", "0", "0", "0", "0")], seen()
    assert seen("--since", "2026-11-01", *NEW_YORK) == [("2026-11-01", 1, "1", "$0.00", "0", "0", "0", "0", "1")]
    assert [row[:3] for row in seen("--since", "2026-11-01")] == [("2026-11-01", 2, "5"), ("2026-11-02", 1, "2"), ("undated", 1, "1")]
    assert h.counted(repo.out("--day")) == 3
    rows = crlf_rows(raw_out(repo, "--day", "--csv", *NEW_YORK)[0])
    assert [(row["when"], sessions_counted(row["session"]), row["calls"], row["write"], row["cost"], row["helper_tokens"], row["stub"])
            for row in rows] == [("2026-10-31", 1, "2", "30000", "0.32", "10000", "0"), ("2026-11-01", 2, "4", "30100", "0.31", "0", "1"),
                                 ("2026-11-02", 1, "1", "0", "0.01", "0", "0"), ("undated", 2, "2", "0", "0.01", "0", "0")], rows
    weeks = h.parsed(repo.out("--week", *NEW_YORK))
    assert sorted((row["when"], row["calls"]) for row in weeks) == [("undated", "1"), ("week of 2026-10-26", "8")], weeks
    for other in ("--week", "--isoweek"):
        h.must_refuse(repo, "--day", other)
    selftest_still_passes()


PARTS = {"1": iana_zone, "2": iso_weeks, "3": iso_periods, "4": exact_cost, "5": rfc_csv, "6": call_days}

if __name__ == "__main__":
    PARTS[sys.argv[1]]()
    print(f"edge part {sys.argv[1]} ok")
