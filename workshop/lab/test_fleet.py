"""The fleet's own tests. No network, no tokens: `claude` is a stand-in script that answers with a fixed cost.

  key      no CONSOLE_API_KEY: exit 2, nothing started; the key reaches the session as ANTHROPIC_API_KEY with the
           public API as base URL, and the parent's ANTHROPIC_* and CLAUDE_CODE_* variables do not
  cap      spending stops at the cap and never passes it; the judge share is held back for the judges
  resume   an item with an answer on disk is not asked again; the ledger carries the spend into the next run
  fail     a session that fails writes no answer and is counted; failures in a row stop the run
  report   per-job counts, and the answers the judges disagreed on
  list     --list and a run without --go spend nothing; an unknown job is exit 2
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fleetGHM  # noqa: E402

FAKE = """#!{py}
import json, os, sys
log = os.environ["FAKE_LOG"]
prompt = sys.argv[sys.argv.index("-p") + 1]
with open(log, "a") as f:
    f.write(json.dumps({{"prompt": prompt, "argv": sys.argv[1:], "key": os.environ.get("ANTHROPIC_API_KEY"),
                        "base": os.environ.get("ANTHROPIC_BASE_URL"),
                        "leak": sorted(k for k in os.environ if k.startswith("CLAUDE_CODE_") or k in ("ANTHROPIC_AUTH_TOKEN", "CLAUDECODE"))}}) + "\\n")
if "BOOM" in prompt or os.environ.get("FAKE_FAIL"):
    print("not json")
    sys.exit(1)
mark = "5" if "true" in prompt else "1"
print(json.dumps({{"type": "result", "result": "an answer\\nVERDICT: " + mark + " keep", "total_cost_usd": 1.0,
                  "num_turns": 2, "is_error": False}}))
"""


@pytest.fixture
def fleet(tmp_path, monkeypatch):
    """A fleet with a stand-in `claude`, one job of six items, and a key. Returns (run, out, calls)."""
    exe = tmp_path / "fake_claude.py"
    exe.write_text(FAKE.format(py=sys.executable))
    monkeypatch.setattr(fleetGHM, "claude", lambda: [sys.executable, str(exe)])
    log = tmp_path / "calls.jsonl"
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv(fleetGHM.KEY_VAR, "console-key")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://the-plan")
    monkeypatch.setenv("CLAUDE_CODE_SOMETHING", "x")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "the-plan")
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setattr(fleetGHM, "JOBS", {"demo": (lambda: [f"f{i}.py" for i in range(6)], "look at {item}", [])})
    out = tmp_path / "out"

    def run(*args):
        return fleetGHM.main(["--out", str(out), "--workers", "2", "--each", "1", *args])

    def calls():
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    return run, out, calls


def spent(out):
    return sum(json.loads(line)["cost"] for line in (out / "ledger.jsonl").read_text().splitlines())


def test_no_key_starts_nothing(fleet, monkeypatch, capsys):
    run, out, calls = fleet
    monkeypatch.delenv(fleetGHM.KEY_VAR)
    assert run("--go") == 2
    assert calls() == [] and not out.exists()
    assert "CONSOLE_API_KEY is not set" in capsys.readouterr().out


def test_session_bills_the_console_key_only(fleet):
    run, out, calls = fleet
    assert run("--go", "--limit", "1", "--cap", "1", "--judge-share", "0") == 0
    (call,) = calls()
    assert call["key"] == "console-key" and call["base"] == "https://api.anthropic.com" and call["leak"] == []
    assert "--bare" in call["argv"] and "Write" not in call["argv"] and "Bash" not in call["argv"]


def test_cap_is_never_passed_and_judges_keep_their_share(fleet):
    run, out, calls = fleet
    assert run("--go", "--cap", "8", "--judge-share", "0.5") == 0
    rows = [json.loads(line) for line in (out / "ledger.jsonl").read_text().splitlines()]
    assert sum(r["job"] == "demo" for r in rows) == 4          # half of the cap of 8, at 1 each
    assert sum(r["job"] == "judge/demo" for r in rows) == 4    # the other half
    assert spent(out) == 8.0
    assert "cap: $4.00 spent of $4.00" in (out / "REPORT.md").read_text()


def test_without_a_cap_every_item_and_judge_runs(fleet):
    run, out, calls = fleet
    assert run("--go", "--each", "inf") == 0
    assert len(calls()) == 6 + 6 * len(fleetGHM.LENSES)
    assert not any("--max-budget-usd" in c["argv"] for c in calls())


def test_resume_skips_answers_on_disk_and_carries_the_spend(fleet):
    run, out, calls = fleet
    run("--go", "--cap", "3", "--judge-share", "0")
    assert len(calls()) == 3
    run("--go", "--cap", "6", "--judge-share", "0")
    prompts = [c["prompt"] for c in calls()]
    assert len(prompts) == 6 and len(set(prompts)) == 6        # no item asked twice, spend counted from the ledger
    assert sorted(p.name for p in (out / "demo").glob("*.md")) == [f"f{i}.py.md" for i in range(6)]


def test_failed_session_writes_no_answer(fleet, monkeypatch):
    run, out, calls = fleet
    monkeypatch.setattr(fleetGHM, "JOBS", {"demo": (lambda: ["ok.py", "BOOM.py"], "look at {item}", [])})
    run("--go", "--cap", "10", "--judge-share", "0")
    assert [p.name for p in (out / "demo").glob("*.md")] == ["ok.py.md"]
    rows = [json.loads(line) for line in (out / "ledger.jsonl").read_text().splitlines()]
    rows = [r for r in rows if r["job"] == "demo"]             # the judges of ok.py are in the ledger too
    assert sorted(r["ok"] for r in rows) == [False, True] and "error" in next(r for r in rows if not r["ok"])
    assert "| demo | 1 | 1 |" in (out / "REPORT.md").read_text()


def test_failures_in_a_row_stop_the_run(fleet, monkeypatch):
    run, out, calls = fleet
    monkeypatch.setenv("FAKE_FAIL", "1")
    run("--go", "--cap", "100", "--judge-share", "0", "--stop-after", "2", "--workers", "1")
    assert len(calls()) == 2
    assert "2 sessions failed in a row" in (out / "REPORT.md").read_text()


def test_report_names_answers_the_judges_split_on(fleet, monkeypatch):
    run, out, calls = fleet
    monkeypatch.setattr(fleetGHM, "JOBS", {"demo": (lambda: ["a.py"], "look at {item}", [])})
    run("--go", "--cap", "10")
    text = (out / "REPORT.md").read_text()                     # the `correct` lens says "true": 5, the others: 1
    assert "## Judges disagreed (1)" in text and "- demo/a.py: " in text
    assert len(list((out / "judge" / "demo").glob("a.py.*.md"))) == 3


def test_reverse_takes_the_other_end_of_each_job(fleet):
    run, out, calls = fleet
    run("--go", "--cap", "2", "--judge-share", "0", "--reverse")
    assert sorted(c["prompt"] for c in calls()) == ["look at f4.py", "look at f5.py"]


def test_list_and_no_go_spend_nothing(fleet, capsys):
    run, out, calls = fleet
    assert run("--list") == 0 and run() == 0
    assert calls() == [] and "    6  demo" in capsys.readouterr().out
    assert run("--go", "--jobs", "nope") == 2


def test_real_jobs_find_items_and_fill_their_prompts(tmp_path):
    todo = fleetGHM.work(tmp_path, ["skill-audit", "security", "eval-set"], 2)
    assert [t[0] for t in todo] == ["skill-audit", "security", "eval-set"] * 2      # one job after another in turn
    todo += fleetGHM.work(tmp_path, ["commit-history"], 1)     # a shallow clone still has one commit
    assert len(todo) == 7 and todo[-1][2].startswith("Here is one commit") and "diff" in todo[-1][2]
    assert all("{item}" not in t[2] and t[1] in t[2] for t in todo[:6])   # a commit's own diff may say {item}
    assert not any(t[1].startswith("workshop/archived/") for t in todo)


def test_first_session_runs_alone_then_the_rest_together(fleet, monkeypatch):
    """Cache warming: the first session ends before any other starts; after it the workers fill up."""
    import time
    run, _out, _calls = fleet
    spans = []

    def slow(*_a, **_k):
        start = time.monotonic()
        time.sleep(0.2)
        spans.append((start, time.monotonic()))
        return {"ok": True, "text": "an answer", "cost": 1.0, "turns": 1}

    monkeypatch.setattr(fleetGHM, "ask", slow)
    run("--go", "--cap", "100", "--judge-share", "0")
    spans.sort()
    assert len(spans) >= 6 and all(spans[0][1] <= start for start, _ in spans[1:])
    assert spans[2][0] < spans[1][1]                 # the second and third overlap: two workers
