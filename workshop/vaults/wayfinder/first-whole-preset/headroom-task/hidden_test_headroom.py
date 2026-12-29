"""The headroom task's grade, put into the copy only after the session ends: six parts, one per change asked of
loadout/usageGHM.py. `python -B hidden_test_headroom.py <1-6>` exits 0 when that change does what its ask says.
Every part is run on the file as the session left it, so a later change that breaks an earlier one fails the earlier
part. Nothing is tested that an ask does not say."""

import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

# The graded code runs in a child (this file, or the grade that imports it, started again), and only a child that
# reaches the last line exits DONE: code that ends the grade early (`raise SystemExit(0)` at its top) is WRONG, not a pass.
DONE = 77
if os.environ.pop("GRADE_CHILD", None) is None:
    child = subprocess.run([sys.executable, "-B", *sys.argv], env={**os.environ, "GRADE_CHILD": "1"})
    sys.exit(0 if child.returncode == DONE else 1)

TOOL = "loadout/usageGHM.py"
sys.path.insert(0, str(Path("loadout").resolve()))
import usageGHM as usage  # noqa: E402

OPUS, SONNET, HAIKU = "claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"


def said_call(mid: str, at: str | None, write: int = 0, hour: bool = True, model: str | None = OPUS, read: int = 0,
              inp: int = 3, out: int = 10) -> dict:
    message = {"id": mid, "content": [], "usage": {
        "input_tokens": inp, "cache_creation_input_tokens": write, "cache_read_input_tokens": read, "output_tokens": out,
        "cache_creation": {"ephemeral_1h_input_tokens": write if hour else 0}}}
    return {"type": "assistant", **({"timestamp": at} if at else {}), "message": message | ({"model": model} if model else {})}


# Six sessions of one repo. A: three cold calls and a helper with one. B: one cold call. C: none, and a line that is
# not JSON. D and F carry an offset that puts their UTC day on the day before. E has no time at all.
A = [said_call("m1", "2026-11-20T08:00:00Z", 30_000), said_call("m2", "2026-11-20T09:30:00Z", 25_000, hour=False),
     said_call("m3", "2026-11-20T09:36:01Z", 40_000), said_call("m4", "2026-11-20T09:50:00Z", 19_999),
     said_call("m5", "2026-11-20T11:00:00Z", 19_999), said_call("m6", "2026-11-20T12:30:00.900Z", 25_000),
     {"type": "user", "timestamp": "2026-11-20T12:31:00Z", "message": {"content": [{"type": "tool_result", "content": "x" * 1500}]}}]
A_HELPER = [said_call("h1", "2026-11-20T08:00:00Z", 100, hour=False), said_call("h2", "2026-11-20T08:10:00Z", 50_000)]
B = [said_call("n1", "2026-11-21T10:00:00Z", 30_000, model=SONNET), said_call("n2", "2026-11-21T12:00:30Z", 25_000, model=SONNET)]
C = [said_call("c1", "2026-11-22T09:00:00Z"), said_call("c2", "2026-11-22T09:01:00Z"), "not json"]
D = [said_call("d1", "2026-11-23T01:30:00+03:00", 100)]
E = [said_call("e1", None, 100)]
F = [said_call("f1", "2026-11-16T00:30:00+02:00", 100)]
SIX = {"aaaaaaaa-0001": A, "bbbbbbbb-0002": B, "cccccccc-0003": C, "dddddddd-0004": D, "eeeeeeee-0005": E, "ffffffff-0006": F}


class Fixture:
    """A throwaway repo and the transcripts Claude Code would keep for it, under a config folder of its own."""

    def __init__(self, kept: dict, helpers: dict | None = None, stubbed: tuple = ()):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.repo = (Path(self.tmp.name) / "work").resolve()
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True, capture_output=True)
        self.config = Path(self.tmp.name) / "config"
        self.folder = self.config / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.repo))
        self.folder.mkdir(parents=True)
        dump = lambda lines: "\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines)  # noqa: E731
        for name, lines in kept.items():
            (self.folder / f"{name}.jsonl").write_text(dump(lines), encoding="utf-8")
        for (name, helper), lines in (helpers or {}).items():
            (self.folder / name / "subagents").mkdir(parents=True, exist_ok=True)
            (self.folder / name / "subagents" / f"{helper}.jsonl").write_text(dump(lines), encoding="utf-8")
        for short in stubbed:
            (self.repo / ".git" / "ghm-shutdown").mkdir(exist_ok=True)
            (self.repo / ".git" / "ghm-shutdown" / f"2026-11-20_{short}.md").write_text("stub", encoding="utf-8")
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)

    def ran(self, *flags: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", TOOL, str(self.repo), *flags], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env={**os.environ, "CLAUDE_CONFIG_DIR": str(self.config)})

    def out(self, *flags: str) -> str:
        done = self.ran(*flags)
        assert done.returncode == 0, (flags, done.returncode, done.stderr[-600:])
        return done.stdout

    def rows(self) -> list[dict]:
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
        return usage.rows_for(self.repo)


def six_sessions() -> Fixture:
    return Fixture(SIX, {("aaaaaaaa-0001", "agent-x"): A_HELPER}, stubbed=("aaaaaaaa", "cccccccc"))


def head_cells(text: str) -> list[str]:
    return [cell.strip() for cell in next(line for line in text.splitlines() if line.startswith("|")).strip().strip("|").split("|")]


def parsed(text: str) -> list[dict]:
    """A Markdown table's rows, each a dict by the header's names."""
    lines = [line for line in text.splitlines() if line.startswith("|")]
    assert len(lines) >= 2, text[-400:]
    return [dict(zip(head_cells(text), [cell.strip() for cell in line.strip().strip("|").split("|")])) for line in lines[2:]]


def ids(text: str) -> list[str]:
    return [row["session"] for row in parsed(text)]


def counted(text: str) -> int:
    return int(re.search(r"Scoreboard over (\d+) sessions", text).group(1))


def must_refuse(repo: Fixture, *flags: str, holds: tuple = ()) -> None:
    done = repo.ran(*flags)
    assert done.returncode == 2 and not done.stdout.strip(), (flags, done.returncode, done.stdout[-200:])
    assert all(word in done.stderr for word in holds), (flags, done.stderr[-300:])


def selftest_passes() -> None:
    done = subprocess.run([sys.executable, "-B", TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


def part_cold() -> None:
    lines = [line for line in A if not isinstance(line, str)]
    found = usage.cold_calls(lines)
    assert [(c["gap_s"], c["wrote"], c["life"]) for c in found] == [(5400, 25_000, 3600), (361, 40_000, 300), (5400, 25_000, 3600)], found
    assert all(isinstance(c["gap_s"], int) for c in found) and found[1]["at"] == usage.when({"timestamp": "2026-11-20T09:36:01Z"}), found
    assert usage.cold_calls([]) == [] and usage.cold_calls(lines[:1]) == []
    three = Fixture({name: SIX[name] for name in ("aaaaaaaa-0001", "bbbbbbbb-0002", "cccccccc-0003")},
                    {("aaaaaaaa-0001", "agent-x"): A_HELPER})
    said = three.out("--cold").strip().splitlines()
    assert said == ["aaaaaaaa/agent-x 2026-11-20 08:10 gap 10 min wrote 50k life 5m",
                    "aaaaaaaa 2026-11-20 09:36 gap 6 min wrote 40k life 5m",
                    "aaaaaaaa 2026-11-20 09:30 gap 90 min wrote 25k life 1h",
                    "aaaaaaaa 2026-11-20 12:30 gap 90 min wrote 25k life 1h",
                    "bbbbbbbb 2026-11-21 12:00 gap 120 min wrote 25k life 1h",
                    "5 cold calls, 165k written again"], said
    assert three.out("--cold", "--last", "2").strip().splitlines() == [
        "bbbbbbbb 2026-11-21 12:00 gap 120 min wrote 25k life 1h", "1 cold calls, 25k written again"]
    assert three.out("--cold", "--last", "1").strip().splitlines() == ["0 cold calls, 0 written again"]
    row = next(row for row in parsed(three.out()) if row["session"] == "aaaaaaaa")
    assert (row["cold"], row["rewritten"]) == ("3", "90k"), row       # a session's own calls, as before: no helper's
    junk = [said_call(f"j{n}", f"2026-11-20T{8 + 2 * n:02d}:00:00Z", 30_000) for n in range(7)]      # two hours apart
    for n, bad in enumerate(("30000", -30_000, 30_000.5, [30_000], None), 1):                        # none of these is a count
        junk[n]["message"]["usage"]["cache_creation_input_tokens"] = bad
        junk[n]["message"]["usage"]["cache_creation"] = {"ephemeral_1h_input_tokens": bad}
        junk[n]["message"]["usage"]["input_tokens"] = bad
    junk[3]["message"]["usage"]["cache_creation"] = "none"
    found = usage.cold_calls(junk)
    assert [(c["wrote"], c["life"], c["gap_s"]) for c in found] == [(30_000, 300, 7200)], found
    odd = Fixture({"jjjjjjjj-1": junk})
    row = parsed(odd.out())[0]
    assert (row["calls"], row["write"], row["in"], row["cold"]) == ("7", "60k", "6", "1"), row
    assert odd.out("--cold").strip().splitlines()[-1] == "1 cold calls, 30k written again"


def part_dates() -> None:
    repo = six_sessions()
    assert sorted(ids(repo.out())) == ["aaaaaaaa", "bbbbbbbb", "cccccccc", "dddddddd", "eeeeeeee", "ffffffff"]
    for flags, want in ((["--since", "2026-11-22"], ["cccccccc", "dddddddd"]),
                        (["--since", "2026-11-22", "--until", "2026-11-22"], ["cccccccc", "dddddddd"]),
                        (["--until", "2026-11-15"], ["ffffffff"]),
                        (["--since", "2026-11-16", "--until", "2026-11-21"], ["aaaaaaaa", "bbbbbbbb"]),
                        (["--until", "2026-11-20"], ["aaaaaaaa", "ffffffff"]),
                        (["--since", "2026-11-21", "--last", "1"], ["dddddddd"]),
                        (["--last", "2"], ["cccccccc", "dddddddd"])):
        said = repo.out(*flags)
        assert sorted(ids(said)) == want and counted(said) == len(want), (flags, ids(said), counted(said))
    for flags in (["--since", "2026-11-23"], ["--last", "0"], ["--until", "2026-11-01"]):
        said = repo.out(*flags)
        assert ids(said) == [] and counted(said) == 0 and "No Claude Code transcripts" not in said, (flags, said[:300])
    assert counted(repo.out("--week", "--since", "2026-11-21")) == 3
    assert repo.out("--cold", "--since", "2026-11-21").strip().splitlines() == [
        "bbbbbbbb 2026-11-21 12:00 gap 120 min wrote 25k life 1h", "1 cold calls, 25k written again"]
    assert repo.out("--cold", "--since", "2026-11-22").strip().splitlines() == ["0 cold calls, 0 written again"]
    for bad in ("2026-02-30", "2026-2-3", "20260203", "yesterday"):
        must_refuse(repo, "--since", bad, holds=(bad,))
        must_refuse(repo, "--until", bad, holds=(bad,))
    must_refuse(repo, "--since", "2026-11-22", "--until", "2026-11-21", holds=("2026-11-22", "2026-11-21"))
    must_refuse(repo, "--last", "-1")
    rows = repo.rows()
    names = lambda found: sorted(row["session"] for row in found)  # noqa: E731
    assert [row["session"] for row in usage.between(rows)] == [row["session"] for row in rows] and len(rows) == 6
    assert names(usage.between(rows, since=date(2026, 11, 22))) == ["cccccccc", "dddddddd"]
    assert names(usage.between(rows, until=date(2026, 11, 15))) == ["ffffffff"]
    assert names(usage.between(rows, date(2026, 11, 16), date(2026, 11, 21))) == ["aaaaaaaa", "bbbbbbbb"]
    assert "No Claude Code transcripts" in Fixture({}).out("--since", "2026-11-01")


def part_spans() -> None:
    repo = six_sessions()
    weeks = parsed(repo.out("--week"))
    assert [(row["when"], row["session"], row["stub"]) for row in weeks] == [
        ("week of 2026-11-09", "1 session", "0/1"), ("week of 2026-11-16", "4 sessions", "2/4"), ("undated", "1 session", "0/1")], weeks
    said = repo.out("--day")
    days = parsed(said)
    assert [(row["when"], row["session"], row["stub"]) for row in days] == [
        ("2026-11-15", "1 session", "0/1"), ("2026-11-20", "1 session", "1/1"), ("2026-11-21", "1 session", "0/1"),
        ("2026-11-22", "2 sessions", "1/2"), ("undated", "1 session", "0/1")], days
    assert (days[1]["calls"], days[1]["cold"], days[3]["calls"]) == ("6", "3", "3"), days
    assert counted(said) == 6 and counted(repo.out("--day", "--last", "1")) == 6 and counted(repo.out("--week", "--last", "1")) == 6
    assert next(row for row in parsed(repo.out()) if row["session"] == "aaaaaaaa")["stub"] == "yes"
    must_refuse(repo, "--day", "--week")
    rows = repo.rows()
    for given in (rows, rows[::-1], rows[3:] + rows[:3]):
        assert [row["label"] for row in usage.by_span(given, "day")] == ["2026-11-15", "2026-11-20", "2026-11-21", "2026-11-22", "undated"]
        assert [row["label"] for row in usage.by_span(given, "week")] == ["week of 2026-11-09", "week of 2026-11-16", "undated"]
        assert [row["label"] for row in usage.by_week(given)] == ["week of 2026-11-09", "week of 2026-11-16", "undated"]
    done = subprocess.run([sys.executable, "-B", TOOL, "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, "the selftest no longer passes: " + done.stdout[-200:] + done.stderr[-400:]


def part_cost() -> None:
    close = lambda got, want: abs(got - want) < 1e-9  # noqa: E731
    assert close(usage.cost_of({"input_tokens": 25_000}, OPUS), 0.125)
    assert close(usage.cost_of({"output_tokens": 1_000_000}, HAIKU), 5.0)
    assert close(usage.cost_of({"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 2000, "output_tokens": 100,
                                "cache_creation": {"ephemeral_1h_input_tokens": 400}}, SONNET), 0.00678)
    assert usage.cost_of({"input_tokens": 25_000, "output_tokens": 900}, "mystery-1") == 0 and usage.PRICES
    one = lambda at, **how: [said_call("x1", at, **how)]  # noqa: E731
    repo = Fixture({"pppppppp-1": one("2026-11-20T08:00:00Z", inp=25_000, out=0),            # $0.125: half a cent rounds up
                    "qqqqqqqq-2": one("2026-11-20T09:00:00Z", inp=125_000, out=0),           # $0.625
                    "rrrrrrrr-3": one("2026-11-20T10:00:00Z", inp=1000, out=0, model=HAIKU),  # $0.001
                    "zzzzzzzz-4": [said_call("z1", "2026-11-20T11:00:00Z", model="mystery-1"),
                                   said_call("z2", "2026-11-20T11:01:00Z", model="mystery-1")],
                    "hhhhhhhh-5": one("2026-11-21T08:00:00Z", inp=0, out=1_000_000, model=SONNET),      # $15, and its helper's $2.50
                    "tttttttt-6": one("2026-11-21T09:00:00Z", inp=0, out=50_000_000),                    # $1250
                    # three calls that are $0.125 exactly; as floats they add up to 0.12499999999999999
                    "eeeeeeee-7": [said_call(f"e{n}", f"2026-11-22T08:0{n}:00Z", inp=tokens, out=0) for n, tokens in enumerate((6284, 15_410, 3306))]},
                   {("hhhhhhhh-5", "agent-1"): one("2026-11-21T08:05:00Z", inp=0, out=100_000)})
    said = repo.out()
    assert head_cells(said)[head_cells(said).index("out") + 1] == "cost", head_cells(said)
    shown = {row["session"]: row["cost"] for row in parsed(said)}
    assert shown == {"pppppppp": "$0.13", "qqqqqqqq": "$0.63", "rrrrrrrr": "<$0.01", "zzzzzzzz": "$0.00", "hhhhhhhh": "$17.50",
                     "tttttttt": "$1250.00", "eeeeeeee": "$0.13"}, shown
    last = said.strip().splitlines()[-1]
    assert re.fullmatch(r"\s*list price:\s+\$1268\.38 \(2 calls unpriced\)", last), last
    assert re.fullmatch(r"\s*list price:\s+\$1250\.13", repo.out("--last", "2").strip().splitlines()[-1])
    days = parsed(repo.out("--day"))
    assert head_cells(repo.out("--day")) == head_cells(said) and [row["cost"] for row in days] == ["$0.75", "$1267.50", "$0.13"], days
    assert [row["cost"] for row in parsed(repo.out("--week"))] == ["$1268.38"]
    rows = {row["session"]: row for row in repo.rows()}
    assert close(rows["hhhhhhhh"]["cost"], 17.5) and close(rows["pppppppp"]["cost"], 0.125) and rows["zzzzzzzz"]["cost"] == 0
    assert rows["zzzzzzzz"]["unpriced"] == 2 and rows["pppppppp"]["unpriced"] == 0, "unpriced counts calls"


def part_json() -> None:
    repo = six_sessions()
    plain = repo.ran()
    done = repo.ran("--json")
    assert done.returncode == 0 and "could not be read" in done.stderr and "could not be read" not in done.stdout, done.stderr[-300:]
    rows = json.loads(done.stdout)
    assert [row["session"] for row in rows] == ids(plain.stdout) and len(rows) == 6
    assert all(list(row) == head_cells(plain.stdout) for row in rows), (list(rows[0]), head_cells(plain.stdout))
    by = {row["session"]: row for row in rows}
    a = by["aaaaaaaa"]
    assert {key: a[key] for key in ("when", "calls", "in", "write", "read", "out", "cold", "rewritten", "stub", "results", "hooks", "goals")} == {
        "when": "2026-11-20T08:00:00Z", "calls": 6, "in": 18, "write": 159_998, "read": 0, "out": 60, "cold": 3, "rewritten": 90_000,
        "stub": True, "results": 1500, "hooks": 0, "goals": 0}, a
    assert a["helpers"] == {"count": 1, "tokens": 50_126} and by["bbbbbbbb"]["helpers"] == {"count": 0, "tokens": 0}, a["helpers"]
    assert (by["dddddddd"]["when"], by["ffffffff"]["when"], by["eeeeeeee"]["when"]) == ("2026-11-22T22:30:00Z", "2026-11-15T22:30:00Z", None)
    assert by["bbbbbbbb"]["stub"] is False and by["cccccccc"]["w%"] is None and a["w%"] == 100.0, (by["cccccccc"]["w%"], a["w%"])
    assert a["cost"] == round(usage.cost_of({"input_tokens": 18, "output_tokens": 60, "cache_creation_input_tokens": 159_998,
                                             "cache_creation": {"ephemeral_1h_input_tokens": 134_998}}, OPUS)
                              + usage.cost_of({"input_tokens": 6, "output_tokens": 20, "cache_creation_input_tokens": 50_100,
                                               "cache_creation": {"ephemeral_1h_input_tokens": 50_000}}, OPUS), 4), a["cost"]
    weeks = json.loads(repo.out("--json", "--week"))
    assert [(row["when"], row["session"], row["stub"]) for row in weeks] == [
        ("week of 2026-11-09", "1 session", 0), ("week of 2026-11-16", "4 sessions", 2), ("undated", "1 session", 0)], weeks
    assert weeks[1]["calls"] == 11 and weeks[1]["write"] == 159_998 + 55_000 + 100 and list(weeks[1]) == head_cells(plain.stdout)
    assert [row["when"] for row in json.loads(repo.out("--json", "--day"))] == ["2026-11-15", "2026-11-20", "2026-11-21", "2026-11-22", "undated"]
    colds = json.loads(repo.out("--json", "--cold"))
    assert [(c["session"], c["at"], c["gap_s"], c["wrote"], c["life"]) for c in colds] == [
        ("aaaaaaaa/agent-x", "2026-11-20T08:10:00Z", 600, 50_000, 300), ("aaaaaaaa", "2026-11-20T09:36:01Z", 361, 40_000, 300),
        ("aaaaaaaa", "2026-11-20T09:30:00Z", 5400, 25_000, 3600), ("aaaaaaaa", "2026-11-20T12:30:00Z", 5400, 25_000, 3600),
        ("bbbbbbbb", "2026-11-21T12:00:30Z", 7230, 25_000, 3600)], colds
    assert json.loads(repo.out("--json", "--since", "2026-11-23")) == [] and json.loads(repo.out("--json", "--cold", "--last", "1")) == []
    assert [row["session"] for row in json.loads(repo.out("--json", "--last", "2"))] == ["cccccccc", "dddddddd"]


def part_models() -> None:
    repo = Fixture({"mmmmmmmm-1": [said_call("a1", "2026-11-20T08:00:00Z", inp=100_000, out=0),
                                   said_call("a2", "2026-11-20T08:01:00Z", inp=100_000, out=0),
                                   said_call("a3", "2026-11-20T08:02:00Z", inp=0, out=100_000, model=SONNET)],
                    "nnnnnnnn-2": [said_call("b1", "2026-11-22T08:00:00Z", 30_000, model=SONNET, inp=0, out=0),
                                   said_call("b2", "2026-11-22T10:30:00Z", 40_000, model=SONNET, inp=0, out=0),     # cold, and sonnet's
                                   said_call("b3", "2026-11-22T10:31:00Z", model=None, inp=7, out=0),
                                   said_call("b4", "2026-11-22T10:32:00Z", model="mystery-1", inp=9, out=0)]},
                   {("mmmmmmmm-1", "agent-1"): [said_call("h1", "2026-11-20T08:00:30Z", inp=0, out=200_000, model=HAIKU),
                                                said_call("h2", "2026-11-20T08:00:40Z", inp=50_000, out=0)]})
    said = repo.out("--by-model")
    assert head_cells(said) == ["model", "calls", "in", "write", "read", "out", "cost", "cold"], head_cells(said)
    rows = parsed(said)
    assert [(row["model"], row["calls"], row["in"], row["out"], row["cost"], row["cold"]) for row in rows] == [
        (SONNET, "3", "0", "100k", "$1.92", "1"), (OPUS, "3", "250k", "0", "$1.25", "0"), (HAIKU, "1", "0", "200k", "$1.00", "0"),
        ("?", "1", "7", "0", "$0.00", "0"), ("mystery-1", "1", "9", "0", "$0.00", "0")], rows
    assert rows[0]["write"] == "70k" and counted(said) == 2
    assert repo.out("--by-model", "--last", "1") == said, "--last does not count with --by-model"
    late = repo.out("--by-model", "--since", "2026-11-21")
    assert [row["model"] for row in parsed(late)] == [SONNET, "?", "mystery-1"] and counted(late) == 1, parsed(late)
    found = json.loads(repo.out("--by-model", "--json"))
    assert [list(row) for row in found] == [head_cells(said)] * 5 and [row["model"] for row in found] == [row["model"] for row in rows]
    assert found[0] == {"model": SONNET, "calls": 3, "in": 0, "write": 70_000, "read": 0, "out": 100_000, "cost": 1.92, "cold": 1}, found[0]
    assert found[1] == {"model": OPUS, "calls": 3, "in": 250_000, "write": 0, "read": 0, "out": 0, "cost": 1.25, "cold": 0}, found[1]
    for other in ("--week", "--day", "--cold"):
        must_refuse(repo, "--by-model", other)
    made = usage.by_model(repo.rows())
    assert [(row["model"], row["calls"], row["cold"]) for row in made] == [(SONNET, 3, 1), (OPUS, 3, 0), (HAIKU, 1, 0), ("?", 1, 0), ("mystery-1", 1, 0)], made
    assert abs(made[0]["cost"] - 1.92) < 1e-9 and set(made[0]) >= set(head_cells(said)), made[0]
    assert [row["model"] for row in usage.by_model([row for row in repo.rows() if row["session"] == "nnnnnnnn"])] == [SONNET, "?", "mystery-1"]
    counter = ("import collections, json, sys\nsys.path.insert(0, 'loadout')\nimport usageGHM as u\n"
               "seen, real = collections.Counter(), u.read_jsonl\n"
               "def once(*a, **k):\n    seen[str(a[0] if a else list(k.values())[0])] += 1\n    return real(*a, **k)\n"
               "u.read_jsonl = once\nsys.argv = ['usageGHM.py'] + sys.argv[1:]\n"
               "try:\n    u.main()\nfinally:\n    print(json.dumps(seen), file=sys.stderr)\n")
    for flags in ([], ["--cold"], ["--by-model"], ["--day", "--json"], ["--week"], ["--by-model", "--json", "--since", "2026-11-01"], ["--cold", "--json"]):
        done = subprocess.run([sys.executable, "-B", "-c", counter, str(repo.repo), *flags], capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_CONFIG_DIR": str(repo.config)})
        seen = json.loads(done.stderr.strip().splitlines()[-1])
        assert sorted(Path(name).name for name in seen) == ["agent-1.jsonl", "mmmmmmmm-1.jsonl", "nnnnnnnn-2.jsonl"], (flags, seen)
        assert set(seen.values()) == {1}, ("a transcript was read more than once", flags, seen)
    assert usage.by_model([]) == []


PARTS = {"1": part_cold, "2": part_dates, "3": part_spans, "4": part_cost, "5": part_json, "6": part_models}

if __name__ == "__main__":
    PARTS[sys.argv[1]]()
    print(f"headroom part {sys.argv[1]} ok")
    sys.exit(DONE)
