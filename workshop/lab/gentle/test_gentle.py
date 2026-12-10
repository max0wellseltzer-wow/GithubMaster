"""The gentle models' own tests. No network, no tokens: the live harness is run against a stand-in for the bench's
launcher. What is covered: the selftest; one model twice gives the same numbers; the verdict three ways (LESS,
SAME as noise, MORE) and without runs; kept readings read back, and NOT MEASURED without them; `live` keeps the
arms it did not run; the repair job fails as laid, passes when mended, fails when the seen test is edited; the
read-cap hook cuts a limit, keeps a smaller one, and says nothing on input it cannot read; unknown names exit 2."""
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
    assert "GENTLE HOLDS: 13 models" in capsys.readouterr().out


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
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(lambda dials: {"high": 0.004, "medium": 0.003, "low": 0.002}[dials["settings"]["effortLevel"]]))
    kept = gentleGHM.measure("effort", 3, "stand-in")
    assert {arm: len(rows) for arm, rows in kept["arms"].items()} == {"high effort": 3, "medium effort": 3, "low effort": 3}
    module, got = gentleGHM.result("effort")
    assert (got["urgent"], got["gentle"], got["verdict"]) == (4.0, 2.0, "LESS")
    assert "passed 0 of 3" in gentleGHM.page("effort", module, got)       # the stand-in mends nothing
    monkeypatch.setattr(gentleGHM.bench, "exam_ask", pretend(lambda dials: 0.009))
    kept = gentleGHM.measure("effort", 2, "stand-in", only=["low effort"])
    assert len(kept["arms"]["high effort"]) == 3 and [row["cost"] for row in kept["arms"]["low effort"]] == [0.009, 0.009]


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
