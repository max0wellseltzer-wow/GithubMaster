## Does loadout/blessGHM.py have a test?

**I couldn't confirm it with a search.** I only have a file reader here, not Grep. So I could not run a search for `import blessGHM` across `test_*.py` files. **NOT CHECKED** across the repo.

What I did check by opening likely paths:
- `loadout/test_blessGHM.py`: does not exist
- `tests/test_blessGHM.py`: does not exist
- `loadout/test_settings_merge.py`: does not exist
- `tests/` and `loadout/tests/`: neither path exists

So I found **no pytest file next to it**, and no sibling test file to copy the style from. The only test is the script's own `selftest()` (loadout/blessGHM.py:140-166). It checks the main behaviour (apply makes 7 blessings hold, keeps the repo's own deny rule and env value, and a second apply does nothing). But it leaves out these:
- `bg.never`
- `caps.kept`
- `hooks.twins`
- `gate.envsafe`
- `meter.right`
- the copy-skip rules in `stale_copies`
- the "a repo's own value is kept" case for `effort.low`
- the command line

Below is a pytest file that covers those. It uses the same setup as the selftest: a temporary repo and plain asserts.

## Points the tests rely on (from the code I read)

- `report()` gives back `(name, kind, held, what, receipt, act)` (loadout/blessGHM.py:127-128). `apply()` runs `act` only for blessings that aren't held and have an action (loadout/blessGHM.py:131-137).
- `caps.kept`, `gate.envsafe` and `meter.right` have no apply step (`None`, loadout/blessGHM.py:112, 121, 123).
- `effort.low` applies through `settings_merge.env`, which keeps a value that is already set (loadout/settings_merge.py:356). So a repo with `CLAUDE_CODE_EFFORT_LEVEL=high` stays MISSING after every `--apply`, and every apply lists it again.
- `merge()` writes `GHM_OWNER = owner()` whenever this PC has an owner name (loadout/settings_merge.py:158-159). `owner()` reads the `GHM_OWNER` variable or `~/.claude/ghm-owner.txt` (loadout/settings_merge.py:69, 78). **This means the script's own selftest check `"an env value the repo owns was lost"` (loadout/blessGHM.py:161) depends on the machine.** On a PC whose owner isn't "Max", `merge()` replaces the repo's value. I didn't run it to confirm. The test below pins the owner to "none" so it doesn't depend on the machine.
- `bill_right` only runs a subprocess when `<repo>/loadout/kits/limit/budget/budget.bill/install.py` exists (loadout/blessGHM.py:80-81). In an empty temporary repo it returns False and runs nothing. So these tests run no subprocess for it and use no network.
- `stale_copies` skips a copy when there are 0 or 2+ source files, and ignores `__pycache__` (loadout/blessGHM.py:63-64).
- `dupes_hooks.fix` edits only `settings.local.json` and leaves a `.json.bak` copy beside it (loadout/checks/dupes/dupes.hooks/dupes_hooks.py:73-78).

## Suggested file: `loadout/test_blessGHM.py`

```python
"""pytest for loadout/blessGHM.py: every blessing's check, apply, and the command line, on a temp repo.

No network, no tokens: the repo is a tmp_path; meter.right's subprocess only runs when the repo holds
budget.bill/install.py, which these repos never do. The owner's name is pinned to none so merge() writes no GHM_OWNER.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

LOADOUT = Path(__file__).resolve().parent
sys.path.insert(0, str(LOADOUT))
import blessGHM  # noqa: E402
import settings_merge  # noqa: E402

APPLIED = ("deny.unused", "deny.skill", "effort.low", "rule.lean", "thinking.kept", "ctx.off", "bg.never")


@pytest.fixture(autouse=True)
def no_owner(tmp_path, monkeypatch):
    """merge() writes GHM_OWNER when this PC has an owner name; pin it to none so the tests do not depend on the PC."""
    monkeypatch.delenv("GHM_OWNER", raising=False)
    monkeypatch.setattr(settings_merge, "OWNER_FILE", tmp_path / "home-owner-absent.txt")


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    (r / ".claude").mkdir(parents=True)
    return r


def write_shared(repo: Path, data: dict) -> None:
    (repo / ".claude/settings.json").write_text(json.dumps(data), encoding="utf-8")


def held(repo: Path) -> dict:
    return {name: h for name, _kind, h, *_ in blessGHM.report(repo)}


def hook(command: str, matcher: str = "") -> dict:
    return {"matcher": matcher, "hooks": [{"type": "command", "command": command}]}


# --- the table itself ---------------------------------------------------------------------------------------------

def test_every_blessing_has_a_known_kind_a_receipt_and_a_unique_name():
    names = [b[0] for b in blessGHM.BLESSINGS]
    assert len(names) == len(set(names))
    for name, kind, what, receipt, check, act in blessGHM.BLESSINGS:
        assert kind in {"ON", "KEPT-OFF", "KEPT-ON", "HEALTH"}, name
        assert receipt.strip(), f"{name} has no receipt"
        assert what.strip() and callable(check)
        assert act is None or callable(act)


def test_report_rows_are_in_table_order_and_shaped():
    rows = blessGHM.report(Path("/nonexistent-ghm-repo"))
    assert [r[0] for r in rows] == [b[0] for b in blessGHM.BLESSINGS]
    assert all(len(r) == 6 and isinstance(r[2], bool) for r in rows)


# --- an empty repo, then apply ------------------------------------------------------------------------------------

def test_empty_repo_misses_the_on_blessings_and_holds_the_kept_offs(repo):
    h = held(repo)
    for name in ("deny.unused", "deny.skill", "effort.low", "rule.lean", "gate.envsafe", "meter.right"):
        assert h[name] is False, name
    for name in ("thinking.kept", "ctx.off", "bg.never", "caps.kept", "hooks.twins", "hooks.copies"):
        assert h[name] is True, name


def test_apply_on_empty_repo_makes_every_on_blessing_hold_and_is_idempotent(repo):
    done = blessGHM.apply(repo)
    assert set(done) == {"deny.unused", "deny.skill", "effort.low", "rule.lean"}
    h = held(repo)
    for name in APPLIED:
        assert h[name], name
    deny = blessGHM.denied(repo)
    assert all(t in deny for t in blessGHM.UNUSED) and "Skill" in deny
    assert blessGHM.envs(repo)["CLAUDE_CODE_EFFORT_LEVEL"] == "low"
    assert (repo / ".claude/rules/lean.md").read_text() == blessGHM.LEAN + "\n"
    assert blessGHM.apply(repo) == []


def test_apply_without_an_apply_step_leaves_those_missing(repo):
    blessGHM.apply(repo)
    h = held(repo)
    assert h["gate.envsafe"] is False and h["meter.right"] is False


# --- the repo's own settings are kept -----------------------------------------------------------------------------

def test_apply_keeps_the_repos_own_deny_rules_and_env_and_drops_the_kept_off_levers(repo):
    write_shared(repo, {"model": "opus",
                        "env": {"CLAUDE_CODE_DISABLE_THINKING": "1", "USE_API_CONTEXT_MANAGEMENT": "1",
                                "CLAUDE_CODE_SESSION_KIND": "bg", "MINE": "x"},
                        "permissions": {"deny": ["Artifact"], "allow": ["Bash(ls)"]}})
    before = held(repo)
    assert not before["thinking.kept"] and not before["ctx.off"] and not before["bg.never"]
    blessGHM.apply(repo)
    s = blessGHM.shared(repo)
    assert "Artifact" in s["permissions"]["deny"]
    assert s["permissions"]["allow"] == ["Bash(ls)"]
    assert s["model"] == "opus"
    assert s["env"]["MINE"] == "x"
    for gone in ("CLAUDE_CODE_DISABLE_THINKING", "USE_API_CONTEXT_MANAGEMENT", "CLAUDE_CODE_SESSION_KIND"):
        assert gone not in s["env"], gone
    assert "GHM_OWNER" not in s["env"]


def test_effort_level_a_repo_set_is_kept_so_the_blessing_stays_missing(repo):
    write_shared(repo, {"env": {"CLAUDE_CODE_EFFORT_LEVEL": "high"}})
    assert "effort.low" in blessGHM.apply(repo)
    assert blessGHM.envs(repo)["CLAUDE_CODE_EFFORT_LEVEL"] == "high"
    assert held(repo)["effort.low"] is False
    assert "effort.low" in blessGHM.apply(repo)          # listed again on every apply


def test_drop_env_only_touches_the_named_variable_and_writes_nothing_when_absent(repo):
    write_shared(repo, {"env": {"A": "1", "B": "2"}})
    blessGHM.drop_env(repo, "A")
    assert blessGHM.envs(repo) == {"B": "2"}
    mtime = (repo / ".claude/settings.json").stat().st_mtime_ns
    blessGHM.drop_env(repo, "ZZZ")
    assert (repo / ".claude/settings.json").stat().st_mtime_ns == mtime


def test_unreadable_shared_settings_read_as_empty(repo):
    (repo / ".claude/settings.json").write_text("{not json", encoding="utf-8")
    assert blessGHM.shared(repo) == {} and blessGHM.denied(repo) == [] and blessGHM.envs(repo) == {}


def test_shared_settings_with_a_bom_are_read(repo):
    (repo / ".claude/settings.json").write_text(json.dumps({"env": {"A": "1"}}), encoding="utf-8-sig")
    assert blessGHM.envs(repo) == {"A": "1"}


# --- caps.kept ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("env, want", [
    ({}, True),
    ({"BASH_MAX_OUTPUT_LENGTH": "12000", "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "8000"}, True),
    ({"BASH_MAX_OUTPUT_LENGTH": "30000"}, True),
    ({"BASH_MAX_OUTPUT_LENGTH": "11999"}, False),
    ({"CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "4000"}, False),
])
def test_caps_kept(repo, env, want):
    write_shared(repo, {"env": env})
    assert held(repo)["caps.kept"] is want


def test_caps_lowered_are_not_repaired_by_apply(repo):
    write_shared(repo, {"env": {"BASH_MAX_OUTPUT_LENGTH": "5000"}})
    assert "caps.kept" not in blessGHM.apply(repo)
    assert blessGHM.envs(repo)["BASH_MAX_OUTPUT_LENGTH"] == "5000"


# --- hooks.twins --------------------------------------------------------------------------------------------------

def test_hook_twins_are_found_and_apply_removes_them_from_the_local_file_only(repo):
    write_shared(repo, {"hooks": {"SessionStart": [hook('python -S -B "$D/loadout/x/f.py" hook')]}})
    local = repo / ".claude/settings.local.json"
    local.write_text(json.dumps({"hooks": {"SessionStart": [hook('python -B "$D/.claude/hooks/f.py" hook'),
                                                            hook('python "$D/.claude/hooks/g.py" hook')]}}))
    assert held(repo)["hooks.twins"] is False
    assert "hooks.twins" in blessGHM.apply(repo)
    assert held(repo)["hooks.twins"] is True
    left = [h["command"] for g in json.loads(local.read_text())["hooks"]["SessionStart"] for h in g["hooks"]]
    assert left == ['python "$D/.claude/hooks/g.py" hook']
    assert (repo / ".claude/settings.local.json.bak").is_file()
    shared_cmds = [h["command"] for g in blessGHM.shared(repo)["hooks"]["SessionStart"] for h in g["hooks"]]
    assert shared_cmds == ['python -S -B "$D/loadout/x/f.py" hook']


# --- hooks.copies -------------------------------------------------------------------------------------------------

def test_stale_hook_copy_is_found_and_refreshed(repo):
    (repo / ".claude/hooks").mkdir()
    (repo / "loadout/kits/x").mkdir(parents=True)
    (repo / "loadout/kits/x/h.py").write_text("new\n")
    (repo / ".claude/hooks/h.py").write_text("old\n")
    (repo / ".claude/hooks/same.py").write_text("s\n")
    (repo / "loadout/kits/x/same.py").write_text("s\n")
    stale = blessGHM.stale_copies(repo)
    assert [c.name for c, _ in stale] == ["h.py"]
    blessGHM.apply(repo)
    assert (repo / ".claude/hooks/h.py").read_text() == "new\n"
    assert blessGHM.stale_copies(repo) == []


def test_copy_with_no_or_two_sources_or_only_a_pycache_source_is_left_alone(repo):
    (repo / ".claude/hooks").mkdir()
    for d in ("loadout/a", "loadout/b", "loadout/c/__pycache__"):
        (repo / d).mkdir(parents=True)
    (repo / ".claude/hooks/two.py").write_text("old\n")
    (repo / "loadout/a/two.py").write_text("one\n")
    (repo / "loadout/b/two.py").write_text("other\n")
    (repo / ".claude/hooks/orphan.py").write_text("old\n")
    (repo / ".claude/hooks/cached.py").write_text("old\n")
    (repo / "loadout/c/__pycache__/cached.py").write_text("new\n")
    assert blessGHM.stale_copies(repo) == []
    blessGHM.fresh_copies(repo)
    assert (repo / ".claude/hooks/two.py").read_text() == "old\n"
    assert (repo / ".claude/hooks/cached.py").read_text() == "old\n"


# --- gate.envsafe and meter.right ---------------------------------------------------------------------------------

def test_bench_envsafe_reads_the_bench_for_the_stop_hook_env_line(repo):
    bench = repo / "workshop/bench/benchGHM.py"
    assert blessGHM.bench_envsafe(repo) is False
    bench.parent.mkdir(parents=True)
    bench.write_text("hook_env = dict(os.environ)\n", encoding="utf-8")
    assert blessGHM.bench_envsafe(repo) is False
    bench.write_text('hook_env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}\n', encoding="utf-8")
    assert blessGHM.bench_envsafe(repo) is True


def test_bill_right_follows_the_bills_selftest_exit_code(repo):
    bill = repo / "loadout/kits/limit/budget/budget.bill/install.py"
    assert blessGHM.bill_right(repo) is False                   # no file: no subprocess
    bill.parent.mkdir(parents=True)
    bill.write_text("import sys; sys.exit(0 if '--selftest' in sys.argv else 2)\n")
    assert blessGHM.bill_right(repo) is True
    bill.write_text("import sys; sys.exit(1)\n")
    assert blessGHM.bill_right(repo) is False


# --- the command line ---------------------------------------------------------------------------------------------

def run_cli(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != "GHM_OWNER"}
    env.update(HOME=str(home), USERPROFILE=str(home))        # no owner file: merge() writes no GHM_OWNER
    return subprocess.run([sys.executable, "-B", str(LOADOUT / "blessGHM.py"), *args],
                          capture_output=True, text=True, env=env, timeout=120)


def test_cli_reports_each_blessing_and_exits_1_when_one_is_missing(tmp_path, repo):
    p = run_cli(tmp_path, str(repo))
    assert p.returncode == 1
    n = len(blessGHM.BLESSINGS)
    assert p.stdout.count("receipt: ") == n
    assert "MISSING" in p.stdout and f"of {n} blessings held" in p.stdout
    assert not (repo / ".claude/settings.json").exists()          # a report writes nothing


def test_cli_apply_names_what_it_applied(tmp_path, repo):
    p = run_cli(tmp_path, str(repo), "--apply")
    first = p.stdout.splitlines()[0]
    assert first.startswith("applied: ")
    for name in ("deny.unused", "deny.skill", "effort.low", "rule.lean"):
        assert name in first
    assert p.returncode == 1                                     # gate.envsafe and meter.right have no apply step
    again = run_cli(tmp_path, str(repo), "--apply")
    assert again.stdout.splitlines()[0] == "applied: nothing was missing"


def test_cli_selftest_passes(tmp_path):
    p = run_cli(tmp_path, "--selftest")
    assert p.returncode == 0, p.stdout
    assert "BLESS OK" in p.stdout
```

## Status

- **NOT RUN.** I haven't run this test file or the script's `--selftest`, so I can't say whether any of it passes.
- **NOT CHECKED:**
  - whether `pytest` is installed
  - whether a `conftest.py` or `pytest.ini` exists
  - whether some other `test_*.py` file imports `blessGHM` (I couldn't search)
  - whether `loadout/kits/limit/budget/budget.bill/install.py` exists in the real repo
  - whether `os.replace` in `settings_merge.save` changes the file's modified time the way `test_drop_env_...` expects. The "writes nothing" assert there only relies on `drop_env` not calling `save` when the variable is absent (loadout/blessGHM.py:54).
- `test_cli_selftest_passes` sets `HOME`/`USERPROFILE` to a temporary folder so the owner name doesn't leak in. The machine-dependent `GHM_OWNER` behaviour is explained above. If that test fails on a machine that has an owner name, look there first.
