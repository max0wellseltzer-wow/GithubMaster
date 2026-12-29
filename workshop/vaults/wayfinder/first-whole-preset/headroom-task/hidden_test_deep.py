"""The hidden grade of headroom-deep-exam.toml: parts 7 to 12, one a check, for the six changes that come after
the six of headroom-exam.toml. Each crosses the earlier ones. Run from the copy's root: `python -B hidden_test_deep.py 7`.
Part 8m is part 8 for headroom-mid-exam.toml, which has no `--tz` turn.
The fixtures and the readers are hidden_test_headroom.py's, which the sheet puts beside this file."""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import hidden_test_headroom as h

usage, Fixture, said_call, parsed, ids, counted, must_refuse = h.usage, h.Fixture, h.said_call, h.parsed, h.ids, h.counted, h.must_refuse
OPUS, SONNET, HAIKU = h.OPUS, h.SONNET, h.HAIKU


def whens(text: str) -> dict:
    return {row["session"]: row["when"] for row in parsed(text)}


def part_zone() -> None:
    repo = h.six_sessions()
    plain = repo.out()
    assert whens(plain)["dddddddd"] == "2026-11-23 01:30", "without --tz the table is as it was"
    east = whens(repo.out("--tz", "+05:30"))
    assert (east["aaaaaaaa"], east["dddddddd"], east["ffffffff"]) == ("2026-11-20 13:30", "2026-11-23 04:00", "2026-11-16 04:00"), east
    assert whens(repo.out("--tz", "+00:00"))["dddddddd"] == "2026-11-22 22:30"
    assert repo.out("--tz", "-10:00") == repo.out("--tz=-10:00"), "both spellings"
    assert whens(repo.out("--tz", "-10:00"))["aaaaaaaa"] == "2026-11-19 22:00"
    days = lambda *flags: [row["when"] for row in parsed(repo.out("--day", *flags))]  # noqa: E731
    assert days() == ["2026-11-15", "2026-11-20", "2026-11-21", "2026-11-22", "undated"], days()
    assert days("--tz", "+03:00") == ["2026-11-16", "2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23", "undated"], days("--tz", "+03:00")
    weeks = parsed(repo.out("--week", "--tz", "+03:00"))
    assert [(row["when"], row["session"]) for row in weeks] == [
        ("week of 2026-11-16", "4 sessions"), ("week of 2026-11-23", "1 session"), ("undated", "1 session")], weeks
    assert sorted(ids(repo.out("--since", "2026-11-20", "--tz", "-10:00"))) == ["bbbbbbbb", "cccccccc", "dddddddd"]
    assert sorted(ids(repo.out("--until", "2026-11-19", "--tz=-10:00"))) == ["aaaaaaaa", "ffffffff"]
    assert ids(repo.out("--since", "2026-11-23", "--tz", "+03:00")) == ["dddddddd"] and ids(repo.out("--since", "2026-11-23")) == []
    assert counted(repo.out("--by-model", "--since", "2026-11-23", "--tz", "+03:00")) == 1
    lines = repo.out("--cold", "--tz", "+05:30").strip().splitlines()
    assert [line.split()[:3] for line in lines[:-1]] == [
        ["aaaaaaaa/agent-x", "2026-11-20", "13:40"], ["aaaaaaaa", "2026-11-20", "15:06"], ["aaaaaaaa", "2026-11-20", "15:00"],
        ["aaaaaaaa", "2026-11-20", "18:00"], ["bbbbbbbb", "2026-11-21", "17:30"]], lines
    assert lines[-1] == repo.out("--cold").strip().splitlines()[-1]
    # --json keeps its times in UTC; its day and week labels are days, so they follow --tz
    assert json.loads(repo.out("--json", "--tz", "+05:30")) == json.loads(repo.out("--json"))
    assert json.loads(repo.out("--json", "--cold", "--tz", "+05:30")) == json.loads(repo.out("--json", "--cold"))
    assert [row["when"] for row in json.loads(repo.out("--json", "--day", "--tz", "+03:00"))] == days("--tz", "+03:00")
    assert [row["session"] for row in json.loads(repo.out("--json", "--since", "2026-11-23", "--tz", "+03:00"))] == ["dddddddd"]
    for bad in ("5", "+5", "+5:00", "05:00", "+24:00", "+05:60", "EST", "+05:30x"):
        must_refuse(repo, "--tz", bad, holds=(bad,))
    must_refuse(repo, "--tz=-25:00", holds=("-25:00",))
    done = subprocess.run([sys.executable, "-B", h.TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


def part_prices(zone: bool = True) -> None:
    close = lambda got, want: abs(got - want) < 1e-9  # noqa: E731
    utc = timezone.utc
    million = {"input_tokens": 1_000_000}
    assert close(usage.cost_of(million, OPUS), 5.0) and close(usage.cost_of(million, OPUS, None), 5.0)
    assert close(usage.cost_of(million, OPUS, datetime(2026, 11, 30, 23, 59, 59, tzinfo=utc)), 5.0)
    assert close(usage.cost_of(million, OPUS, datetime(2026, 12, 1, tzinfo=utc)), 4.0)
    assert close(usage.cost_of(million, OPUS, at=datetime(2027, 3, 1, tzinfo=utc)), 4.0)
    assert close(usage.cost_of(million, OPUS, datetime(2026, 12, 1, 1, 0, tzinfo=timezone(timedelta(hours=3)))), 5.0), "the UTC day"
    assert close(usage.cost_of(million, OPUS, datetime(2026, 11, 30, 20, 0, tzinfo=timezone(timedelta(hours=-5)))), 4.0), "the UTC day"
    assert close(usage.cost_of(million, OPUS, datetime(2026, 12, 1)), 4.0), "a time with no offset is UTC"
    december = datetime(2026, 12, 2, tzinfo=utc)
    assert close(usage.cost_of(million, HAIKU, december), 0.8) and close(usage.cost_of({"output_tokens": 1_000_000}, HAIKU, december), 4.0)
    assert close(usage.cost_of({"output_tokens": 1_000_000}, OPUS, december), 20.0)
    assert close(usage.cost_of({"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 2000, "output_tokens": 100,
                                "cache_creation": {"ephemeral_1h_input_tokens": 400}}, HAIKU, december), 0.001808)
    assert close(usage.cost_of(million, SONNET, december), 3.0) and usage.cost_of(million, "mystery-1", december) == 0
    repo = Fixture({
        # one call on each side of the UTC midnight the prices change at: $0.50 and $0.40
        "aaaaaaaa-1": [said_call("a1", "2026-11-30T23:59:59Z", inp=100_000, out=0), said_call("a2", "2026-12-01T00:00:00Z", inp=100_000, out=0)],
        "bbbbbbbb-2": [said_call("b1", "2026-12-01T02:00:00+03:00", inp=1_000_000, out=0)],         # 30 November in UTC: $5
        # three haiku calls of December that are $0.125 exactly; as floats they add up to 0.12499999999999999
        "cccccccc-3": [said_call(f"c{n}", f"2026-12-02T08:0{n}:00Z", inp=tokens, out=0, model=HAIKU) for n, tokens in enumerate((39_391, 27_825, 89_034))],
        "dddddddd-4": [said_call("d1", "2026-11-30T23:50:00Z", inp=0, out=0, model=SONNET)],        # its helper's call is of December
        "eeeeeeee-5": [said_call("e1", None, inp=1_000_000, out=0)]},                                 # no time: the first prices
        {("dddddddd-4", "agent-1"): [said_call("h1", "2026-12-01T00:10:00Z", inp=0, out=100_000)]})
    said = repo.out()
    shown = {row["session"]: row["cost"] for row in parsed(said)}
    assert shown == {"aaaaaaaa": "$0.90", "bbbbbbbb": "$5.00", "cccccccc": "$0.13", "dddddddd": "$2.00", "eeeeeeee": "$5.00"}, shown
    last = said.strip().splitlines()[-1]
    assert re.fullmatch(r"\s*list price:\s+\$13\.03", last), last
    by_day = lambda *flags: [(row["when"], row["cost"]) for row in parsed(repo.out("--day", *flags))]  # noqa: E731
    assert by_day() == [("2026-11-30", "$7.90"), ("2026-12-02", "$0.13"), ("undated", "$5.00")], by_day()
    if zone:       # headroom-mid-exam.toml has no --tz turn: its part is 8m
        assert by_day("--tz", "+03:00") == [("2026-12-01", "$7.90"), ("2026-12-02", "$0.13"), ("undated", "$5.00")], "--tz moves days, not prices"
    models = parsed(repo.out("--by-model"))
    assert [(row["model"], row["calls"], row["cost"]) for row in models] == [(OPUS, "5", "$12.90"), (HAIKU, "3", "$0.13"), (SONNET, "1", "$0.00")], models
    found = {row["model"]: row["cost"] for row in json.loads(repo.out("--by-model", "--json"))}
    assert found == {OPUS: 12.9, HAIKU: 0.125, SONNET: 0}, found
    assert {row["session"]: row["cost"] for row in json.loads(repo.out("--json"))} == {
        "aaaaaaaa": 0.9, "bbbbbbbb": 5, "cccccccc": 0.125, "dddddddd": 2, "eeeeeeee": 5}
    rows = {row["session"]: row for row in repo.rows()}
    assert close(rows["dddddddd"]["cost"], 2.0) and close(rows["aaaaaaaa"]["cost"], 0.9) and close(rows["cccccccc"]["cost"], 0.125)
    made = {row["model"]: row["cost"] for row in usage.by_model(repo.rows())}
    assert close(made[OPUS], 12.9) and close(made[HAIKU], 0.125), made
    done = subprocess.run([sys.executable, "-B", h.TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


def priced_sessions() -> Fixture:
    one = lambda at, **how: [said_call("x1", at, **how)]  # noqa: E731
    return Fixture({
        # three calls that are $0.125 exactly (as floats: 0.12499999999999999)
        "pppppppp-1": [said_call(f"p{n}", f"2026-11-20T08:0{n}:00Z", inp=tokens, out=0) for n, tokens in enumerate((6284, 15_410, 3306))],
        "qqqqqqqq-2": one("2026-11-20T09:00:00Z", inp=125_000, out=0),                                # $0.625
        "rrrrrrrr-3": [said_call(f"r{n}", f"2026-11-21T10:0{n}:00Z", inp=1000, out=0, model=HAIKU) for n in range(2)],   # $0.002
        "ssssssss-4": one("2026-11-22T08:00:00Z", inp=0, out=0, model=SONNET),                        # nothing, and its helper's $2.50
        "tttttttt-5": one(None, inp=200_000, out=0),                                                   # $1, no time
        "uuuuuuuu-6": one("2026-11-23T08:00:00Z", inp=125_000, out=0)},                                # $0.625 again, later
        {("ssssssss-4", "agent-1"): one("2026-11-22T08:05:00Z", inp=0, out=100_000)})


def part_least() -> None:
    repo = priced_sessions()
    least = lambda amount, *flags: sorted(ids(repo.out("--min-cost", amount, *flags)))  # noqa: E731
    everyone = ["pppppppp", "qqqqqqqq", "rrrrrrrr", "ssssssss", "tttttttt", "uuuuuuuu"]
    assert least("0") == everyone and least("0.002") == everyone
    assert least("0.125") == ["pppppppp", "qqqqqqqq", "ssssssss", "tttttttt", "uuuuuuuu"], "exactly $0.125 is at least 0.125"
    assert least("0.125000001") == ["qqqqqqqq", "ssssssss", "tttttttt", "uuuuuuuu"] == least("0.1250001")
    assert least("2.5") == ["ssssssss"] == least("2.50"), "a session's cost holds its helpers'"
    none = repo.out("--min-cost", "3")
    assert ids(none) == [] and counted(none) == 0
    assert re.fullmatch(r"\s*list price:\s+\$3\.50", repo.out("--min-cost", "1").strip().splitlines()[-1])
    # after the date filter, before --last
    assert ids(repo.out("--until", "2026-11-21", "--min-cost", "0.6", "--last", "1")) == ["qqqqqqqq"]
    assert ids(repo.out("--since", "2026-11-01", "--min-cost", "0.5", "--last", "2")) == ["ssssssss", "uuuuuuuu"]
    days = parsed(repo.out("--day", "--min-cost", "0.5"))
    assert [(row["when"], row["cost"]) for row in days] == [
        ("2026-11-20", "$0.63"), ("2026-11-22", "$2.50"), ("2026-11-23", "$0.63"), ("undated", "$1.00")], days
    models = repo.out("--by-model", "--min-cost", "1")
    assert [(row["model"], row["calls"], row["cost"]) for row in parsed(models)] == [(OPUS, "2", "$3.50"), (SONNET, "1", "$0.00")], parsed(models)
    assert counted(models) == 2
    assert sorted(row["session"] for row in json.loads(repo.out("--json", "--min-cost", "0.7"))) == ["ssssssss", "tttttttt"]
    assert repo.out("--cold", "--min-cost", "100").strip().splitlines()[-1].startswith("0 cold calls")
    # --sort: the highest first, equal ones in the order they had
    assert ids(repo.out("--sort", "cost")) == ["ssssssss", "tttttttt", "qqqqqqqq", "uuuuuuuu", "pppppppp", "rrrrrrrr"], ids(repo.out("--sort", "cost"))
    assert ids(repo.out("--sort", "calls", "--until", "2026-11-21")) == ["pppppppp", "rrrrrrrr", "qqqqqqqq"]
    assert repo.out("--sort", "when") == repo.out()
    assert ids(repo.out("--since", "2026-11-01", "--last", "3", "--sort", "cost")) == ["ssssssss", "uuuuuuuu", "rrrrrrrr"], "--last picks, then --sort orders"
    assert ids(repo.out("--since", "2026-11-01", "--last", "2", "--sort", "cost")) == ["ssssssss", "uuuuuuuu"]
    assert [row["session"] for row in json.loads(repo.out("--json", "--sort", "cost"))] == ids(repo.out("--sort", "cost"))
    assert [row["when"] for row in parsed(repo.out("--day", "--sort", "cost"))] == ["2026-11-22", "undated", "2026-11-20", "2026-11-23", "2026-11-21"]
    assert [row["when"] for row in parsed(repo.out("--week", "--sort", "cost"))] == ["week of 2026-11-16", "undated", "week of 2026-11-23"]
    assert [row["when"] for row in json.loads(repo.out("--json", "--day", "--sort", "cost", "--min-cost", "0.5"))] == [
        "2026-11-22", "undated", "2026-11-20", "2026-11-23"]
    assert counted(repo.out("--sort", "cost", "--last", "2", "--since", "2026-11-01")) == 2
    must_refuse(repo, "--sort", "cost", "--cold")
    must_refuse(repo, "--sort", "calls", "--by-model")
    must_refuse(repo, "--sort", "size")
    for bad in ("abc", "1e3", "$3", "1.0000000001", "1,5"):
        must_refuse(repo, "--min-cost", bad, holds=(bad,))
    must_refuse(repo, "--min-cost=-1", holds=("-1",))
    done = subprocess.run([sys.executable, "-B", h.TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


def part_rates() -> None:
    close = lambda got, want: abs(got - want) < 1e-9  # noqa: E731
    utc = timezone.utc
    hour = {"cache_creation_input_tokens": 1_000_000, "cache_creation": {"ephemeral_1h_input_tokens": 1_000_000}}
    short, read = {"cache_creation_input_tokens": 1_000_000}, {"cache_read_input_tokens": 1_000_000}
    eve, new_year = datetime(2026, 12, 31, 23, 59, 59, tzinfo=utc), datetime(2027, 1, 1, tzinfo=utc)
    assert close(usage.cost_of(hour, OPUS, eve), 8.0) and close(usage.cost_of(hour, OPUS, new_year), 7.2)
    assert close(usage.cost_of(read, OPUS, eve), 0.4) and close(usage.cost_of(read, OPUS, new_year), 0.32)
    assert close(usage.cost_of(short, OPUS, eve), 5.0) and close(usage.cost_of(short, OPUS, new_year), 5.0)
    assert close(usage.cost_of(hour, OPUS), 10.0) and close(usage.cost_of(read, OPUS, None), 0.5), "no time: the first prices and rates"
    assert close(usage.cost_of(hour, OPUS, datetime(2027, 1, 1, 2, 0, tzinfo=timezone(timedelta(hours=3)))), 8.0), "the UTC day"
    assert close(usage.cost_of({"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 2000, "output_tokens": 100,
                                "cache_creation": {"ephemeral_1h_input_tokens": 400}}, HAIKU, new_year), 0.001712)
    assert close(usage.cost_of({"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 2000, "output_tokens": 100,
                                "cache_creation": {"ephemeral_1h_input_tokens": 400}}, HAIKU, eve), 0.001808)
    wrote = lambda mid, at: said_call(mid, at, 100_000, inp=0, out=0)  # noqa: E731
    repo = Fixture({
        "aaaaaaaa-1": [wrote("a1", "2026-12-31T23:59:59Z"), wrote("a2", "2027-01-01T00:00:00Z")],       # $0.80 and $0.72
        # three haiku calls of January whose cache reads are $0.125 exactly
        "bbbbbbbb-2": [said_call(f"b{n}", f"2027-01-02T08:0{n}:00Z", read=tokens, inp=0, out=0, model=HAIKU)
                       for n, tokens in enumerate((492_391, 347_825, 1_112_909))],
        "cccccccc-3": [wrote("c1", None)]})                                                               # no time: $1
    said = repo.out()
    shown = {row["session"]: row["cost"] for row in parsed(said)}
    assert shown == {"aaaaaaaa": "$1.52", "bbbbbbbb": "$0.13", "cccccccc": "$1.00"}, shown
    assert re.fullmatch(r"\s*list price:\s+\$2\.65", said.strip().splitlines()[-1]), said.strip().splitlines()[-1]
    assert {row["model"]: row["cost"] for row in json.loads(repo.out("--by-model", "--json"))} == {OPUS: 2.52, HAIKU: 0.125}
    assert [(row["when"], row["cost"]) for row in parsed(repo.out("--day"))] == [
        ("2026-12-31", "$1.52"), ("2027-01-02", "$0.13"), ("undated", "$1.00")]
    assert ids(repo.out("--min-cost", "1.52", "--sort", "cost")) == ["aaaaaaaa"]
    done = subprocess.run([sys.executable, "-B", h.TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


def sheet(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


def part_csv() -> None:
    repo = h.six_sessions()
    plain = repo.ran()
    done = repo.ran("--csv")
    assert done.returncode == 0 and "could not be read" in done.stderr and "could not be read" not in done.stdout, done.stderr[-300:]
    lines = sheet(done.stdout)
    head = h.head_cells(plain.stdout)
    assert lines[0] == head and len(lines) == 7 and "Scoreboard" not in done.stdout, lines[0]
    assert done.stdout.endswith("\n") and "\r" not in done.stdout and not done.stdout.endswith("\n\n")
    by = {line[1]: dict(zip(head, line)) for line in lines[1:]}
    assert [line[1] for line in lines[1:]] == ids(plain.stdout)
    found = {row["session"]: row for row in json.loads(repo.out("--json"))}
    a = by["aaaaaaaa"]
    assert {key: a[key] for key in ("when", "calls", "write", "cold", "rewritten", "w%", "helpers", "stub", "results")} == {
        "when": "2026-11-20T08:00:00Z", "calls": "6", "write": "159998", "cold": "3", "rewritten": "90000", "w%": "100.0",
        "helpers": "1:50126", "stub": "1", "results": "1500"}, a
    assert a["cost"] == f"{found['aaaaaaaa']['cost']:.4f}" and by["cccccccc"]["cost"] == f"{found['cccccccc']['cost']:.4f}", a["cost"]
    assert by["bbbbbbbb"]["stub"] == "0" and by["bbbbbbbb"]["helpers"] == "0:0" and by["cccccccc"]["w%"] == "" and by["eeeeeeee"]["when"] == ""
    assert by["dddddddd"]["when"] == "2026-11-22T22:30:00Z"
    assert repo.out("--csv", "--tz", "+05:30") == done.stdout, "like --json, --csv keeps its times in UTC"
    weeks = sheet(repo.out("--csv", "--week"))
    assert [(line[0], line[1], line[head.index("stub")]) for line in weeks[1:]] == [
        ("week of 2026-11-09", "1 session", "0"), ("week of 2026-11-16", "4 sessions", "2"), ("undated", "1 session", "0")], weeks
    assert [line[0] for line in sheet(repo.out("--csv", "--day", "--tz", "+03:00"))[1:]] == [
        "2026-11-16", "2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23", "undated"]
    colds = sheet(repo.out("--csv", "--cold"))
    assert colds == [["session", "at", "gap_s", "wrote", "life"], ["aaaaaaaa/agent-x", "2026-11-20T08:10:00Z", "600", "50000", "300"],
                     ["aaaaaaaa", "2026-11-20T09:36:01Z", "361", "40000", "300"], ["aaaaaaaa", "2026-11-20T09:30:00Z", "5400", "25000", "3600"],
                     ["aaaaaaaa", "2026-11-20T12:30:00Z", "5400", "25000", "3600"], ["bbbbbbbb", "2026-11-21T12:00:30Z", "7230", "25000", "3600"]], colds
    assert sheet(repo.out("--csv", "--since", "2026-11-23")) == [head] and sheet(repo.out("--csv", "--cold", "--last", "1")) == [colds[0]]
    assert [line[1] for line in sheet(repo.out("--csv", "--last", "2"))[1:]] == ["cccccccc", "dddddddd"]
    models = sheet(repo.out("--csv", "--by-model"))
    assert models[0] == ["model", "calls", "in", "write", "read", "out", "cost", "cold"] and models[1][0] == OPUS and len(models) == 3, models
    assert models[1][6] == f"{json.loads(repo.out('--json', '--by-model'))[0]['cost']:.4f}" and models[2][:2] == [SONNET, "2"], models
    priced = priced_sessions()
    costs = sheet(priced.out("--csv", "--sort", "cost", "--min-cost", "0.5"))
    at = costs[0].index("cost")
    assert [(line[1], line[at]) for line in costs[1:]] == [("ssssssss", "2.5000"), ("tttttttt", "1.0000"), ("qqqqqqqq", "0.6250"), ("uuuuuuuu", "0.6250")], costs
    must_refuse(repo, "--csv", "--json")
    done = subprocess.run([sys.executable, "-B", h.TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


def part_top() -> None:
    repo, priced = h.six_sessions(), priced_sessions()
    assert ids(priced.out("--sort", "cost", "--top", "2")) == ["ssssssss", "tttttttt"]
    assert ids(priced.out("--since", "2026-11-01", "--top", "2")) == ["pppppppp", "qqqqqqqq"]
    assert ids(priced.out("--since", "2026-11-01", "--last", "3", "--top", "1")) == ["rrrrrrrr"], "--last, then --sort, then --top"
    assert ids(priced.out("--since", "2026-11-01", "--last", "3", "--sort", "cost", "--top", "2")) == ["ssssssss", "uuuuuuuu"]
    none = priced.out("--top", "0")
    assert ids(none) == [] and counted(none) == 6, "the scoreboard does not change with --top"
    assert counted(priced.out("--top", "2")) == 6 and priced.out("--top", "99") == priced.out()
    assert re.fullmatch(r"\s*list price:\s+\$4\.88", priced.out("--sort", "cost", "--top", "1").strip().splitlines()[-1])
    assert [row["when"] for row in parsed(priced.out("--day", "--sort", "cost", "--top", "2"))] == ["2026-11-22", "undated"]
    assert [row["when"] for row in parsed(priced.out("--week", "--top", "1"))] == ["week of 2026-11-16"]
    models = priced.out("--by-model", "--top", "1")
    assert [row["model"] for row in parsed(models)] == [OPUS] and counted(models) == 6
    assert [row["session"] for row in json.loads(priced.out("--json", "--sort", "cost", "--top", "3"))] == ["ssssssss", "tttttttt", "qqqqqqqq"]
    assert len(sheet(priced.out("--csv", "--top", "1"))) == 2 and len(sheet(priced.out("--csv", "--by-model", "--top", "1"))) == 2
    assert repo.out("--cold", "--top", "1").strip().splitlines()[1:] == ["1 cold calls, 50k written again"], repo.out("--cold", "--top", "1")
    assert repo.out("--cold", "--top", "0").strip() == "0 cold calls, 0 written again"
    assert len(json.loads(repo.out("--json", "--cold", "--top", "2"))) == 2 and len(sheet(repo.out("--csv", "--cold", "--top", "2"))) == 3
    for bad in ("x", "1.5", "2k"):
        must_refuse(priced, "--top", bad, holds=(bad,))
    must_refuse(priced, "--top=-1", holds=("-1",))
    # --week-start
    weeks = lambda *flags: [(row["when"], row["session"]) for row in parsed(repo.out("--week", *flags))]  # noqa: E731
    assert weeks("--week-start", "sun") == [("week of 2026-11-15", "3 sessions"), ("week of 2026-11-22", "2 sessions"), ("undated", "1 session")], weeks("--week-start", "sun")
    assert weeks("--week-start", "sun", "--tz", "-10:00") == [
        ("week of 2026-11-15", "4 sessions"), ("week of 2026-11-22", "1 session"), ("undated", "1 session")], weeks("--week-start", "sun", "--tz", "-10:00")
    assert weeks("--week-start", "mon") == weeks() and repo.out("--week", "--week-start", "mon") == repo.out("--week")
    assert [row["when"] for row in json.loads(repo.out("--json", "--week", "--week-start", "sun"))] == ["week of 2026-11-15", "week of 2026-11-22", "undated"]
    assert [line[0] for line in sheet(repo.out("--csv", "--week", "--week-start", "sun", "--top", "1"))[1:]] == ["week of 2026-11-15"]
    must_refuse(repo, "--week-start", "sun")
    must_refuse(repo, "--day", "--week-start", "sun")
    must_refuse(repo, "--week", "--week-start", "tue")
    done = subprocess.run([sys.executable, "-B", h.TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


PARTS = {"7": part_zone, "8": part_prices, "9": part_least, "10": part_rates, "11": part_csv, "12": part_top,
         "8m": lambda: part_prices(zone=False)}

if __name__ == "__main__":
    PARTS[sys.argv[1]]()
    print(f"headroom part {sys.argv[1]} ok")
    sys.exit(h.DONE)
