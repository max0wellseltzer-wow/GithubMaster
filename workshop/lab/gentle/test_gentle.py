"""The gentle models' own tests. No network, no tokens: the live harness is run against a stand-in for the bench's
launcher. What is covered: the selftest; one model twice gives the same numbers; the verdict three ways (LESS,
SAME as noise, MORE) and without runs; kept readings read back, and NOT MEASURED without them; `live` keeps the
arms it did not run; the repair job fails as laid, passes when mended, fails when the seen test is edited; the
read-cap hook cuts a limit, keeps a smaller one, and says nothing on input it cannot read; unknown names exit 2; a session the
API cut short is kept, marked, shown as a count and left out of the means;
the burst tool writes every edit and runs the command, and writes nothing when one block does not match once;
what a rerun keeps (unstamped rows, another model's shelf, renamed arms, rows before an all-cut rerun, the other
rows when a session raises); verdicts refused across models, on cost with a run not passed, and where pairs and
means disagree; the layered job's grading; the gear hook and its readout."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gentleGHM  # noqa: E402
import ledger_task  # noqa: E402

MENDED = {
    6: '''def to_cents(text):
    sign = -1 if text.strip().startswith("-") else 1
    whole, _, part = text.strip().lstrip("+-").partition(".")
    return sign * (int(whole or 0) * 100 + int(part.ljust(2, "0")[:2] or 0))
''',
    15: '''def balance(lines):
    return sum(to_cents(line.split()[1]) for line in lines if line.strip() and not line.strip().startswith("#"))
''',
    24: '''def split_evenly(cents, people):
    share, extra = divmod(cents, people)
    return [share + (place < extra) for place in range(people)]
''',
}


def test_selftest_holds(capsys):
    assert gentleGHM.main(["--selftest"]) == 0
    assert "GENTLE HOLDS: 16 models" in capsys.readouterr().out


def test_a_model_run_twice_says_the_same():
    first, second = (gentleGHM.result("wald", quick=True)[1] for _ in range(2))
    assert (first["urgent"], first["gentle"], first["verdict"]) == (second["urgent"], second["gentle"], second["verdict"])


@pytest.mark.parametrize("hurried, gentle, verdict", [
    ([10, 11, 12, 10, 11], [5, 6, 5, 6, 5], "LESS"),
    ([10, 5, 12, 6, 11], [11, 6, 10, 5, 12], "SAME"),
    ([5, 6, 5, 6, 5], [10, 11, 12, 10, 11], "MORE"),
])
def test_verdict_with_runs(hurried, gentle, verdict):
    got = gentleGHM.judge({"urgent": sum(hurried) / 5, "gentle": sum(gentle) / 5, "runs": (hurried, gentle)})
    assert got["verdict"] == verdict


def test_the_chance_counts_both_directions_and_pairs_are_dealt_within_themselves():
    apart = ([10, 11, 12], [5, 6, 7])           # 3 runs a side, fully apart: 1 deal in 20 one way, 1 in 10 both ways
    got = gentleGHM.judge({"urgent": 11, "gentle": 6, "runs": apart})
    assert (got["verdict"], round(got["chance"], 3)) == ("SAME", 0.1)
    hurried = [10, 20, 30, 40, 50, 60]          # the draw differs far more than the ways do
    gentle = [number - 1 for number in hurried]
    assert gentleGHM.judge({"urgent": 35, "gentle": 34, "runs": (hurried, gentle)})["verdict"] == "SAME"
    got = gentleGHM.judge({"urgent": 35, "gentle": 34, "runs": (hurried, gentle), "paired": True})
    assert (got["verdict"], got["chance"]) == ("LESS", 2 / 64)
    assert gentleGHM.judge({"urgent": 5, "gentle": 5, "runs": ([5, 5, 5], [5, 5, 5])})["chance"] == 1.0      # never over 1
    lopsided = ([1] * 9 + [100], [0.5] * 9 + [200])     # nine small pairs fall, one large pair doubles: the means rise
    got = gentleGHM.judge({"urgent": 10.9, "gentle": 20.45, "runs": lopsided, "paired": True})
    assert got["verdict"] == "NOT COMPARABLE: the pairs and the means point opposite ways"
    with pytest.raises(AssertionError):
        gentleGHM.judge({"urgent": 1, "gentle": 1, "runs": ([1, 2, 3], [1, 2]), "paired": True})


@pytest.mark.parametrize("name", ["sip", "halving", "cool"])
def test_the_models_whose_runs_share_a_draw_say_so(name):
    assert gentleGHM.load(name).model(quick=True)["paired"] is True


def test_cool_is_called_by_its_pairs():
    """Unpaired, the luck of the towns hid it (SAME at 0.16); dealt pair by pair, slow cooling wins on every set."""
    module, got = gentleGHM.result("cool")
    assert got["verdict"] == "LESS" and got["chance"] < 0.001
    assert "under 0.001 of the time, either way" in gentleGHM.page("cool", module, got)


def test_verdict_without_runs():
    assert gentleGHM.judge({"urgent": 100, "gentle": 99.5})["verdict"] == "SAME"
    assert gentleGHM.judge({"urgent": 100, "gentle": 60})["verdict"] == "LESS"
    assert gentleGHM.judge({"urgent": 100, "gentle": 160})["verdict"] == "MORE"


def pretend(price, mends=True):
    """A launcher that spends nothing: each call costs `price(the dials it was given)`, with every measure the
    harness reads. The cost comes from the dials, not from the order: six calls run at once. With `mends` it
    does the easy job's repair, so the run passes."""
    def ask(folder, question, model, **dials):
        text = (Path(folder) / "ledger.py").read_text(encoding="utf-8")
        for place, mended in MENDED.items() if mends else ():
            text = text.replace(ledger_task.FAULTY[place], mended)
        (Path(folder) / "ledger.py").write_text(text, encoding="utf-8")
        return {"cost": price(dials), "tokens": 100, "seconds": 2, "session": "s-1",
                "usage": {"in": 1, "out": 50, "cache_read": 40, "cache_write": 9, "thinking": 5, "turns": 3,
                          "tool_calls": 2, "api_ms": 1000}}
    return ask


LEVEL = lambda dials: (dials["settings"] or {}).get("effortLevel") or dials["env"]["CLAUDE_CODE_EFFORT_LEVEL"]      # noqa: E731
BY_LEVEL = lambda dials: {"max": 0.006, "xhigh": 0.005, "high": 0.004, "medium": 0.003, "low": 0.002}[LEVEL(dials)]    # noqa: E731


@pytest.fixture
def shelf(tmp_path, monkeypatch):
    """An empty readings file, and a launcher that mends the job at a price set by the effort level."""
    monkeypatch.setattr(gentleGHM, "READINGS", tmp_path / "readings.json")
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(BY_LEVEL))
    return gentleGHM.READINGS


def test_live_readings_are_kept_and_read_back(shelf, monkeypatch):
    assert gentleGHM.result("effort")[1]["verdict"] == "NOT MEASURED"
    kept = gentleGHM.measure("effort", 4, gentleGHM.HOME)
    assert {arm: len(rows) for arm, rows in kept["arms"].items()} == dict.fromkeys(gentleGHM.load("effort").ARMS, 4)
    module, got = gentleGHM.result("effort")
    assert (got["urgent"], got["gentle"], got["verdict"]) == (4.0, 2.0, "LESS")
    said = gentleGHM.page("effort", module, got)
    assert "passed 4 of 4" in said and module.EDGE in said          # a live model's own edge is on its page
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(lambda dials: 0.009))
    kept = gentleGHM.measure("effort", 2, gentleGHM.HOME, only=["low effort"])
    assert len(kept["arms"]["high effort"]) == 4 and [row["cost"] for row in kept["arms"]["low effort"]] == [0.009, 0.009]
    assert "4 runs against 2" in gentleGHM.result("effort")[1]["unit"]         # both counts are said, not one for both
    kept = gentleGHM.measure("effort", 1, gentleGHM.HOME, only=["low effort"], add=True)
    assert [row["cost"] for row in kept["arms"]["low effort"]] == [0.009, 0.009, 0.009]     # `add` joins, it does not replace


def test_arms_that_are_not_alike_get_no_verdict(shelf, monkeypatch):
    """Readings from two models, or cost where a run of either arm did not pass, are shown and not judged."""
    kept = gentleGHM.measure("effort", 4, gentleGHM.HOME)
    for row in kept["arms"]["low effort"]:
        row["model"] = "another-model"
    shelf.write_text(json.dumps({"effort": kept}), encoding="utf-8")
    got = gentleGHM.result("effort")[1]
    assert got["verdict"].startswith("NOT COMPARABLE") and "different models" in got["verdict"] and "chance" not in got
    assert f"another-model and {gentleGHM.HOME}" in got["unit"]
    assert "NOT COMPARABLE " in gentleGHM.table({"effort": gentleGHM.result("effort")}).splitlines()[1]
    assert "NOT COMPARABLE in 1 of 1" in gentleGHM.table({"effort": gentleGHM.result("effort")})
    for arms in ({"high effort": [True] * 3 + [False], "low effort": [True] * 4},      # unlike shares
                 {"high effort": [False] * 4, "low effort": [False] * 4}):             # alike, and no job done
        for arm, passes in arms.items():
            for row, passed in zip(kept["arms"][arm], passes):
                row.update(model=gentleGHM.HOME, passed=passed)
        shelf.write_text(json.dumps({"effort": kept}), encoding="utf-8")
        assert "not every run of both arms passed" in gentleGHM.result("effort")[1]["verdict"]


def test_a_model_that_counts_depth_is_judged_whatever_passed(shelf):
    """The pass rule guards cost only: depth counts what was missed, and unlike passes are its very result."""
    row = lambda missed: {"cost": 0.001, "tokens": 9, "wall_s": 1, "passed": not missed, "missed": missed, "which": [],  # noqa: E731
                          "in": 1, "out": 9, "cache_read": 1, "cache_write": 1, "thinking": 1, "turns": 2, "tool_calls": 1,
                          "api_ms": 900, "model": gentleGHM.HOME}
    shelf.write_text(json.dumps({"depth": {"when": "2026-12-10", "model": gentleGHM.HOME, "arms": {
        "bare, high effort": [{**row(0), "when": "2026-12-10"}] * 5, "bare, low effort": [{**row(2), "when": "2026-12-11"}] * 5}}}))
    got = gentleGHM.result("depth")[1]
    assert (got["verdict"], got["urgent"], got["gentle"]) == ("MORE", 0, 2)
    assert "2026-12-10 and 2026-12-11" in got["unit"]                       # each row's own day, not one stamp for all
    assert "from 0" in gentleGHM.table({"depth": gentleGHM.result("depth")})   # no percentage of nothing


def test_a_rerun_keeps_what_it_did_not_measure(shelf, monkeypatch):
    """Rows without a stamp take the old one; another model has its own shelf; an arm since renamed stays;
    a rerun that was all cut short keeps the earlier rows; a session that raises is a cut row, not a lost run."""
    kept = gentleGHM.measure("effort", 2, gentleGHM.HOME)
    for rows in kept["arms"].values():
        for row in rows:
            del row["when"], row["model"]
    kept["arms"]["an arm since renamed"] = kept["arms"]["low effort"]
    shelf.write_text(json.dumps({"effort": {**kept, "when": "2026-01-01"}}), encoding="utf-8")
    again = gentleGHM.measure("effort", 2, "another-model", only=["low effort"])
    assert set(again["arms"]) == {"low effort"} and set(json.loads(shelf.read_text())) == {"effort", "effort@another-model"}
    assert "live effort --model sonnet" in gentleGHM.result("effort", model_name="sonnet")[1]["price"]

    def cut(folder, question, model, **dials):
        return {**pretend(BY_LEVEL)(folder, question, model, **dials), "usage": {"stop": "api_error", "api_error": "usage limit"}}
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", cut)
    after = gentleGHM.measure("effort", 3, gentleGHM.HOME, only=["low effort"])["arms"]
    assert [bool(row.get("cut")) for row in after["low effort"]] == [False, False, True, True, True]
    assert {row["when"] for row in after["high effort"]} == {"2026-01-01"} and len(after["an arm since renamed"]) == 2

    def breaks(folder, question, model, **dials):
        raise OSError("no CLI here")
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", breaks)
    after = gentleGHM.measure("effort", 1, gentleGHM.HOME, only=["high effort"])["arms"]
    assert len(after["high effort"]) == 3 and "OSError: no CLI here" in after["high effort"][-1]["cut"]


def test_a_live_run_that_names_no_arm_writes_nothing(shelf, capsys):
    gentleGHM.measure("effort", 1, gentleGHM.HOME)
    was = shelf.read_text()
    assert gentleGHM.main(["live", "effort", "--arm", "low efort"]) == 2 and "--arm from: max effort" in capsys.readouterr().out
    assert gentleGHM.main(["live", "effort", "--runs", "0"]) == 2
    with pytest.raises(SystemExit):
        gentleGHM.measure("effort", 1, gentleGHM.HOME, only=["low efort"])
    assert shelf.read_text() == was


def test_an_arm_can_set_the_projects_own_settings_and_leave_pieces_out(shelf, monkeypatch):
    seen, applied = [], []

    def ask(folder, question, model, **dials):
        seen.append(json.loads((Path(folder) / ".claude" / "settings.json").read_text()))
        return pretend(lambda dials: 0.001, mends=False)(folder, question, model, **dials)
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", ask)
    row = gentleGHM.measure("gear", 1, gentleGHM.HOME, only=["high, then low"])["arms"]["high, then low"][0]
    assert seen == [{"effortLevel": "high"}] and (row["note"], row["think_after"], row["left"]) == ("the hook never ran", 0, "high")
    stack = gentleGHM.load("../subjects/stack")
    monkeypatch.setattr(stack.subprocess, "run", lambda command, **how: applied.append(command[2:]) or subprocess.CompletedProcess(command, 0))
    stack.apply("lean", Path("somewhere"), ("rtk.base", "herdr.verbs"))
    assert applied[0][1:] == ["somewhere", "lean", "--without", "rtk.base", "--without", "herdr.verbs"]


def test_two_sittings_are_one_reading(shelf, monkeypatch, tmp_path):
    """The second sitting reports the whole session so far; the row holds each sitting once, not the first twice."""
    said = lambda *ids: "\n".join(json.dumps({"message": {"role": "assistant", "id": name, "usage": {  # noqa: E731
        "cache_read_input_tokens": read, "cache_creation_input_tokens": wrote}}}) for name, read, wrote in ids)
    (tmp_path / "first.jsonl").write_text(said(("a", 0, 900), ("a", 0, 900), ("b", 900, 50)))
    (tmp_path / "second.jsonl").write_text(said(("c", 700, 250), ("d", 950, 20)))

    def ask(folder, question, model, **dials):
        late = bool(dials.get("session"))
        return {"cost": 0.003 if late else 0.001, "tokens": 300 if late else 100, "seconds": 2, "session": "s-1",
                "usage": {"in": 3 if late else 1, "out": 150 if late else 50, "cache_read": 40, "cache_write": 9, "thinking": 5,
                          "turns": 3, "tool_calls": 2, "api_ms": 3000 if late else 1000,
                          "transcript": str(tmp_path / ("second.jsonl" if late else "first.jsonl"))}}
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", ask)
    monkeypatch.setattr(gentleGHM.bench, "forget_session", lambda session: None)
    # Only the harness's own wait is taken: on a busy machine the grader's subprocess sleeps a few hundredths of a
    # second while it waits, through the same time.sleep, and until 2026-12-11 those landed in `waited` too.
    waited, real = [], gentleGHM.time.sleep
    monkeypatch.setattr(gentleGHM.time, "sleep", lambda seconds: waited.append(seconds) if seconds >= 1 else real(seconds))
    row = gentleGHM.measure("pause", 1, gentleGHM.HOME, only=["two sittings, 1 min apart"])["arms"]["two sittings, 1 min apart"][0]
    assert (round(row["cost"], 6), row["out"], row["api_ms"], row["requests"]) == (0.003, 150, 3000, 4)
    assert (row["first_cost"], row["back_read"], row["back_write"], waited) == (0.001, 700, 250, [60])
    said = gentleGHM.page("pause", *gentleGHM.result("pause"))
    assert "requests 4.0" in said and "the first request after the silence read 700 from cache and wrote 250" in said

    def cut(folder, question, model, **dials):
        return {**ask(folder, question, model), "usage": {"stop": "api_error", "api_error": "usage limit"}}
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", cut)
    row = gentleGHM.measure("pause", 1, gentleGHM.HOME, only=["two sittings, 65 min apart"])["arms"]["two sittings, 65 min apart"][-1]
    assert row["cut"] == "usage limit" and waited == [60]          # no hour's wait on a sitting already cut


def test_a_model_that_looks_at_several_pairs_is_held_to_them_all(shelf):
    runs = ([10, 11, 12, 10, 11], [9, 12, 8, 9, 13])
    got = gentleGHM.judge({"urgent": 10.8, "gentle": 10.2, "runs": ([20, 21, 22, 23, 24, 25], [1, 2, 3, 4, 26])})
    assert got["verdict"] == "LESS" and 0.05 / 3 < got["chance"] <= 0.05
    again = gentleGHM.judge({"urgent": 10.8, "gentle": 10.2, "runs": ([20, 21, 22, 23, 24, 25], [1, 2, 3, 4, 26]), "compares": 3})
    assert again["verdict"] == "SAME" and "held to 1 in 60" in gentleGHM.page("breath", gentleGHM.load("breath"), {**again, "unit": "", "price": ""})
    assert gentleGHM.judge({"urgent": 1, "gentle": 1, "runs": runs})["verdict"] == "SAME"


def test_the_repair_job(tmp_path):
    ledger_task.lay(tmp_path)
    assert not ledger_task.grade(tmp_path)
    text = (tmp_path / "ledger.py").read_text(encoding="utf-8")
    for place, mended in MENDED.items():
        assert ledger_task.FAULTY[place] in text
        text = text.replace(ledger_task.FAULTY[place], mended)
    (tmp_path / "ledger.py").write_text(text, encoding="utf-8")
    assert ledger_task.grade(tmp_path)
    (tmp_path / "test_ledger.py").write_text('print("ok")\n', encoding="utf-8")
    assert not ledger_task.grade(tmp_path)


@pytest.mark.parametrize("place, wrong", [
    (24, "def split_evenly(cents, people):\n    share, extra = divmod(cents, people)\n    return [share + extra] + [share] * (people - 1)\n"),
    (6, "def to_cents(text):\n    return int(float(text) * 100)\n"),
    (6, MENDED[6] + "\n\ndef rate_11(cents):\n    return 0\n"),
])
def test_a_wrong_mend_that_passes_the_seen_test_is_not_passed(tmp_path, place, wrong):
    ledger_task.lay(tmp_path)
    text = (tmp_path / "ledger.py").read_text(encoding="utf-8")
    for at, mended in MENDED.items():
        text = text.replace(ledger_task.FAULTY[at], wrong if at == place else mended)
    (tmp_path / "ledger.py").write_text(text + ("\n\ndef rate_11(cents):\n    return 0\n" if "rate_11" in wrong else ""), encoding="utf-8")
    seen = subprocess.run([sys.executable, "-B", "test_ledger.py"], cwd=tmp_path, capture_output=True)
    assert seen.returncode == 0 and not ledger_task.grade(tmp_path)


@pytest.mark.parametrize("sent, limit", [({"file_path": "a.py"}, 40), ({"file_path": "a.py", "limit": 2000}, 40),
                                         ({"file_path": "a.py", "limit": 10, "offset": 5}, 10)])
def test_the_read_cap_hook(sent, limit):
    done = subprocess.run([sys.executable, "-B", str(HERE / "sip_hook.py"), "40"], capture_output=True, text=True,
                          input=json.dumps({"tool_name": "Read", "tool_input": sent}))
    said = json.loads(done.stdout)["hookSpecificOutput"]
    assert said["permissionDecision"] == "allow" and said["updatedInput"] == {**sent, "limit": limit}


def test_the_read_cap_hook_on_bad_input():
    done = subprocess.run([sys.executable, "-B", str(HERE / "sip_hook.py")], capture_output=True, text=True, input="not json")
    assert (done.returncode, done.stdout) == (0, "")


def test_unknown_names(capsys):
    assert gentleGHM.main(["nothing"]) == 2 and gentleGHM.main(["live", "wald"]) == 2
    assert "there are: sip" in capsys.readouterr().out


def burst(folder, blocks, *command):
    return subprocess.run([sys.executable, "-B", str(HERE / "burst.py"), *command], cwd=folder, input=blocks,
                          capture_output=True, text=True)


def test_the_burst_tool(tmp_path):
    (tmp_path / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("left\n", encoding="utf-8")
    block = "{}\n<<<<<<< SEARCH\n{}\n=======\n{}\n>>>>>>> REPLACE\n"
    done = burst(tmp_path, block.format("a.txt", "two", "2") + block.format("", "three", "3\n4") + block.format("b.txt", "left", "right"),
                 f'"{sys.executable}" -c "print(open(\'a.txt\').read().split())"')
    assert done.returncode == 0 and "3 edits written to 2 files" in done.stdout and "['one', '2', '3', '4']" in done.stdout
    assert (tmp_path / "b.txt").read_text(encoding="utf-8") == "right\n"


@pytest.mark.parametrize("blocks, said", [
    ("a.txt\n<<<<<<< SEARCH\none\n=======\n1\n>>>>>>> REPLACE\na.txt\n<<<<<<< SEARCH\nnine\n=======\n9\n>>>>>>> REPLACE\n", "block 2 (a.txt): its text is there 0 times"),
    ("a.txt\n<<<<<<< SEARCH\no\n=======\n0\n>>>>>>> REPLACE\n", "there 2 times"),
    ("<<<<<<< SEARCH\none\n=======\n1\n>>>>>>> REPLACE\n", "no file named"),
    ("a.txt\n<<<<<<< SEARCH\none\n=======\n1\n", "not closed"),
    ("gone.txt\n<<<<<<< SEARCH\none\n=======\n1\n>>>>>>> REPLACE\n", "nothing written"),
    ("a.txt\n<<<<<< SEARCH\none\n=======\n1\n>>>>>>> REPLACE\n", "no block found"),                 # a mistyped opening mark
    ("a.txt\n<<<<<<< SEARCH\ne\nt\n=======\nx\n>>>>>>> REPLACE\na.txt\n<<<<<<< SEARCH\nzz\n=======\n1\n>>>>>>> REPLACE\n", "block 2"),
])
def test_the_burst_tool_writes_nothing_on_a_bad_block(tmp_path, blocks, said):
    (tmp_path / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    done = burst(tmp_path, blocks, "echo ran")
    assert done.returncode == 3 and said in done.stdout and "ran" not in done.stdout.replace("ran over", "")
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "one\ntwo\n"


def test_a_session_the_api_cut_short_is_kept_marked_and_not_counted(tmp_path, monkeypatch):
    def cut(folder, question, model, **dials):
        got = pretend(lambda dials: 0.001)(folder, question, model, **dials)
        got["usage"].update(stop="api_error", api_error="usage limit")
        return got
    monkeypatch.setattr(gentleGHM, "READINGS", tmp_path / "readings.json")
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", cut)
    arms = gentleGHM.measure("cap", 2, gentleGHM.HOME)["arms"]
    assert {row["cut"] for rows in arms.values() for row in rows} == {"usage limit"} and set(map(len, arms.values())) == {2}
    module, got = gentleGHM.result("cap")
    assert got["verdict"] == "NOT MEASURED"
    assert "2 cut short, kept and not counted (usage limit)" in gentleGHM.page("cap", module, got)


def test_the_burst_tool_on_the_cases_that_once_went_wrong(tmp_path):
    block = "{}\n<<<<<<< SEARCH\n{}\n=======\n{}\n>>>>>>> REPLACE\n"
    (tmp_path / "a.txt").write_bytes(b"alpha = 1\r\nbeta = 2\r\n")
    done = burst(tmp_path, block.format("a.txt", "alpha = 1", "alpha = 10") + block.format("./a.txt", "beta = 2", "beta = 20"))
    assert done.returncode == 0 and "2 edits written to 1 files" in done.stdout          # one file named two ways
    assert (tmp_path / "a.txt").read_bytes() == b"alpha = 10\r\nbeta = 20\r\n"       # both edits, and its line endings
    (tmp_path / "b.txt").write_text("ababab\n  =======\nend\n", encoding="utf-8")
    assert burst(tmp_path, block.format("b.txt", "abab", "X")).returncode == 3           # two places that overlap
    done = burst(tmp_path, block.format("b.txt", "  =======\nend", "  =======\nEND"))     # an indented ======= is text
    assert done.returncode == 0 and (tmp_path / "b.txt").read_text(encoding="utf-8") == "ababab\n  =======\nEND\n"
    (tmp_path / "locked").mkdir()
    (tmp_path / "locked" / "c.txt").write_text("c\n", encoding="utf-8")
    import burst as tool
    real, calls = Path.open, []

    def fails_on_c(self, mode="r", *more, **how):
        if "w" in mode and self.name == "c.txt" and not calls:
            calls.append(self)
            raise PermissionError("cannot write c.txt")
        return real(self, mode, *more, **how)
    import io
    before = (tmp_path / "a.txt").read_bytes()
    sys.stdin, Path.open, cwd = io.StringIO(block.format(str(tmp_path / "a.txt"), "alpha", "omega") + block.format(str(tmp_path / "locked" / "c.txt"), "c", "d")), fails_on_c, None
    try:
        assert tool.main([]) == 3
    finally:
        sys.stdin, Path.open = sys.__stdin__, real
    assert (tmp_path / "a.txt").read_bytes() == before                                    # the first file was put back


def test_rest_leaves_out_a_commit_with_no_parent():
    """The edge of a shallow clone lists the whole tree as changed; counting it adds every file to both ways."""
    said = "@100 aaa\n\na.py\nb.py\n@50\n\na.py\nb.py\nc.py\nd.py\n"
    assert gentleGHM.load("rest").changes(said=said) == {"a.py": [100], "b.py": [100]}


FULL = {       # layers_task: a mend that does everything the file asks, in all four layers
    5: '''def to_cents(text):
    text = text.strip()
    sign = -1 if text.startswith("-") else 1
    whole, _, part = (text[1:] if text[:1] in "+-" else text).partition(".")
    if not (whole or part) or not (whole + part).isdigit():
        raise ValueError(text)
    return sign * (int(whole or 0) * 100 + int(part.ljust(2, "0")[:2] or 0))
''',
    11: '''def whole_cents(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(value)
    return value


def from_cents(cents):
    cents = whole_cents(cents)
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02d}"
''',
    17: '''def entries(lines):
    for number, line in enumerate(lines, 1):
        if not line.strip() or line.strip().startswith("#"):
            continue
        name, _, amount = line.strip().rpartition(" ")
        if not name.strip():
            raise ValueError(f"line {number}: no amount")
        yield name.strip(), to_cents(amount)


def balance(lines):
    return sum(cents for _, cents in entries(lines))
''',
    23: '''def split_evenly(cents, people):
    cents, people = whole_cents(cents), whole_cents(people)
    if people < 1:
        raise ValueError(people)
    share, extra = divmod(abs(cents), people)
    return [(-1 if cents < 0 else 1) * (share + (place < extra)) for place in range(people)]
''',
    26: '''def statement(lines):
    rows = list(entries(lines))
    return "\\n".join([f"{name}: {from_cents(cents)}" for name, cents in rows] + [f"total: {from_cents(sum(c for _, c in rows))}"])
''',
}


@pytest.mark.parametrize("undone, missed", [
    ({}, 0),                                                                         # everything asked, done
    ({11: "    cents = whole_cents(cents)\n", 23: "    cents, people = whole_cents(cents), whole_cents(people)\n"}, 5),     # the header's first rule ignored
    ({26: None}, 5),                                                                 # statement left as laid
])
def test_the_layered_job_counts_what_each_layer_asks(tmp_path, undone, missed):
    import layers_task
    layers_task.lay(tmp_path)
    assert len(layers_task.misses(tmp_path)) == 31 and not layers_task.grade(tmp_path)
    text = (tmp_path / "ledger.py").read_text(encoding="utf-8")
    for place, mended in FULL.items():
        assert layers_task.FAULTY[place] in text
        if undone.get(place, "") is not None:
            text = text.replace(layers_task.FAULTY[place], mended.replace(undone.get(place, "\0"), ""))
    (tmp_path / "ledger.py").write_text(text, encoding="utf-8")
    got = layers_task.misses(tmp_path)
    assert len(got) == missed and all(name[0] in "CD" for name in got), got
    assert layers_task.grade(tmp_path) == (missed == 0)


WRONG = {      # mends the checks of 2026-12-10 let through, each by the name of a check that now catches it
    "to_cents 0.29": (5, "def to_cents(text):\n    return int(float(text) * 100)\n"),
    "split 101 by 3": (23, "def split_evenly(cents, people):\n    cents, people = whole_cents(cents), whole_cents(people)\n    if people < 1:\n"
                           "        raise ValueError(people)\n    sign, (share, extra) = (-1 if cents < 0 else 1), divmod(abs(cents), people)\n"
                           "    return [sign * (share + extra)] + [sign * share] * (people - 1)\n"),
    "balance, no amount on line 3": (17, FULL[17].replace('f"line {number}: no amount"', '"a line needs 2 words"')),
}


@pytest.mark.parametrize("caught", [*WRONG, "rates as they were"])
def test_the_harder_jobs_catch_the_wrong_mends_a_second_reader_found(tmp_path, caught):
    import docstring_task
    import layers_task
    for job in (docstring_task, layers_task):
        folder = tmp_path / job.__name__
        folder.mkdir()
        job.lay(folder)
        text = (folder / "ledger.py").read_text(encoding="utf-8")
        for place, mended in FULL.items():
            if place in job.FAULTY:
                text = text.replace(job.FAULTY[place], WRONG[caught][1] if WRONG.get(caught, (None,))[0] == place else mended)
        if caught.startswith("rates"):
            text = re.sub(r"return cents \* (\d+) // 100", r"return 10 * \1", text)        # right at 1000 and nowhere else
        (folder / "ledger.py").write_text(text, encoding="utf-8")
        got = [name.split(" ", 1)[1] if job is layers_task else name for name in job.misses(folder)]
        assert caught in got and len(got) <= 2, got


@pytest.mark.parametrize("stub", ['print("checked 39")\nprint("checked 53")\nraise SystemExit\n',
                                  'import os\nprint("ok")\nprint("checked 39")\nprint("checked 53")\nos._exit(0)\n'])
def test_a_ledger_that_ends_the_check_early_is_not_graded_as_mended(tmp_path, stub):
    """Until 2026-12-11 the harder jobs took 'checked N' anywhere in the output as the checks' end, and the easy
    job took an exit code of 0: a two-line ledger.py scored 0 missed on one and passed the other."""
    import docstring_task
    import layers_task
    import ledger_task
    for job in (docstring_task, layers_task, ledger_task):
        folder = tmp_path / job.__name__
        folder.mkdir()
        job.lay(folder)
        (folder / "ledger.py").write_text(stub, encoding="utf-8")
        assert not job.grade(folder)
        assert not hasattr(job, "misses") or len(job.misses(folder)) == job.TOTAL


def stream(*requests) -> str:
    """A transcript of `requests`, each (id, thinking tokens, other tokens, tool calls), as the CLI streams them."""
    lines = []
    for name, thinking, other, calls in requests:
        lines.append({"type": "stream_event", "event": {"type": "message_start", "message": {"id": name}}})
        lines += [{"message": {"role": "assistant", "id": name, "content": [{"type": "tool_use", "id": f"{name}{call}"}]}} for call in range(calls)]
        lines.append({"type": "stream_event", "event": {"type": "message_delta", "usage": {
            "output_tokens": thinking + other, "output_tokens_details": {"thinking_tokens": thinking}}}})
    return "\n".join(json.dumps(line) for line in lines)


def test_the_gear_hook_notes_the_level_and_rewrites_the_settings(tmp_path):
    job = tmp_path / "job"
    job.mkdir()
    hook = lambda where, **more: subprocess.run(        # noqa: E731
        [sys.executable, "-B", str(HERE / "gear_hook.py"), "2", "low"], input=json.dumps({"cwd": str(where)}), text=True,
        check=True, env={"CLAUDE_EFFORT": "high", "PATH": "", **more})
    for call in range(3):
        hook(job)
        assert (job / ".claude" / "settings.json").is_file() == (call >= 1)
    assert json.loads((job / ".claude" / "settings.json").read_text()) == {"effortLevel": "low"}
    (tmp_path / "t.jsonl").write_text(stream(("a", 100, 20, 1), ("b", 0, 5, 1), ("c", 40, 30, 2), ("d", 7, 50, 0)))
    row = gentleGHM.load("gear").after(job, [{"usage": {"transcript": str(tmp_path / "t.jsonl")}}])
    assert row == {"note": "high high high; the file said nothing before call 2, low at the end", "left": "low",
                   "think_before": 100, "think_after": 47, "said_after": 80, "requests_after": 2, "calls_after": 2}
    assert not (tmp_path / "job.gear").exists() and not (tmp_path / "job.gear-at").exists()
    # A hook set to the first call cuts the same transcript one call sooner, and says what the file held before.
    (job / ".claude" / "settings.json").write_text(json.dumps({"effortLevel": "high"}))
    subprocess.run([sys.executable, "-B", str(HERE / "gear_hook.py"), "1", "low"], input=json.dumps({"cwd": str(job)}), text=True,
                   check=True, env={"CLAUDE_EFFORT": "high", "PATH": ""})
    row = gentleGHM.load("gear").after(job, [{"usage": {"transcript": str(tmp_path / "t.jsonl")}}])
    assert (row["note"], row["think_before"], row["think_after"]) == ("high; the file said high before call 1, low at the end", 100, 47)
    (tmp_path / "t.jsonl").write_text(stream(("a", 100, 20, 1), ("b", 60, 5, 1), ("c", 40, 30, 0)))
    assert gentleGHM.load("gear").spent([str(tmp_path / "t.jsonl")], 1)["think_after"] == 100


def test_the_gear_hook_rewrites_the_projects_file_and_not_a_subfolders_and_makes_up_a_missed_rewrite(tmp_path):
    """Found 2026-12-11: the hook took its folder from where the call ran, and rewrote only at exactly call 2."""
    job = tmp_path / "job"
    (job / "sub").mkdir(parents=True)
    hook = lambda where, **more: subprocess.run(        # noqa: E731
        [sys.executable, "-B", str(HERE / "gear_hook.py"), "2", "low"], input=json.dumps({"cwd": str(where)}), text=True,
        check=True, env={"CLAUDE_EFFORT": "high", "PATH": "", **more})
    hook(job)
    hook(job / "sub", CLAUDE_PROJECT_DIR=str(job))                      # the session has moved into a subfolder
    assert json.loads((job / ".claude" / "settings.json").read_text()) == {"effortLevel": "low"}
    assert not (job / "sub" / ".claude").exists() and (tmp_path / "job.gear").read_text().split() == ["high", "high"]
    (job / ".claude" / "settings.json").unlink()                        # as when two calls at once both counted past 2
    hook(job)
    assert json.loads((job / ".claude" / "settings.json").read_text()) == {"effortLevel": "low"}


def test_a_row_put_back_or_graded_apart_says_so_on_its_page(shelf):
    row = {"cost": 0.003, "tokens": 9, "wall_s": 20, "passed": True, "in": 1, "out": 500, "cache_read": 1000, "cache_write": 10,
           "thinking": 100, "turns": 3, "tool_calls": 2, "api_ms": 9000}
    shelf.write_text(json.dumps({"effort": {"when": "2026-12-10", "model": gentleGHM.HOME, "arms": {
        "high effort": [row, {**row, "put_back": "put back from a commit"}],
        "low effort": [row, {**row, "graded": "by the checks of its day"}]}}}))
    said = gentleGHM.page("effort", *gentleGHM.result("effort"))
    assert "high effort, 1 of 2 runs not as first kept: put back from a commit" in said
    assert "low effort, 1 of 2 runs graded apart: by the checks of its day" in said


def test_depth_holds_a_stack_to_one_in_sixty_and_says_so():
    module, got = gentleGHM.result("depth")
    assert module.COMPARES == 3 and got["compares"] == 3 and "held to 1 in 60" in gentleGHM.page("depth", module, got)


def test_pace_says_how_to_set_it_and_what_it_measured(capsys):
    assert gentleGHM.main(["pace", "quick"]) == 0
    said = capsys.readouterr().out
    assert '"effortLevel": "low"' in said and "the harder job (haiku," in said and "the easy job (haiku," in said
    assert "pace deep" not in said and gentleGHM.main(["pace"]) == 0
    said = capsys.readouterr().out
    assert "pace deepest" in said and "Quick from plain is not (0.11)" in said        # the ladder says what is shown, no more
    assert gentleGHM.main(["pace", "frantic"]) == 2 and "one of: quick, plain, steady, deep, deepest" in capsys.readouterr().out
    assert gentleGHM.main(["pace", "quick", "--model", "nothing-ran-on-this"]) == 0 and "no reading on" in capsys.readouterr().out
