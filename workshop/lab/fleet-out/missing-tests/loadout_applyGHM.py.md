# applyGHM.py: test check and a new pytest file

**Short answer:** I found no pytest file for `loadout/applyGHM.py`. I could not run the Grep you asked for, because I only have a Read tool and can't search or list directories. So this is a weaker check than a Grep.

## What I checked

- **Paths I tried, all missing:** `loadout/test_applyGHM.py`, `tests/test_applyGHM.py`, `test_applyGHM.py`, `loadout/test_settings_merge.py`, and the folders `loadout/tests` and `tests`. **NOT CHECKED:** whether any other `test_*.py` anywhere in the repo imports `applyGHM`.
- **The module tests itself instead.** It has a built-in `selftest()` (loadout/applyGHM.py:299-365), run with `--selftest` (loadout/applyGHM.py:370). `settings_merge.py` follows the same pattern (loadout/settings_merge.py:35). Because I found no test file next to it, I copied the selftest's style: each test checks one behaviour and uses a temp folder.
- **Why the selftest isn't enough for pytest:** it runs the real installers through `subprocess.run` (loadout/applyGHM.py:289). It also depends on real programs and the real `readyGHM` checks. The file below swaps out the installer call, the `readyGHM` checks and the edits to the workspace's `.claude` settings and README. It reads only the repo's own stack and piece files, so it needs no network and no tokens.

## Facts the tests rely on (all read in the files)

- `lean` has these pieces in order: `kits/limit/deny/deny.base`, `kits/shrink/rtk/rtk.base`, `kits/limit/plugins/plugins.lean`, `guards/herdr/herdr.verbs` (loadout/stacks/lean.txt:3-7).
- `templates.base` is found at `kits/remember/templates/templates.base` (loadout/applyGHM.py:338).
- `main` imports `readyGHM` only when it runs (loadout/applyGHM.py:276) and calls `ready.missing`, `ready.install` and `ready.shout` (loadout/applyGHM.py:277-281).
- After the plan, `main` calls `settings_merge.start_hook` and `settings_merge.name_in_readme` (loadout/applyGHM.py:285, 294).
- The owner's name is read from `OWNER_FILE` and `GHM_OWNER` (loadout/settings_merge.py:69, 78).

## Proposed file: `loadout/test_applyGHM.py`

**This test was NOT RUN.** I can't execute anything, so I don't know whether it passes.

```python
"""pytest for loadout/applyGHM.py: stacks read, choices recorded and repeated, plan, refusals, installs in order.

No network, no tokens: installers are never run (subprocess.run is replaced), readyGHM's program checks are
stubbed, and this PC's owner file is swapped for one in a temp folder. Only the repo's own stack and piece
files are read.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent          # loadout/
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import applyGHM as apply  # noqa: E402
import readyGHM  # noqa: E402
import settings_merge  # noqa: E402

DENY = "kits/limit/deny/deny.base"
RTK = "kits/shrink/rtk/rtk.base"
PLUGINS = "kits/limit/plugins/plugins.lean"
TEMPLATES = "kits/remember/templates/templates.base"


class FakeRun:
    """Stands in for subprocess.run: records which piece's install.py was run, with which arguments."""

    def __init__(self, fail_at: int | None = None):
        self.calls, self.fail_at = [], fail_at

    def __call__(self, command, *args, **kwargs):
        piece = Path(command[2]).parent.relative_to(apply.G).as_posix()
        self.calls.append((piece, list(command[4:])))
        code = 1 if self.fail_at is not None and len(self.calls) - 1 == self.fail_at else 0
        return subprocess.CompletedProcess(command, code)


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    """A repo folder, no owner from this PC, no installer run, no program check, no hook written."""
    monkeypatch.setattr(settings_merge, "OWNER_FILE", tmp_path / "home" / "owner.txt")
    monkeypatch.delenv("GHM_OWNER", raising=False)
    run = FakeRun()
    monkeypatch.setattr(apply.subprocess, "run", run)
    monkeypatch.setattr(readyGHM, "missing", lambda pieces: [])
    monkeypatch.setattr(readyGHM, "install", lambda gaps: [])
    monkeypatch.setattr(readyGHM, "shout", lambda gaps, where: None)
    hooks = []
    monkeypatch.setattr(settings_merge, "start_hook", lambda repo, program: hooks.append(repo))
    monkeypatch.setattr(settings_merge, "name_in_readme", lambda *a, **k: None)
    repo = tmp_path / "repo"
    repo.mkdir()
    return repo, run, hooks


def lean_pieces() -> list[str]:
    return [piece for piece, _ in apply.read_stack("lean")]


# ---- stacks ---------------------------------------------------------------------------------------------

def test_read_stack_lean_in_file_order():
    assert lean_pieces()[:3] == [DENY, RTK, PLUGINS]


def test_read_stack_unknown_is_refused():
    with pytest.raises(SystemExit, match="REFUSED: there is no stack named 'nope'"):
        apply.read_stack("nope")


def test_included_stack_comes_first_and_a_loop_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(apply, "STACKS", tmp_path)
    (tmp_path / "base.txt").write_text(f"# the base\n{DENY}\n", encoding="utf-8")
    (tmp_path / "top.txt").write_text(f"# on top\nstack base\n{RTK} --x 1  # a comment\n", encoding="utf-8")
    assert apply.read_stack("top") == [(DENY, []), (RTK, ["--x", "1"])]
    assert apply.meant_for("top") == "on top"
    (tmp_path / "a.txt").write_text("stack b\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("stack a\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="REFUSED"):
        apply.read_stack("a")


def test_how_many():
    assert apply.how_many(1) == "1 piece"
    assert apply.how_many(3) == "3 pieces"


# ---- pieces ---------------------------------------------------------------------------------------------

def test_piece_named_by_last_part_and_windows_path():
    assert apply.piece_named("rtk.base") == RTK
    assert apply.piece_named("kits\\templates\\templates.base") == TEMPLATES


def test_misspelt_piece_is_refused_with_the_near_name():
    with pytest.raises(SystemExit) as refusal:
        apply.piece_named("rtk.bse")
    assert "rtk.base" in str(refusal.value)


# ---- lineup ---------------------------------------------------------------------------------------------

def test_lineup_without_with_and_added_piece_last():
    rows = apply.lineup(["lean"], {DENY: ["--extra"], TEMPLATES: ["--dest", "x"]}, [RTK])
    pieces = [row[0] for row in rows]
    assert RTK not in pieces
    assert rows[0] == (DENY, ["--extra"], "stack lean")
    assert rows[-1] == (TEMPLATES, ["--dest", "x"], "added by --with")


def test_lineup_installs_a_piece_in_two_stacks_once():
    rows = apply.lineup(["lean", "lean"], {}, [])
    assert [row[0] for row in rows] == lean_pieces()


def test_plan_names_each_piece_numbered():
    lines = apply.plan(apply.lineup(["lean"], {}, []), "repo")
    assert lines[0].strip().startswith("1  " + DENY)
    assert any(line.strip().startswith(f"2  {RTK}") for line in lines)


# ---- the record -----------------------------------------------------------------------------------------

def test_remember_and_chosen_round_trip_keep_own_comment_and_drop_old_note(tmp_path):
    record = tmp_path / apply.RECORD
    record.parent.mkdir(parents=True)
    record.write_text(f"{apply.NOTED} To apply them again: python old/applyGHM.py <this folder>\n# mine\n",
                      encoding="utf-8")
    apply.remember(tmp_path, ["lean"], {DENY: [], TEMPLATES: ["--dest", "x"]}, [RTK])
    lines = record.read_text(encoding="utf-8").splitlines()
    assert lines == [apply.NOTE, "# mine", "lean", f"with {TEMPLATES} --dest x", f"without {RTK}"]
    assert apply.chosen(tmp_path) == (["lean"], {TEMPLATES: ["--dest", "x"]}, [RTK])


def test_chosen_on_empty_workspace(tmp_path):
    assert apply.chosen(tmp_path) == ([], {}, [])


def test_unreadable_record_line_is_refused_naming_the_line(tmp_path):
    record = tmp_path / apply.RECORD
    record.parent.mkdir(parents=True)
    record.write_text(f'lean\nwith "{RTK}\n', encoding="utf-8")
    with pytest.raises(SystemExit, match="line 2"):
        apply.chosen(tmp_path)


# ---- main -----------------------------------------------------------------------------------------------

def test_plan_installs_and_writes_nothing(isolated, capsys):
    repo, run, hooks = isolated
    assert apply.main([str(repo), "lean", "--plan"]) == 0
    out = capsys.readouterr().out
    assert DENY in out and "PLAN ONLY" in out
    assert not any(repo.iterdir()) and run.calls == [] and hooks == []


def test_no_stack_and_nobody_to_answer_is_refused(isolated):
    repo, run, _ = isolated
    with pytest.raises(SystemExit, match="REFUSED"):
        apply.main([str(repo)], ask=False)
    assert run.calls == [] and not (repo / apply.RECORD).exists()


def test_apply_runs_each_piece_in_order_and_records_the_stack(isolated, capsys):
    repo, run, hooks = isolated
    assert apply.main([str(repo), "lean"]) == 0
    assert [piece for piece, _ in run.calls] == lean_pieces()
    assert apply.chosen(repo) == (["lean"], {}, [])
    assert hooks == [repo.resolve()]
    assert "STACK OK lean" in capsys.readouterr().out


def test_with_and_without_are_recorded_and_the_update_repeats_them(isolated):
    repo, run, _ = isolated
    apply.main([str(repo), "lean", "--with", "templates.base --dest notes/kept", "--without", "rtk.base"])
    first = list(run.calls)
    assert RTK not in [piece for piece, _ in first]
    assert first[-1] == (TEMPLATES, ["--dest", "notes/kept"])
    assert apply.chosen(repo) == (["lean"], {TEMPLATES: ["--dest", "notes/kept"]}, [RTK])
    run.calls.clear()
    apply.main([str(repo)])                                       # the update
    assert run.calls == first


def test_bare_with_brings_back_a_piece_left_out_keeping_its_arguments(isolated):
    repo, _, _ = isolated
    apply.main([str(repo), "lean", "--with", "templates.base --dest notes/kept", "--without", "rtk.base"])
    apply.main([str(repo), "--without", "templates.base"])
    apply.main([str(repo), "--with", "templates.base"])
    assert apply.chosen(repo) == (["lean"], {TEMPLATES: ["--dest", "notes/kept"]}, [RTK])


def test_plan_does_not_change_the_record(isolated):
    repo, _, _ = isolated
    apply.main([str(repo), "lean", "--without", "rtk.base"])
    before = (repo / apply.RECORD).read_text(encoding="utf-8")
    apply.main([str(repo), "--with", "rtk.base", "--plan"])
    assert (repo / apply.RECORD).read_text(encoding="utf-8") == before


def test_a_failing_piece_stops_the_apply(isolated, monkeypatch):
    repo, _, _ = isolated
    run = FakeRun(fail_at=1)
    monkeypatch.setattr(apply.subprocess, "run", run)
    with pytest.raises(SystemExit, match=f"STOPPED at {RTK}: 1 of"):
        apply.main([str(repo), "lean"])
    assert len(run.calls) == 2


def test_person_at_terminal_chooses_stack_leaves_out_and_says_yes(isolated):
    repo, run, _ = isolated
    answers = iter(["laen", "lean", "2, 3", "y"])          # a misspelt stack is asked again
    apply.main([str(repo)], ask=lambda _: next(answers))
    ran = [piece for piece, _ in run.calls]
    assert RTK not in ran and PLUGINS not in ran and DENY in ran
    assert apply.chosen(repo) == (["lean"], {}, [RTK, PLUGINS])


def test_person_who_stops_installs_nothing(isolated):
    repo, run, _ = isolated
    with pytest.raises(SystemExit, match="REFUSED"):
        apply.main([str(repo)], ask=lambda _: "")
    assert run.calls == []


# ---- owner and guide ------------------------------------------------------------------------------------

def test_owner_is_set_and_the_guide_says_it(isolated):
    assert apply.main(["--owner", "Zed"]) == 0
    assert settings_merge.OWNER_FILE.read_text(encoding="utf-8") == "Zed\n"
    assert 'call the person this PC belongs to "Zed"' in "\n".join(apply.guide())


def test_a_bad_owner_name_is_refused(isolated):
    with pytest.raises(SystemExit, match="REFUSED"):
        apply.main(["--owner", "a:b"])


def test_guide_lists_every_stack(isolated):
    text = "\n".join(apply.guide())
    assert all(f"  {name}   (" in text for name in apply.stacks_here())
```

## Assumptions I could not check (NOT CHECKED)

- **The temp folder must not start with "."** `isolated` points `settings_merge.OWNER_FILE` at `tmp_path`. I took the "bad name" rule from `NAME` (loadout/settings_merge.py:71), which `"a:b"` breaks. I did not read anything that requires a dot-free temp folder, so treat that as a guess.
- **Finding pieces by name:** `settings_merge.find_piece` and `name_in_readme` — I didn't read their bodies. The tests assume `find_piece` finds `rtk.base`, `deny.base` and the rest by the paths above, as the selftest suggests (loadout/applyGHM.py:327, 338).
- **Reading `install.py` files:** every piece in `lean`, plus `templates.base`, must have an `install.py` with a docstring, because `plan()` reads it (loadout/applyGHM.py:190).
- **Importing `readyGHM`:** I read only lines 1-60 of `readyGHM.py`. I'm assuming it does nothing at import time beyond reading local files.
- **Choosing at a terminal:** `test_person_at_terminal_chooses_stack_leaves_out_and_says_yes` assumes `lean`'s 2nd and 3rd pieces are `rtk.base` and `plugins.lean`. That holds only if all four lines in `lean.txt` resolve to pieces (loadout/stacks/lean.txt:3-7).

**The test was NOT RUN.**
