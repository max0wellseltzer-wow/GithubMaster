"""The gentle models' own tests. No network, no tokens: the live harness is run against a stand-in for the bench's
launcher. What is covered: the selftest; one model twice gives the same numbers; the verdict three ways (LESS,
SAME as noise, MORE) and without runs; kept readings read back, and NOT MEASURED without them; `live` keeps the
arms it did not run; the repair job fails as laid, passes when mended, fails when the seen test is edited; the
read-cap hook cuts a limit, keeps a smaller one, and says nothing on input it cannot read; unknown names exit 2; a session the
API cut short is kept, marked, shown as a count and left out of the means;
the burst tool writes every edit and runs the command, and writes nothing when one block does not match once."""
import json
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
    assert "GENTLE HOLDS: 14 models" in capsys.readouterr().out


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


def test_verdict_without_runs():
    assert gentleGHM.judge({"urgent": 100, "gentle": 99.5})["verdict"] == "SAME"
    assert gentleGHM.judge({"urgent": 100, "gentle": 60})["verdict"] == "LESS"
    assert gentleGHM.judge({"urgent": 100, "gentle": 160})["verdict"] == "MORE"


def pretend(price):
    """A launcher that spends nothing: each call costs `price(the dials it was given)`, with every measure the
    harness reads. The cost comes from the dials, not from the order: six calls run at once."""
    def ask(folder, question, model, **dials):
        return {"cost": price(dials), "tokens": 100, "seconds": 2, "session": "s-1",
                "usage": {"in": 1, "out": 50, "cache_read": 40, "cache_write": 9, "thinking": 5, "turns": 3,
                          "tool_calls": 2, "api_ms": 1000}}
    return ask


def test_live_readings_are_kept_and_read_back(tmp_path, monkeypatch):
    monkeypatch.setattr(gentleGHM, "READINGS", tmp_path / "readings.json")
    assert gentleGHM.result("effort")[1]["verdict"] == "NOT MEASURED"
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(lambda dials: {"max": 0.006, "xhigh": 0.005, "high": 0.004, "medium": 0.003, "low": 0.002}[
        (dials["settings"] or {}).get("effortLevel") or dials["env"]["CLAUDE_CODE_EFFORT_LEVEL"]]))
    kept = gentleGHM.measure("effort", 4, "stand-in")
    assert {arm: len(rows) for arm, rows in kept["arms"].items()} == dict.fromkeys(gentleGHM.load("effort").ARMS, 4)
    module, got = gentleGHM.result("effort")
    assert (got["urgent"], got["gentle"], got["verdict"]) == (4.0, 2.0, "LESS")
    assert "passed 0 of 4" in gentleGHM.page("effort", module, got)       # the stand-in mends nothing
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(lambda dials: 0.009))
    kept = gentleGHM.measure("effort", 2, "stand-in", only=["low effort"])
    assert len(kept["arms"]["high effort"]) == 4 and [row["cost"] for row in kept["arms"]["low effort"]] == [0.009, 0.009]
    assert "4 runs against 2" in gentleGHM.result("effort")[1]["unit"]         # both counts are said, not one for both


def test_arms_that_are_not_alike_get_no_verdict(tmp_path, monkeypatch):
    """Readings from two models, or cost where one arm passed and the other did not, are shown and not judged."""
    monkeypatch.setattr(gentleGHM, "READINGS", tmp_path / "readings.json")
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(lambda dials: 0.002))
    gentleGHM.measure("effort", 4, "one-model")
    kept = gentleGHM.measure("effort", 4, "another-model", only=["low effort"])
    got = gentleGHM.result("effort")[1]
    assert got["verdict"].startswith("NOT COMPARABLE") and "different models" in got["verdict"] and "chance" not in got
    assert "another-model and one-model" in got["unit"]
    for row in kept["arms"]["low effort"]:
        row.update(model="one-model", passed=True)
    gentleGHM.READINGS.write_text(gentleGHM.json.dumps({"effort": kept}), encoding="utf-8")
    assert "different share" in gentleGHM.result("effort")[1]["verdict"]


def test_two_sittings_are_one_reading(tmp_path, monkeypatch):
    monkeypatch.setattr(gentleGHM, "READINGS", tmp_path / "readings.json")
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(lambda dials: 0.002 if dials.get("session") else 0.001))
    monkeypatch.setattr(gentleGHM.bench, "forget_session", lambda session: None)
    monkeypatch.setattr(gentleGHM.time, "sleep", lambda seconds: None)
    row = gentleGHM.measure("pause", 1, "stand-in", only=["two sittings, 1 min apart"])["arms"]["two sittings, 1 min apart"][0]
    assert (round(row["cost"], 6), row["out"], row["second_read"], row["second_write"]) == (0.003, 100, 40, 9)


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
])
def test_the_burst_tool_writes_nothing_on_a_bad_block(tmp_path, blocks, said):
    (tmp_path / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    done = burst(tmp_path, blocks, "echo ran")
    assert done.returncode == 2 and said in done.stdout and "ran" not in done.stdout.replace("ran over", "")
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "one\ntwo\n"


def test_a_session_the_api_cut_short_is_kept_marked_and_not_counted(tmp_path, monkeypatch):
    def cut(folder, question, model, **dials):
        got = pretend(lambda dials: 0.001)(folder, question, model, **dials)
        got["usage"].update(stop="api_error", api_error="usage limit")
        return got
    monkeypatch.setattr(gentleGHM, "READINGS", tmp_path / "readings.json")
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", cut)
    arms = gentleGHM.measure("cap", 2, "stand-in")["arms"]
    assert {row["cut"] for rows in arms.values() for row in rows} == {"usage limit"} and set(map(len, arms.values())) == {2}
    module, got = gentleGHM.result("cap")
    assert got["verdict"] == "NOT MEASURED"
    assert "2 cut short by the API, kept and not counted (usage limit)" in gentleGHM.page("cap", module, got)


def test_rest_leaves_out_a_commit_with_no_parent():
    """The edge of a shallow clone lists the whole tree as changed; counting it adds every file to both ways."""
    said = "@100 aaa\n\na.py\nb.py\n@50\n\na.py\nb.py\nc.py\nd.py\n"
    assert gentleGHM.load("rest").changes(said=said) == {"a.py": [100], "b.py": [100]}
